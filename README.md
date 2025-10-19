# Adaptive Threat Detection Pipeline (ATDP)

Enterprise-SOC automation & cloud threat detection framework that ingests logs (AWS CloudTrail,
Okta MFA/SSO, Zeek, firewall), enriches events with threat intelligence, applies ML-based
behavioral analysis, and sends real-time alerts to Slack/Teams.

## Architecture

```
[Data Sources]
  ├── AWS CloudTrail / GuardDuty
  ├── Okta MFA & SSO
  ├── pfSense / firewall
  └── Zeek logs
         │
         ▼
[Ingestion Layer]            [Processing Layer]
Kafka/Redpanda  ◀────────►  Python consumers (normalize → enrich → score → index)
         │
         ▼
[Storage & Search]
OpenSearch (Elasticsearch API compatible) + Dashboards
         │
         ▼
[Alerting & Automation]
Slack/Teams Webhooks (future: EventBridge/Lambda, TheHive/ServiceNow)
```

## Quick Start (Local, with sample data)

1) **Prereqs**: Docker, Docker Compose, Python 3.10+  
2) **Start infra**:  
```bash
docker compose up -d
```
3) **Install Python deps**:  
```bash
python -m venv .venv && . .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
4) **Load sample data to Kafka** (simulates CloudTrail/Okta/Zeek/firewall):  
```bash
python producers/cloudtrail_producer.py --sample
python producers/okta_producer.py --sample
python producers/zeek_producer.py --sample
python producers/firewall_producer.py --sample
```
5) **Run the consumer** (normalize → enrich → score → index → alert):  
```bash
export VT_API_KEY="replace_me"            # VirusTotal (optional for demo)
export ABUSEIPDB_API_KEY="replace_me"     # AbuseIPDB (optional for demo)
export SLACK_WEBHOOK_URL="replace_me"     # Slack incoming webhook (optional)
python consumers/consumer_main.py
```

6) **Train the model (optional)**:  
```bash
python ml/train_model.py
```
A `ml/model.pkl` is created. The consumer loads it automatically if present.

7) **Open OpenSearch Dashboards**: http://localhost:5601 (user: admin / pass: admin)  
   - Import `dashboards/opensearch_saved_objects.ndjson` for a starter dashboard.
   - Search the `atdp-*` indices to view enriched events.

## Topics & Indices

Kafka topics (created on publish):
- `cloudtrail_raw`, `okta_raw`, `zeek_raw`, `firewall_raw`
- `atdp_enriched` (post-enrichment bus, optional)

OpenSearch index pattern:
- `atdp-*` (e.g., `atdp-2025.10.19`)

## Environment Variables

- `OPENSEARCH_HOST` (default: `http://localhost:9200`)
- `SLACK_WEBHOOK_URL` (optional)
- `VT_API_KEY` (optional) — VirusTotal
- `ABUSEIPDB_API_KEY` (optional)
- `ATDP_ALERT_THRESHOLD` (default: `0.8` anomaly score)

## Notes

- No real cloud credentials are required to run the sample pipeline. Producers can use `--sample` to send synthetic events.
- Replace API keys to enable live enrichment. Without keys, the enrichment layer will stub responses.
- This repo is educational but production-ready patterns are followed: config isolation, structured logging, graceful shutdowns, schema normalization, and decoupled modules.

## MIT License
See [LICENSE](LICENSE).
