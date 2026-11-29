#!/usr/bin/env python3
"""[sem-next] catalog/apps.json(v2) → legacy update.json 호환 포맷 내보내기.

앱 1.0.06 이 읽는 형식은 여전히 legacy 다(단일 version/apk_url/update_history).
스키마 v2 로 계속 수집하면서, 배포용으로 legacy 뷰를 생성해 R2/깃허브에 올린다.

사용:
  python3 scripts/export_legacy.py --catalog catalog/apps.json --out catalog/update.json \
      --public-base https://pub-xxxx.r2.dev
"""
import argparse, json, datetime, pathlib


def pick(variants, api=28):
    """API 28 에서 설치 가능한 것 중 가장 높은 version_code 선택(없으면 최신)."""
    ok = [v for v in variants if (v.get("min_sdk") or 999) <= api]
    pool = ok or variants
    if not pool:
        return None
    return max(pool, key=lambda v: (int(v.get("version_code") or 0)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="catalog/apps.json")
    ap.add_argument("--out", default="catalog/update.json")
    ap.add_argument("--public-base", default="")
    ap.add_argument("--api", type=int, default=28)
    ap.add_argument("--app-dir", default="", help="앱별 update_history.json 을 쓸 디렉터리")
    args = ap.parse_args()

    cat = json.load(open(args.catalog))
    apps = []
    for a in cat["apps"]:
        v = pick(a.get("variants") or [], args.api)
        if not v or not v.get("url"):
            continue
        url = v["url"]
        if args.public_base and not url.startswith("http"):
            url = args.public_base.rstrip("/") + "/" + url.lstrip("/")
        apps.append({
            "label": a.get("label") or a["package"],
            "package": a["package"],
            # icon_url 이 null 이면 앱이 아이콘 다운로드에서 예외를 내고 새로고침 전체가 실패한다.
            "icon_url": a.get("icon_url") or f"{(args.public_base or '').rstrip('/')}/icon_placeholder.png",
            "apk_url": url,
            "apk_size": v.get("size"),
            "icon_version": 0,
            "version": v.get("version"),
            "version_code": v.get("version_code"),
            "date": v.get("last_check"),
            "date_count": 0,
            "is_update_target": True,
            # legacy 앱은 이 URL을 무조건 다운로드한다(빈 문자열이면 새로고침 전체가 실패).
            "update_history": f"{(args.public_base or '').rstrip('/')}/app/{a['package']}/update_history.json",
            "minimum_android_sdk": v.get("min_sdk"),
            "sha256": v.get("sha256"),
            "format": v.get("format"),
        })

    doc = {
        "notice": {"id": int(datetime.datetime.now().strftime("%Y%m%d%H")),
                   "context": "카탈로그가 자동 생성되었습니다. 문의는 저장소 이슈로."},
        "update_version": "1.0.06",
        "update_date": "2023-07-11",
        "update_url": "",
        "update_history": "빌드 스크립트로 생성된 카탈로그",
        "update_type": 0,
        "update_minimum_version_code": 0,
        "app": apps,
    }
    if args.app_dir:
        import os
        for x in apps:
            d = pathlib.Path(args.app_dir) / "app" / x["package"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "update_history.json").write_text(json.dumps(
                {"context": f"[{x['label']}] {x['version']} 기준 카탈로그"}, ensure_ascii=False))

    json.dump(doc, open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"{args.out}: {len(apps)}개 앱 (API {args.api} 기준 최적 버전)")


if __name__ == "__main__":
    main()
