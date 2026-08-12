"""فحص حدود معدل Instagram API (instagrapi)"""
import time

from core.logger import Logger
from core.ratelimiter import TokenBucket
from core.report import report

def run(cfg, args):
    user = cfg["targets"].get("instagram_username")
    password = cfg["targets"].get("instagram_password")
    media_id = cfg["targets"].get("instagram_media_id")
    if not user or not password:
        Logger.fail("حدد instagram_username و instagram_password")
        return

    try:
        from instagrapi import Client
        from instagrapi.exceptions import ClientError, LoginRequired, ChallengeRequired
    except ImportError:
        Logger.fail("يجب تثبيت instagrapi: pip install instagrapi")
        return

    max_req = int(args.max or cfg.get("max_requests", 30))
    interval = float(args.interval or cfg.get("interval", 1.0))
    bucket = TokenBucket(rate=1.0 / max(interval, 0.2), capacity=2)
    results = {"ok": 0, "throttled": 0, "error": 0}
    start = time.time()

    Logger.info(f"حساب: {user} (media_id: {media_id or 'غير محدد'})")

    # تسجيل الدخول مرة واحدة
    cl = Client()
    try:
        cl.login(user, password)
        Logger.ok("تسجيل الدخول ناجح")
    except (LoginRequired, ChallengeRequired) as e:
        Logger.fail(f"فشل تسجيل الدخول: {e} (قد تحتاج لرمز تحقق)")
        return
    except Exception as e:
        Logger.fail(f"خطأ في تسجيل الدخول: {e}")
        return

    for i in range(1, max_req + 1):
        if not bucket.acquire(timeout=2):
            Logger.warn(f"معدل محلي — تأخير قبل #{i}")
        if args.dry_run:
            Logger.warn(f"[dry-run] إعجاب #{i} -> {media_id}")
            continue

        try:
            if media_id:
                # إرسال إعجاب على منشور محدد
                cl.media_like(media_id)
                results["ok"] += 1
                Logger.ok(f"#{i} تم الإعجاب")
            else:
                # بديل: جلب معلومات المنشورات (طلب GET) لقياس الحد
                cl.user_medias(cl.user_id, 1)
                results["ok"] += 1
                Logger.ok(f"#{i} جلب المنشورات")
        except ClientError as e:
            # التحقق من رسائل التقييد
            msg = str(e).lower()
            if any(x in msg for x in ("429", "throttled", "rate limit", "feedback_required", "challenge")):
                results["throttled"] += 1
                Logger.warn(f"#{i} تقييد: {e}")
            else:
                results["error"] += 1
                Logger.fail(f"#{i} خطأ: {e}")
        except Exception as e:
            results["error"] += 1
            Logger.fail(f"#{i} {e}")
        time.sleep(interval)

    report("إنستغرام / API", results, time.time() - start)
