"""فحص حدود معدل WhatsApp Business Cloud API"""
import time
import requests

from core.logger import Logger
from core.ratelimiter import TokenBucket
from core.report import report

GRAPH = "https://graph.facebook.com/v19.0/{phone_id}/messages"

def run(cfg, args):
    token = cfg["targets"].get("whatsapp_token")
    phone_id = cfg["targets"].get("whatsapp_phone_id")
    to = cfg["targets"].get("whatsapp_to")
    if not all([token, phone_id, to]):
        Logger.fail("حدد whatsapp_token و whatsapp_phone_id و whatsapp_to")
        return

    max_req = int(args.max or cfg.get("max_requests", 30))
    interval = float(args.interval or cfg.get("interval", 1.0))
    bucket = TokenBucket(rate=1.0 / max(interval, 0.2), capacity=2)
    results = {"ok": 0, "throttled": 0, "error": 0}
    start = time.time()

    Logger.info(f"رقم الإرسال: {phone_id} — إلى: {to}")

    for i in range(1, max_req + 1):
        if not bucket.acquire(timeout=2):
            Logger.warn(f"معدل محلي — تأخير قبل #{i}")
        if args.dry_run:
            Logger.warn(f"[dry-run] رسالة #{i} -> {to}")
            continue
        try:
            r = requests.post(
                GRAPH.format(phone_id=phone_id),
                headers={"Authorization": f"Bearer {token}"},
                json={"messaging_product": "whatsapp", "to": to,
                      "type": "text", "text": {"body": f"RL-PROBE {i}"}},
                timeout=20,
            )
            j = r.json()
            err = j.get("error", {})
            code = err.get("code")
            if r.status_code == 429 or code in (131026, 130429):
                results["throttled"] += 1
                Logger.warn(f"#{i} تقييد — رمز {code or r.status_code}")
            elif r.status_code == 200:
                results["ok"] += 1
                Logger.ok(f"#{i} أُرسلت")
            else:
                results["error"] += 1
                Logger.fail(f"#{i} رمز {code or r.status_code}: {err.get('message', '')[:120]}")
        except requests.RequestException as e:
            results["error"] += 1
            Logger.fail(f"#{i} {e}")
        time.sleep(interval)

    report("واتساب / Cloud API", results, time.time() - start)
