#!/usr/bin/env python3
"""المدخل الرئيسي لـ RateLimitLab"""
import argparse
import sys
import yaml

from core.logger import Logger

def load_config(path):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def main():
    Logger.banner()

    parser = argparse.ArgumentParser(
        description="RateLimitLab - فحص حدود معدل الخدمات المختلفة"
    )
    parser.add_argument(
        "--module", "-m", required=True,
        choices=["sms", "email", "call", "telegram", "whatsapp", "facebook", "instagram"],
        help="الوحدة المراد تشغيلها"
    )
    parser.add_argument("--config", "-c", default="config.yaml", help="مسار ملف الإعدادات")
    parser.add_argument("--max", "-M", type=int, help="عدد الطلبات (يتجاوز config)")
    parser.add_argument("--interval", "-i", type=float, help="الفاصل الزمني بالثواني")
    parser.add_argument("--dry-run", "-d", action="store_true", help="محاكاة بدون إرسال حقيقي")
    args = parser.parse_args()

    try:
        cfg = load_config(args.config)
    except Exception as e:
        Logger.fail(f"فشل تحميل {args.config}: {e}")
        sys.exit(1)

    # استيراد الوحدة المطلوبة وتشغيلها
    try:
        module = __import__(f"modules.{args.module}", fromlist=["run"])
        module.run(cfg, args)
    except ImportError as e:
        Logger.fail(f"الوحدة {args.module} غير موجودة: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
