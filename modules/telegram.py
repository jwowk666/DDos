"""فحص حدود معدل Bot API"""
import time
import requests

from core.logger import Logger
from core.ratelimiter import TokenBucket
from core.report import report

API = "https://api.telegram.org/bot{token}/{method}"

def run(cfg, args):
    token = cfg["targets"].get("telegram_bot_token")
    chat = cfg["targets"].get("telegram_chat_id")
    if not token or not chat:
        Logger.fail("حدد telegram_bot_token و telegram_chat_id")
        return

    max_req = int(args.max or cfg.get("max_requests", 50))
    interval = float(args.interval or cfg.get("interval", 0.5))
    bucket = TokenBucket(rate=1.0 / max(interval, 0.1), capacity=3)
    results = {"ok": 0, "throttled": 0, "error": 0}
    start = time.time()

    Logger.info(f"بوت: {token[:8]}... — محادثة: {chat}")

    for i in range(1, max_req + 1):
        if not bucket.acquire(timeout=2):
            Logger.warn(f"معدل محلي — تأخير قبل #{i}")
        if args.dry_run:
            Logger.warn(f"[dry-run] sendMessage #{i} -> {chat}")
            continue
        try:
            r = requests.post(
                API.format(token=token, method="sendMessage"),
                json={"chat_id": chat, "text": f"RL-PROBE {i}"},
                timeout=20,
            )
            if r.status_code == 429:
                retry = r.json().get("parameters", {}).get("retry_after", 1)
                results["throttled"] += 1
                Logger.warn(f"#{i} 429 — retry_after={retry} ثانية")
                time.sleep(min(int(retry), 5))
            elif r.status_code == 200:
                results["ok"] += 1
                Logger.ok(f"#{i} أُرسلت")
            elif r.status_code == 403:
                results["error"] += 1
                Logger.fail(f"#{i} 403 — البوت محظور من المحادثة")
            else:
                results["error"] += 1
                Logger.fail(f"#{i} HTTP {r.status_code}: {r.text[:120]}")
        except requests.RequestException as e:
            results["error"] += 1
            Logger.fail(f"#{i} {e}")
        time.sleep(interval)

    report("تيليجرام / Bot API", results, time.time() - start)
