import os, json, requests

WEBHOOK = os.getenv("SLACK_WEBHOOK_URL")

def notify(title: str, payload: dict):
    if not WEBHOOK:
        print("[SLACK] Webhook not set; printing locally:", title, json.dumps(payload))
        return
    msg = {
        "text": f"*{title}*",
        "blocks": [
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*{title}*"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": "```" + json.dumps(payload, indent=2) + "```"}}
        ]
    }
    try:
        r = requests.post(WEBHOOK, json=msg, timeout=10)
        r.raise_for_status()
    except Exception as e:
        print("[SLACK] Error:", e)
