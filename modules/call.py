"""فحص حدود معدل خادم SIP/VoIP"""
import random
import socket
import time

from core.logger import Logger
from core.ratelimiter import TokenBucket
from core.report import report

def _make_request(dst_host, tag, method="OPTIONS"):
    return (f"{method} sip:{dst_host} SIP/2.0\r\n"
            f"Via: SIP/2.0/UDP 127.0.0.1:{random.randint(40000, 60000)};branch=z9hG4bK{tag}\r\n"
            f"Max-Forwards: 70\r\n"
            f"To: <sip:probe@{dst_host}>\r\n"
            f"From: <sip:probe@{dst_host}>;tag={tag}\r\n"
            f"Call-ID: {tag}@probe\r\n"
            f"CSeq: {random.randint(1, 20)} {method}\r\n"
            f"Content-Length: 0\r\n\r\n")

def run(cfg, args):
    host = cfg["targets"].get("sip_host")
    if not host:
        Logger.fail("حدد sip_host في config.yaml")
        return
    port = int(cfg.get("sip_port", 5060))
    max_req = int(args.max or cfg.get("max_requests", 50))
    interval = float(args.interval or cfg.get("interval", 0.5))
    timeout = float(cfg.get("sip_timeout", 3))

    bucket = TokenBucket(rate=1.0 / max(interval, 0.1), capacity=2)
    results = {"ok": 0, "throttled": 0, "error": 0}
    start = time.time()

    Logger.info(f"الهدف: {host}:{port} (UDP SIP)")

    for i in range(1, max_req + 1):
        if not bucket.acquire(timeout=2):
            Logger.warn(f"معدل محلي — تأخير قبل #{i}")
        if args.dry_run:
            Logger.warn(f"[dry-run] OPTIONS #{i} -> {host}:{port}")
            continue
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(timeout)
        try:
            sock.sendto(_make_request(host, f"probe{i}").encode(), (host, port))
            try:
                data, _ = sock.recvfrom(2048)
                code = data.split(b" ", 2)[1].decode(errors="ignore")
                if code.startswith(("2", "4", "5")):
                    results["ok"] += 1
                    Logger.ok(f"#{i} استجابة SIP {code}")
                else:
                    results["error"] += 1
                    Logger.fail(f"#{i} استجابة غير متوقعة: {code}")
            except socket.timeout:
                results["throttled"] += 1
                Logger.warn(f"#{i} لا استجابة — الخادم يتجاهل/يقيّد")
        except OSError as e:
            results["error"] += 1
            Logger.fail(f"#{i} {e}")
        finally:
            sock.close()
        time.sleep(interval)

    report("الاتصالات / SIP", results, time.time() - start)
