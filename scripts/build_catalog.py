#!/usr/bin/env python3
"""[sem-next] 카탈로그 생성기 — 패키지별 최신 APK/XAPK 메타데이터를 실측해 catalog/apps.json 생성.

핵심 원칙: "최신"이 아니라 **기기 API에서 실제로 설치 가능한 최신**.
각 variant 는 min_sdk 를 포함하고, 앱은 자기 API 로 필터링해 쓴다.

사용:
  python3 scripts/build_catalog.py                     # 기본 패키지 목록 전체
  python3 scripts/build_catalog.py --only com.initialcoms.ridi
"""
import argparse, json, datetime, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from xapk_meta import meta  # noqa: E402

APKPURE_XAPK = "https://d.apkpure.com/b/XAPK/{pkg}?version=latest"
APKPURE_APK = "https://d.apkpure.com/b/APK/{pkg}?version=latest"

# 국내 주요 이북 앱 (2026-11 기준 패키지명)
DEFAULT_APPS = [
    ("com.initialcoms.ridi", "리디"),
    ("kr.co.millie.millieshelf", "밀리의 서재"),
    ("kr.co.millie.eink", "밀리의 서재 E ink"),
    ("com.kyobo.ebook.common.b2c", "교보eBook"),
    ("com.kyobo.ebook.eink", "교보eBook EInk"),
    ("com.yes24.ebook.fourth", "예스24 eBook"),
    ("com.yes24.ebook.einkstore", "MY YES (예스24 Eink)"),
    ("kr.co.aladin.ebook", "알라딘 eBook"),
    ("kr.co.aladin.elibrary", "알라딘 전자도서관"),
    ("com.bookcube.bookplayer", "북큐브"),
    ("com.nhn.android.nbooks.full", "네이버 시리즈"),
    ("com.kakao.page", "카카오페이지"),
    ("com.novelpia.android.me", "노벨피아"),
    ("kr.munpia.forandroid", "문피아"),
    ("com.joara.mobile", "조아라"),
    ("com.amazon.kindle", "Amazon Kindle"),
    ("com.overdrive.mobile.android.libby", "Libby"),
]


def fetch(pkg):
    """XAPK 우선, 실패하면 단일 APK 경로로 재시도. 메타는 zip 중앙디렉터리만 읽어 가볍다."""
    for url in (APKPURE_XAPK.format(pkg=pkg), APKPURE_APK.format(pkg=pkg)):
        m = meta(url)
        if m.get("kind") == "xapk":
            m["url"] = url
            m["format"] = "xapk"
            return m
        # 단일 APK: minSdk 를 알 수 없음 → aapt2 필요(무거움). 존재/크기만 기록.
        if m.get("size"):
            return {"src": url, "url": url, "format": "apk", "size": m["size"],
                    "kind": "apk-or-unknown", "package": pkg}
    return {"package": pkg, "error": "not found"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--out", default="catalog/apps.json")
    args = ap.parse_args()

    apps_in = [a for a in DEFAULT_APPS if not args.only or a[0] in args.only]
    apps = []
    for pkg, label in apps_in:
        m = fetch(pkg)
        if m.get("error"):
            print(f"✗ {label:<18} {pkg}: {m['error']}")
            apps.append({"package": pkg, "label": label, "variants": [], "notes": "조회 실패"})
            continue
        min_sdk = m.get("min_sdk")
        try:
            min_sdk = int(min_sdk) if min_sdk is not None else None
        except ValueError:
            min_sdk = None
        v = {
            "version": m.get("version"),
            "version_code": m.get("version_code"),
            "min_sdk": min_sdk,
            "target_sdk": m.get("target_sdk"),
            "splits": m.get("splits") or [],
            "format": m.get("format", "apk"),
            "url": m.get("url"),
            "size": m.get("size"),
            "sha256": None,
            "status": "remote",
            "source": {"type": "mirror", "name": "apkpure"},
            "last_check": datetime.date.today().isoformat(),
        }
        apps.append({"package": pkg, "label": label, "variants": [v], "patches": []})
        sdk_txt = f"minSdk={min_sdk}" if min_sdk else "minSdk=?"
        ok28 = "✅ API28" if (min_sdk or 99) <= 28 else "❌ API28"
        ver_txt = str(m.get("version") or "?")
        print(f"✔ {label:<18} {ver_txt:<14} {sdk_txt:<11} {ok28}  {m.get('format')}")

    doc = {
        "schema_version": 2,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "generator": "scripts/build_catalog.py",
        "apps": apps,
    }
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    json.dump(doc, open(args.out, "w"), ensure_ascii=False, indent=1)
    usable = sum(1 for a in apps if any((v.get("min_sdk") or 99) <= 28 for v in a["variants"]))
    print(f"\n{args.out}: {len(apps)}개 앱, API 28 설치 가능 {usable}개")


if __name__ == "__main__":
    main()
