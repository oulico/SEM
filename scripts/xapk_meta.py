#!/usr/bin/env python3
"""원격 XAPK/APK 메타데이터만 읽기 (전체 다운로드 없이 Range 요청).

APKPure/미러가 돌려주는 XAPK(zip)에는 `manifest.json`(min_sdk_version, version_code, splits)이 들어있다.
zip의 중앙 디렉터리는 파일 끝에 있으므로, 끝부분만 받아 항목을 찾고 필요한 항목만 Range로 읽는다.

사용:
  python3 scripts/xapk_meta.py <url|path> [<url|path> ...]

출력(JSON): package, version_name, version_code, min_sdk, target_sdk, splits, base_apk, url
"""
import io, json, pathlib, sys, urllib.request, zipfile

UA = "Mozilla/5.0 (Linux; Android 9) SEM-Meta/0.1"


class HTTPRangeFile(io.RawIOBase):
    """zipfile 이 seek/read 할 수 있는 최소 HTTP Range 파일 객체."""

    def __init__(self, url):
        self.url = url
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            self.size = int(r.headers.get("Content-Length") or 0)
            self.final_url = r.geturl()
        self.pos = 0

    def readable(self):
        return True

    def readinto(self, b):
        data = self.read(len(b))
        n = len(data)
        b[:n] = data
        return n

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        if whence == 0:
            self.pos = offset
        elif whence == 1:
            self.pos += offset
        else:
            self.pos = self.size + offset
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.pos + n, self.size) - 1
        req = urllib.request.Request(self.final_url, headers={
            "User-Agent": UA, "Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        self.pos += len(data)
        return data


def meta(src):
    out = {"src": src}
    try:
        if src.startswith("http"):
            f = HTTPRangeFile(src)
            if not f.size:
                return dict(out, error="Content-Length 없음")
            out["size"] = f.size
            zf = zipfile.ZipFile(io.BufferedReader(f, buffer_size=1 << 16))
        else:
            zf = zipfile.ZipFile(src)
            out["size"] = pathlib.Path(src).stat().st_size
        names = zf.namelist()
        out["entries"] = len(names)
        if "manifest.json" in names:  # XAPK
            m = json.loads(zf.read("manifest.json").decode("utf-8-sig"))
            out.update(kind="xapk", package=m.get("package_name"), version=m.get("version_name"),
                       version_code=m.get("version_code"), min_sdk=m.get("min_sdk_version"),
                       target_sdk=m.get("target_sdk_version"), splits=m.get("split_configs"))
        else:  # 단일 APK(zip이지만 manifest 없음) — aapt2 프로브 필요
            out.update(kind="apk-or-unknown", hint="scripts/apk_probe.py 로 확인")
    except Exception as e:
        out["error"] = f"{type(e).__name__}: {str(e)[:160]}"
    return out


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    res = [meta(a) for a in args]
    for r in res:
        print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
