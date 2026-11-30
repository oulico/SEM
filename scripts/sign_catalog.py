#!/usr/bin/env python3
"""[sem-next] 카탈로그 Ed25519 서명 생성.

개인키: ~/Work/SEM/keys/catalog-signing.pem (오프라인 보관, 저장소에 커밋 금지)
공개키: 앱에 내장(src/CatalogSigning.js 의 PUBLIC_KEY_B64)

사용:
  python3 scripts/sign_catalog.py                       # catalog/update.json → .sig
  python3 scripts/sign_catalog.py --file catalog/apps.json --out catalog/apps.json.sig
"""
import argparse, base64, pathlib, subprocess, sys

DEFAULT_KEY = pathlib.Path.home() / "Work/SEM/keys/catalog-signing.pem"


def raw_public_key_b64(key_path):
    """openssl DER(SubjectPublicKeyInfo)에서 마지막 32바이트 = raw Ed25519 공개키."""
    der = subprocess.run(["openssl", "pkey", "-in", str(key_path), "-pubout", "-outform", "DER"],
                         capture_output=True, check=True).stdout
    return base64.b64encode(der[-32:]).decode()


def sign(key_path, data: bytes) -> str:
    """openssl pkeyutl -rawin 으로 서명 → base64. (rawin 은 파일 입력을 요구하므로 임시파일 사용)"""
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(data)
        tmp = tf.name
    try:
        p = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", str(key_path), "-rawin",
                            "-in", tmp], capture_output=True)
    finally:
        pathlib.Path(tmp).unlink(missing_ok=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode()[:400])
    sig = p.stdout
    if len(sig) != 64:
        raise RuntimeError(f"예상치 못한 서명 길이: {len(sig)}")
    return base64.b64encode(sig).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="catalog/update.json")
    ap.add_argument("--out", default=None)
    ap.add_argument("--key", default=str(DEFAULT_KEY))
    ap.add_argument("--print-pubkey", action="store_true")
    args = ap.parse_args()

    key = pathlib.Path(args.key)
    if not key.exists():
        print(f"❌ 개인키 없음: {key}\n   openssl genpkey -algorithm ED25519 -out {key} 로 생성하세요.")
        return 2

    if args.print_pubkey:
        print(raw_public_key_b64(key))
        return 0

    data = pathlib.Path(args.file).read_bytes()
    sig_b64 = sign(key, data)
    out = pathlib.Path(args.out or (str(args.file) + ".sig"))
    out.write_text(sig_b64 + "\n")
    print(f"✔ {args.file} → {out}  ({len(sig_b64)} bytes b64, pubkey {raw_public_key_b64(key)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
