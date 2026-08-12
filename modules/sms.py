"""فحص حدود معدل بوابة SMS عبر SMTP-to-SMS"""
import smtplib
import time

from core.logger import Logger
from core.ratelimiter import TokenBucket
from core.report import report
from core.target import validate_phone

GATEWAYS = {
    "att": "txt.att.net", "verizon": "vtext.com",
    "tmobile": "tmomail.net", "sprint": "messaging.sprintpcs.com",
    "googlefi": "msg.fi.google.com", "boost": "myboostmobile.com",
    "usc": "email.uscc.net", "cricket": "sms.mycricket.com",
    "metropcs": "mymetropcs.com",
}
THROTTLE_CODES = {421, 450, 451, 452, 554}

def run(cfg, args):
    phone = validate_phone(cfg["targets"]["phone"])
    carrier = cfg.get("sms_carrier", "att").lower()
    gateway = GATEWAYS.get(carrier)
    if not gateway:
        Logger.fail(f"مزوّد غير معروف: {carrier}")
        return

    to_addr = f"{phone.lstrip('+')}@{gateway}"
    smtp_host = cfg.get("smtp_host", "localhost")
    smtp_port = int(cfg.get("smtp_port", 25))
    sender = cfg["targets"].get("email") or "rl-probe@lab.local"
    max_req = int(args.max or cfg.get("max_requests", 50))
    interval = float(args.interval or cfg.get("interval", 1.0))

    bucket = TokenBucket(rate=1.0 / max(interval, 0.2), capacity=3)
    results = {"ok": 0, "throttled": 0, "error": 0}
    start = time.time()

    Logger.info(f"الهدف: {phone} عبر {gateway} (SMTP {smtp_host}:{smtp_port})")

    for i in range(1, max_req + 1):
        if not bucket.acquire(timeout=2):
            Logger.warn(f"معدل محلي — تأخير قبل الطلب #{i}")
        if args.dry_run:
            Logger.warn(f"[dry-run] طلب #{i} -> {to_addr}")
            continue
        try:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as s:
                s.ehlo_or_helo_if_needed()
                body = (f"From: {sender}\r\nTo: {to_addr}\r\n"
                        f"Subject: RL-PROBE {i}\r\n\r\nProbe #{i}\r\n")
                s.sendmail(sender, [to_addr], body)
            results["ok"] += 1
            Logger.ok(f"#{i} قُبلت الرسالة")
        except smtplib.SMTPServerDisconnected:
            results["throttled"] += 1
            Logger.warn(f"#{i} أُغلق الاتصال — مؤشر تقييد")
        except smtplib.SMTPException as e:
            # التحقق من وجود رمز الخطأ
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

    report("SMS / SMTP-to-SMS", results, time.time() - start)
