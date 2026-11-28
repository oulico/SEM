#!/usr/bin/env python3
"""APK 프로브: aapt2 badging으로 minSdk/targetSdk/ABI/versionCode/버전명을 뽑아 JSON으로.

사용:
  python3 scripts/apk_probe.py <apk> [<apk> ...]        # 사람이 읽는 출력
  python3 scripts/apk_probe.py --json *.apk             # JSON 배열 출력

aapt2 위치: $ANDROID_HOME/build-tools/<latest>/aapt2 (없으면 PATH의 aapt2)
"""
import json, os, re, subprocess, sys
from pathlib import Path


def find_aapt2():
    home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if home:
        cands = sorted(Path(home, "build-tools").glob("*/aapt2")) if Path(home, "build-tools").exists() else []
        if cands:
            return str(cands[-1])
    return "aapt2"


def probe(apk, aapt2=None):
    aapt2 = aapt2 or find_aapt2()
    out = {"file": str(apk), "size": Path(apk).stat().st_size if Path(apk).exists() else None}
    try:
        txt = subprocess.run([aapt2, "dump", "badging", str(apk)],
                             capture_output=True, text=True, timeout=180).stdout
    except Exception as e:
        return dict(out, error=f"{type(e).__name__}: {e}")
    if not txt:
        return dict(out, error="aapt2 returned nothing (손상/스플릿 base 아님?)")

    m = re.search(r"package: name='([^']+)' versionCode='([^']*)' versionName='([^']*)'", txt)
    if m:
        out.update(package=m.group(1), version_code=m.group(2), version=m.group(3))
    m = re.search(r"sdkVersion:'([^']+)'", txt)
    out["min_sdk"] = m.group(1) if m else None
    m = re.search(r"targetSdkVersion:'([^']+)'", txt)
    out["target_sdk"] = m.group(1) if m else None
    out["abis"] = re.findall(r"native-code: '([^']*)'", txt)
    out["abis"] = out["abis"][0].split("' '") if out["abis"] else []
    out["splits"] = re.findall(r"split='([^']+)'", txt)
    out["is_split"] = bool(out["splits"])
    m = re.search(r"launchable-activity: name='([^']+)'", txt)
    out["launcher"] = m.group(1) if m else None
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    if not args:
        print(__doc__)
        return 2
    res = [probe(a) for a in args]
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res:
            print(f"{r.get('package')} v{r.get('version')} (code {r.get('version_code')}) "
                  f"minSdk={r.get('min_sdk')} target={r.get('target_sdk')} "
                  f"abi={','.join(r.get('abis') or [])} split={r.get('is_split')} "
                  f"{r.get('error') or ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
