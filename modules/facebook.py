"""فحص حدود معدل Graph API"""
import time
import requests

from core.logger import Logger
from core.ratelimiter import TokenBucket
from core.report import report

GRAPH = "https://graph.facebook.com/v19.0/{page_id}/feed"

def run(cfg, args):
    token = cfg["targets"].get("facebook_token")
    page = cfg["targets"].get("facebook_page_id")
    if not token or not page:
        Logger.fail("حدد facebook_token و facebook_page_id")
        return

    max_req = int(args.max or cfg.get("max_requests", 30))
    interval = float(args.interval or cfg.get("interval", 1.0))
    bucket = TokenBucket(rate=1.0 / max(interval, 0.2), capacity=2)
    results = {"ok": 0, "throttled": 0, "error": 0}
    start = time.time()

    Logger.info(f"الصفحة: {page}")

    for i in range(1, max_req + 1):
        if not bucket.acquire(timeout=2):
            Logger.warn(f"معدل محلي — تأخير قبل #{i}")
        if args.dry_run:
            Logger.warn(f"[dry-run] منشور #{i} -> {page}")
            continue
        try:
            r = requests.post(
                GRAPH.format(page_id=page),
                params={"access_token": token, "message": f"RL-PROBE {i}"},
                timeout=20,
            )
            j = r.json()
            err = j.get("error", {})
            code = err.get("code")
            if r.status_code == 429 or code in (4, 613, 32):
                results["throttled"] += 1
                Logger.warn(f"#{i} تقييد — رمز {code or r.status_code}")
            elif r.status_code == 200:
                results["ok"] += 1
                Logger.ok(f"#{i} نُشر (id: {j.get('id', '')})")
            else:
                results["error"] += 1
                Logger.fail(f"#{i} رمز {code or r.status_code}: {err.get('message', '')[:120]}")
        except requests.RequestException as e:
            results["error"] += 1
            Logger.fail(f"#{i} {e}")
        time.sleep(interval)

    report("فيسبوك / Graph API", results, time.time() - start)
