import os, requests

VT_API_KEY = os.getenv("VT_API_KEY")

def ip_reputation(ip: str):
    if not VT_API_KEY:
        # stubbed response for demo
        return {"vendor": "vt", "ip": ip, "score": 0.2, "tags": []}
    try:
        headers = {"x-apikey": VT_API_KEY}
        r = requests.get(f"https://www.virustotal.com/api/v3/ip_addresses/{ip}", headers=headers, timeout=10)
        data = r.json()
        score = data.get("data", {}).get("attributes", {}).get("reputation", 0)
        return {"vendor": "vt", "ip": ip, "score": score, "tags": data.get("data", {}).get("attributes", {}).get("tags", [])}
    except Exception:
        return {"vendor": "vt", "ip": ip, "score": 0.0, "tags": []}
