#!/usr/bin/env python3
"""[sem-next] 카탈로그 + APK/XAPK → 로컬 미러 트리 생성 (+sha256 계산).

목적: 외부 호스팅(repo.senia.kr)이 죽어도 프로젝트가 살아남도록, 배포물을 우리 손에 두고
Cloudflare R2 로 밀어넣기 위한 스테이징 단계. rclone 업로드는 scripts/r2_publish.sh.

사용:
  python3 scripts/mirror_stage.py --catalog catalog/apps.json --files data/kyobo.xapk:com.kyobo.ebook.common.b2c:3.9.14 --out mirror/

동작:
  mirror/<package>/<version>/<파일명> 로 복사하고, 카탈로그의 해당 variant 에
  url / size / sha256 / status=mirrored 를 채운 새 카탈로그(catalog/apps.mirrored.json)를 쓴다.
"""
import argparse, hashlib, json, os, pathlib, shutil, datetime, sys, zipfile


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="catalog/apps.json")
    ap.add_argument("--files", nargs="+", required=True, help="path:package:version")
    ap.add_argument("--out", default="mirror/")
    ap.add_argument("--public-base", default="", help="예: https://pub-xxxx.r2.dev")
    ap.add_argument("--flat", action="store_true",
                    help="공개 URL에 하위경로 없이 파일명만 사용(GitHub Releases 자산용)")
    args = ap.parse_args()

    cat = json.load(open(args.catalog))
    out_root = pathlib.Path(args.out)
    today = datetime.date.today().isoformat()

    for spec in args.files:
        src, pkg, ver = spec.split(":")
        src_p = pathlib.Path(src)
        if not src_p.exists():
            print(f"! 없음: {src}")
            continue
        dst_dir = out_root / pkg / ver
        dst_dir.mkdir(parents=True, exist_ok=True)
        dst = dst_dir / src_p.name
        if not dst.exists() or dst.stat().st_size != src_p.stat().st_size:
            shutil.copy2(src_p, dst)
        digest = sha256(dst)

        # XAPK(zip) 이면 manifest.json 에서 min_sdk / version_code / splits 를 그대로 가져온다.
        meta_extra = {}
        try:
            with zipfile.ZipFile(dst) as zf:
                if "manifest.json" in zf.namelist():
                    m = json.loads(zf.read("manifest.json").decode("utf-8-sig"))
                    meta_extra = {
                        "min_sdk": int(m["min_sdk_version"]) if m.get("min_sdk_version") else None,
                        "target_sdk": int(m["target_sdk_version"]) if m.get("target_sdk_version") else None,
                        "version_code": m.get("version_code"),
                        "splits": m.get("split_configs") or [],
                        "format": "xapk",
                    }
        except Exception:
            meta_extra = {"format": "apk"}

        # 단일 APK 는 aapt2 로 minSdk/versionCode 를 실측한다(없으면 앱이 호환성 판정을 못 한다).
        if not meta_extra.get("min_sdk"):
            try:
                sys.path.insert(0, str(pathlib.Path(__file__).parent))
                from apk_probe import probe
                info = probe(str(dst))
                meta_extra.update({
                    "min_sdk": int(info["min_sdk"]) if info.get("min_sdk") else None,
                    "target_sdk": int(info["target_sdk"]) if info.get("target_sdk") else None,
                    "version_code": info.get("version_code") or meta_extra.get("version_code"),
                    "abis": info.get("abis") or [],
                })
            except Exception as e:
                print(f"   (aapt2 프로브 실패: {e})")
        size = dst.stat().st_size
        key = dst.name if args.flat else f"{pkg}/{ver}/{dst.name}"
        url = (args.public_base.rstrip("/") + "/" + key) if args.public_base else key

        target = next((a for a in cat["apps"] if a["package"] == pkg), None)
        if target is None:
            target = {"package": pkg, "label": pkg, "icon_url": None, "variants": [], "patches": []}
            cat["apps"].append(target)
        v = next((x for x in target["variants"] if str(x.get("version")) == ver), None)
        if v is None:
            v = {"version": ver, "min_sdk": None, "abis": [], "patches": []}
            target["variants"].append(v)
        v.update(meta_extra)
        v.update({"url": url, "size": size, "sha256": digest, "status": "mirrored",
                  "last_check": today, "source": {"type": "mirror", "name": "cloudflare-r2"}})
        print(f"✔ {pkg} {ver}: {size/1e6:.1f}MB sha256={digest[:16]}… → {dst}")

    cat["generated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    out_json = "catalog/apps.mirrored.json"
    json.dump(cat, open(out_json, "w"), ensure_ascii=False, indent=1)
    print("wrote", out_json)


if __name__ == "__main__":
    main()
