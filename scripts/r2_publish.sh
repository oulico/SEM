#!/usr/bin/env bash
# [sem-next] Cloudflare R2 미러 발행 (rclone 경유, S3 호환 API)
#
# 준비:
#   1) ~/Work/SEM/keys/cloudflare.env 파일에 아래 값을 채운다 (chmod 600)
#        CF_ACCOUNT_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
#        R2_ACCESS_KEY_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
#        R2_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
#        R2_BUCKET=sem-mirror
#        R2_PUBLIC_BASE=https://pub-xxxxxxxx.r2.dev      # 또는 커스텀 도메인
#   2) Cloudflare 대시보드 → R2 → 버킷 → Settings → Public access 활성화(R2.dev) 또는 커스텀 도메인 연결
#
# 사용:
#   scripts/r2_publish.sh mirror/            # 로컬 mirror/ 를 버킷 루트로 업로드
#   scripts/r2_publish.sh mirror/ --dry-run
set -euo pipefail

SRC="${1:-mirror/}"
ENV_FILE="${SEM_CF_ENV:-$HOME/Work/SEM/keys/cloudflare.env}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "❌ 자격증명 파일이 없습니다: $ENV_FILE"
  echo "   위 주석의 5개 값을 채워주세요 (chmod 600)."
  exit 1
fi
# shellcheck disable=SC1090
set -a; source "$ENV_FILE"; set +a
: "${CF_ACCOUNT_ID:?CF_ACCOUNT_ID 필요}"
: "${R2_ACCESS_KEY_ID:?R2_ACCESS_KEY_ID 필요}"
: "${R2_SECRET_ACCESS_KEY:?R2_SECRET_ACCESS_KEY 필요}"
: "${R2_BUCKET:?R2_BUCKET 필요}"

TMP_CONF="$(mktemp)"
trap 'rm -f "$TMP_CONF"' EXIT
cat >"$TMP_CONF" <<EOF
[sem-r2]
type = s3
provider = Cloudflare
access_key_id = ${R2_ACCESS_KEY_ID}
secret_access_key = ${R2_SECRET_ACCESS_KEY}
endpoint = https://${CF_ACCOUNT_ID}.r2.cloudflarestorage.com
acl = private
no_check_bucket = true
EOF

echo "▶ rclone → s3://${R2_BUCKET}/ (from ${SRC})"
rclone --config "$TMP_CONF" sync "$SRC" "sem-r2:${R2_BUCKET}" \
  --s3-no-check-bucket --checksum --transfers 4 --stats-one-line --stats 10s \
  --exclude "*.tmp" "${@:2}"

if [[ -n "${R2_PUBLIC_BASE:-}" ]]; then
  echo "✅ 업로드 완료. 공개 URL 예시: ${R2_PUBLIC_BASE%/}/<object-key>"
fi
