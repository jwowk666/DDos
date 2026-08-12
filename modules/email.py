"""فحص حدود معدل خادم SMTP"""
import smtplib
import time

from core.logger import Logger
from core.ratelimiter import TokenBucket
from core.report import report

THROTTLE_CODES = {421, 450, 451, 452, 554}

def run(cfg, args):
    host = cfg["targets"].get("smtp_server")
    if not host:
        Logger.fail("حدد smtp_server في config.yaml")
        return
    port = int(cfg.get("smtp_port", 25))
    inbox = cfg["targets"].get("email")
    sender = cfg.get("smtp_user") or "rl-probe@lab.local"
    password = cfg.get("smtp_password", "")
    use_tls = bool(cfg.get("smtp_tls", False))
    max_req = int(args.max or cfg.get("max_requests", 50))
    interval = float(args.interval or cfg.get("interval", 1.0))

    bucket = TokenBucket(rate=1.0 / max(interval, 0.2), capacity=3)
    results = {"ok": 0, "throttled": 0, "error": 0}
    start = time.time()

    Logger.info(f"الهدف: {host}:{port} (TLS: {use_tls})")

    for i in range(1, max_req + 1):
        if not bucket.acquire(timeout=2):
            Logger.warn(f"معدل محلي — تأخير قبل #{i}")
        if args.dry_run:
            Logger.warn(f"[dry-run] رسالة #{i} -> {host}:{port}")
            continue
        try:
            with smtplib.SMTP(host, port, timeout=10) as s:
                s.ehlo()
                if use_tls:
                    s.starttls()
                    s.ehlo()
                if password:
                    s.login(sender, password)
                body = (f"From: {sender}\r\nTo: {inbox or sender}\r\n"
                        f"Subject: RL-PROBE {i}\r\n\r\nProbe #{i}\r\n")
                s.sendmail(sender, [inbox or sender], body)
            results["ok"] += 1
            Logger.ok(f"#{i} قُبلت")
        except smtplib.SMTPServerDisconnected:
            results["throttled"] += 1
            Logger.warn(f"#{i} إغلاق اتصال — تقييد محتمل")
        except smtplib.SMTPException as e:
            if hasattr(e, 'smtp_code') and e.smtp_code in THROTTLE_CODES:
                results["throttled"] += 1
                Logger.warn(f"#{i} رمز {e.smtp_code} — تقييد")
            else:
                results["error"] += 1
                Logger.fail(f"#{i} SMTP خطأ: {e}")
        except Exception as e:
            results["error"] += 1
            Logger.fail(f"#{i} {e}")
        time.sleep(interval)

    report("البريد / SMTP", results, time.time() - start)
