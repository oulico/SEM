#!/usr/bin/env python3
"""구 update.json(2023/2024 포맷) → 신 catalog/apps.json (schema v2) 변환 + 보강.

사용: python3 scripts/migrate_catalog.py <legacy.json> <out.json> [--health data/url_health.json]

신 포맷 원칙
- 앱 1개 = package 1개, 앱 안에 variants[](버전 × minSdk × ABI × 소스) 를 둔다.
- 링크 생존 여부는 별도 필드(status)로 남기고, 죽은 링크도 기록은 보존한다(역사/복원 근거).
"""
import json, sys, datetime, hashlib, os

SCHEMA_VERSION = 2


def norm_sdk(v):
    try:
        return int(str(v).strip())
    except Exception:
        return None


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    legacy = json.load(open(sys.argv[1]))
    health = {}
    if "--health" in sys.argv:
        for h in json.load(open(sys.argv[sys.argv.index("--health") + 1])):
            health[h["package"]] = h

    apps = []
    for a in legacy.get("app", []):
        h = health.get(a["package"], {})
        alive = h.get("status") in (200, 206)
        variant = {
            "version": a.get("version"),
            "version_code": a.get("version_code"),
            "min_sdk": norm_sdk(a.get("minimum_android_sdk")),
            "target_sdk": None,
            "abis": [],
            "url": a.get("apk_url"),
            "size": a.get("apk_size"),
            "sha256": None,
            "release_date": a.get("date"),
            "source": {"type": "mirror", "name": "repo.senia.kr (legacy)"},
            "verified": False,
            "status": "alive" if alive else "dead",
            "last_check": datetime.date.today().isoformat(),
        }
        patches = []
        p = a.get("patch_info")
        if p:
            patches.append({
                "version": p.get("version"),
                "url": p.get("apk_url"),
                "size": p.get("apk_size"),
                "status": "unknown",
            })
        apps.append({
            "package": a["package"],
            "label": a.get("label"),
            "icon_url": a.get("icon_url"),
            "official_download": None,
            "legacy": {"update_history_url": a.get("update_history"),
                       "is_update_target": a.get("is_update_target"),
                       "is_patched": a.get("is_patched")},
            "variants": [variant],
            "patches": patches,
            "notes": "legacy import — URL 사망, 최신 버전 재수집 필요" if not alive else "",
        })

    out = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "generator": "scripts/migrate_catalog.py",
        "apps": sorted(apps, key=lambda x: (x["label"] or "")),
    }
    json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    alive = sum(1 for a in apps if a["variants"][0]["status"] == "alive")
    print(f"wrote {sys.argv[2]}: {len(apps)} apps, alive variants {alive}/{len(apps)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
