import os, json, time, yaml, datetime as dt
from kafka import KafkaConsumer
from opensearchpy import OpenSearch
from utils.vt_api import ip_reputation
from utils.abuseipdb_api import ip_abuse_score
from utils.slack_notifier import notify
from joblib import load

ALERT_THRESHOLD = float(os.getenv("ATDP_ALERT_THRESHOLD", "0.8"))

def load_cfgs():
    with open("config/kafka_config.yaml", "r", encoding="utf-8") as f:
        kcfg = yaml.safe_load(f)
    with open("config/elastic_config.yaml", "r", encoding="utf-8") as f:
        ecfg = yaml.safe_load(f)
    return kcfg, ecfg

def es_client(host):
    return OpenSearch(hosts=[host], verify_certs=False)

def index_name(prefix):
    today = dt.datetime.utcnow().strftime("%Y.%m.%d")
    return f"{prefix}{today}"

def normalize(event: dict, source: str) -> dict:
    base = {
        "source": source,
        "ingest_ts": dt.datetime.utcnow().isoformat() + "Z",
    }
    try:
        if source == "cloudtrail":
            base.update({
                "ts": event.get("eventTime"),
                "actor": event.get("userIdentity", {}).get("userName"),
                "event": event.get("eventName"),
                "ip": event.get("sourceIPAddress"),
                "region": event.get("awsRegion"),
                "service": event.get("eventSource"),
            })
        elif source == "okta":
            base.update({
                "ts": event.get("published"),
                "actor": event.get("actor", {}).get("alternateId"),
                "event": event.get("eventType"),
                "ip": event.get("client", {}).get("ipAddress"),
                "ua": event.get("client", {}).get("userAgent"),
                "outcome": event.get("outcome", {}).get("result"),
            })
        elif source == "zeek":
            base.update({
                "ts": event.get("ts"),
                "actor": None,
                "event": "zeek.http",
                "ip": event.get("id_resp_h"),
                "http_method": event.get("method"),
                "http_host": event.get("host"),
                "uri": event.get("uri"),
            })
        elif source == "firewall":
            base.update({
                "ts": event.get("ts"),
                "actor": None,
                "event": "fw.flow",
                "ip": event.get("src_ip"),
                "dst_ip": event.get("dst_ip"),
                "dst_port": event.get("dst_port"),
                "action": event.get("action"),
            })
    except Exception:
        pass
    return base

def compute_features(doc: dict):
    # Very small feature set for demo
    feats = {
        "has_dst_port_22": 1.0 if doc.get("dst_port") == 22 else 0.0,
        "is_iam_change": 1.0 if doc.get("event") in ("AttachUserPolicy","CreateUser","PutUserPolicy") else 0.0,
        "okta_mfa": 1.0 if doc.get("event","").startswith("user.mfa") else 0.0,
        "has_uri_login": 1.0 if str(doc.get("uri","")).lower().find("login")>=0 else 0.0,
        "abuse_score": float(doc.get("abuseipdb",{}).get("abuse_confidence_score", 0)),
        "vt_score": float(doc.get("virustotal",{}).get("score", 0)),
    }
    return feats

def score_anomaly(model, feats: dict):
    import numpy as np
    vec = np.array([feats[k] for k in ["has_dst_port_22","is_iam_change","okta_mfa","has_uri_login","abuse_score","vt_score"]]).reshape(1,-1)
    if model is None:
        # simple heuristic if model missing
        s = 0.0
        s += 0.3 if feats["has_dst_port_22"] else 0
        s += 0.3 if feats["is_iam_change"] else 0
        s += min(0.4, feats["abuse_score"]/100.0)
        return s
    # IsolationForest returns negative scores; convert to [0,1] anomaly using a simple transformation
    raw = -model.score_samples(vec)[0]  # higher means more anomalous
    # normalize roughly
    return max(0.0, min(1.0, raw))

def main():
    kcfg, ecfg = load_cfgs()
    consumer = KafkaConsumer(
        kcfg["topics"]["cloudtrail"],
        kcfg["topics"]["okta"],
        kcfg["topics"]["zeek"],
        kcfg["topics"]["firewall"],
        bootstrap_servers=kcfg["bootstrap_servers"],
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        consumer_timeout_ms=1000
    )
    client = es_client(ecfg["host"])
    idx = index_name(ecfg["index_prefix"])
    client.indices.create(index=idx, ignore=400)

    model = None
    try:
        model = load("ml/model.pkl")
        print("[ML] Loaded ml/model.pkl")
    except Exception:
        print("[ML] No model found; using heuristic scoring. Run ml/train_model.py to train.")

    print("[ATDP] Consumer running...")
    while True:
        for msg in consumer:
            topic = msg.topic
            src = "cloudtrail" if topic==kcfg["topics"]["cloudtrail"] else                   "okta" if topic==kcfg["topics"]["okta"] else                   "zeek" if topic==kcfg["topics"]["zeek"] else                   "firewall"
            event = msg.value
            doc = normalize(event, src)

            ip = doc.get("ip")
            if ip:
                doc["virustotal"] = ip_reputation(ip)
                doc["abuseipdb"] = ip_abuse_score(ip)

            feats = compute_features(doc)
            score = score_anomaly(model, feats)
            doc["features"] = feats
            doc["anomaly_score"] = score

            # index to OpenSearch
            client.index(index=idx, document=doc)

            # alert
            if score >= ALERT_THRESHOLD:
                notify("🚨 ATDP Alert: Suspicious Activity", {
                    "source": src,
                    "event": doc.get("event"),
                    "ip": ip,
                    "actor": doc.get("actor"),
                    "score": round(score, 3),
                    "region": doc.get("region"),
                    "uri": doc.get("uri"),
                })

            print(f"[ATDP] {src} → indexed (score={score:.2f})")
        time.sleep(1)

if __name__ == "__main__":
    main()
