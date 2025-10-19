import argparse, json, time, yaml
from kafka import KafkaProducer

def get_producer(bootstrap_servers):
    return KafkaProducer(bootstrap_servers=bootstrap_servers, value_serializer=lambda v: json.dumps(v).encode("utf-8"))

def load_cfg():
    with open("config/kafka_config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def sample_events():
    with open("sample_data/firewall.json", "r", encoding="utf-8") as f:
        return json.load(f)

def main(sample: bool):
    cfg = load_cfg()
    producer = get_producer(cfg["bootstrap_servers"])
    topic = cfg["topics"]["firewall"]
    events = sample_events() if sample else []
    for e in events:
        producer.send(topic, e)
        print("[firewall] sent:", e.get("src_ip"), "→", e.get("dst_ip"), e.get("dst_port"))
        time.sleep(0.5)
    producer.flush()

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="Send sample firewall events")
    args = ap.parse_args()
    main(args.sample)
