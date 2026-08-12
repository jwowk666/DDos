"""تقرير موحّد بنتائج الفحص"""
from core.logger import Logger

def report(module, results, elapsed):
    total = results["ok"] + results["throttled"] + results["error"]
    Logger.info("=" * 48)
    Logger.info(f"تقرير: {module}")
    Logger.info(f"إجمالي الطلبات: {total} — المدة: {elapsed:.1f} ثانية")
    Logger.ok(f"ناجحة: {results['ok']}")
    Logger.warn(f"مقيّدة/محظورة: {results['throttled']}")
    Logger.fail(f"أخطاء: {results['error']}")
    if results["throttled"] and results["ok"]:
        Logger.warn(f"عتبة التقييد ظهرت تقريبًا عند الطلب #{results['ok'] + 1}")
    Logger.info("=" * 48)
