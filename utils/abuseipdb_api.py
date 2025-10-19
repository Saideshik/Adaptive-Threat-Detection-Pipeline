import os, requests

ABUSEIPDB_API_KEY = os.getenv("ABUSEIPDB_API_KEY")

def ip_abuse_score(ip: str):
    if not ABUSEIPDB_API_KEY:
        return {"vendor": "abuseipdb", "ip": ip, "abuse_confidence_score": 15}
    try:
        params = {"ipAddress": ip, "maxAgeInDays": "90"}
        headers = {"Key": ABUSEIPDB_API_KEY, "Accept": "application/json"}
        r = requests.get("https://api.abuseipdb.com/api/v2/check", params=params, headers=headers, timeout=10)
        data = r.json().get("data", {})
        return {"vendor": "abuseipdb", "ip": ip, "abuse_confidence_score": data.get("abuseConfidenceScore", 0)}
    except Exception:
        return {"vendor": "abuseipdb", "ip": ip, "abuse_confidence_score": 0}
