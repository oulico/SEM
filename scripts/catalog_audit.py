#!/usr/bin/env python3
"""카탈로그 헬스체크: update.json(구) 또는 apps.json(신)의 모든 APK URL을 검사해 리포트.

사용:
  python3 scripts/catalog_audit.py <url-or-file> [--json out.json]

리포트 항목: URL 생존(HTTP), Content-Type이 APK인지, Content-Length, 카탈로그 버전/최신 배포 버전 비교(가능한 경우).
"""
import json, sys, urllib.request, concurrent.futures as cf

UA = "Mozilla/5.0 (Linux; Android 9) SEM-Audit/0.1"


def load(src):
    if src.startswith("http"):
        req = urllib.request.Request(src, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    with open(src) as f:
        return json.load(f)


def entries(doc):
    """구 update.json 포맷과 신 apps.json 포맷을 모두 지원."""
    if "app" in doc:  # 구 포맷
        for a in doc["app"]:
            yield {"package": a["package"], "label": a.get("label"), "version": a.get("version"),
                   "url": a.get("apk_url"), "min_sdk": a.get("minimum_android_sdk")}
    else:  # 신 포맷: {"apps": [{"package":..., "variants":[{version, url, min_sdk}]}]}
        for a in doc.get("apps", []):
            for v in a.get("variants", []):
                yield {"package": a["package"], "label": a.get("label"), "version": v.get("version"),
                       "url": v.get("url"), "min_sdk": v.get("min_sdk")}


def check(e):
    out = dict(e, status=None, ctype=None, length=None)
    out["error"] = None
    try:
        req = urllib.request.Request(e["url"], method="GET",
                                     headers={"User-Agent": UA, "Range": "bytes=0-0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            out["status"] = r.status
            out["ctype"] = r.headers.get("Content-Type")
            out["length"] = r.headers.get("Content-Range") or r.headers.get("Content-Length")
    except Exception as ex:
        out["status"] = getattr(ex, "code", None)
        out["error"] = f"{type(ex).__name__}: {str(ex)[:120]}"
    return out


def main():
    src = sys.argv[1]
    doc = load(src)
    es = list(entries(doc))
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(check, es))
    ok = [r for r in res if r["status"] in (200, 206)]
    print(f"alive {len(ok)}/{len(res)}")
    for r in sorted(res, key=lambda x: (x["status"] not in (200, 206), x["package"])):
        flag = "OK " if r["status"] in (200, 206) else "BAD"
        print(f"{flag} {r['status']} {r['package']:<34} v{r['version']:<24} {r['error'] or ''}")
    if "--json" in sys.argv:
        p = sys.argv[sys.argv.index("--json") + 1]
        json.dump(res, open(p, "w"), ensure_ascii=False, indent=1)
        print("saved", p)
    return 0 if len(ok) == len(res) else 1


if __name__ == "__main__":
    sys.exit(main())
