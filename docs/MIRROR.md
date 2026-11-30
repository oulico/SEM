# 배포/미러 구조 (Cloudflare R2)

## 왜 직접 미러인가

기존 SEM은 벤더 APK를 `repo.senia.kr` 한 곳에 모아 두고 배포했다. 그 서버가 죽자(2026-11 기준 32/32 전부 522)
앱 가치는 0이 됐다. 벤더 공식 URL만 쓰는 방식도 한계가 있다:

| 방식 | 문제 |
|---|---|
| 벤더 공식 CDN 직결 | 리디처럼 **현재 버전만 호스팅**하는 곳은 구기기용 구버전을 못 준다. URL 스키마도 벤더마다 제각각이고 예고 없이 바뀐다 |
| 벤더 스토어 딥링크 | 구기기에는 "호환되지 않음"으로 아예 안 보인다 |
| 무료 미러(apkpure 등) | 우리 통제 밖. 속도/가용성/약관/악성코드 위험 |

→ **우리가 직접 미러를 운영**하는 것이 가장 믿음직하다. 원본(벤더 공식)에서 받아 해시를 검증하고, 우리가 호스팅한다.

## 구조

```
[수집]  scripts/build_catalog.py   벤더 공식 / 미러에서 최신판 메타데이터(minSdk·splits·versionCode) 실측
   │
[검증]  scripts/xapk_meta.py       전체 다운로드 없이 zip 중앙디렉터리만 읽어 호환성 확인
   │
[스테이징] scripts/mirror_stage.py  mirror/<package>/<version>/<file> 로 정리 + sha256 계산
   │                              → catalog/apps.mirrored.json (url/sha256/size 기록)
[배포]  scripts/r2_publish.sh      rclone(S3 호환)로 R2 버킷에 증분 동기화
   │
[소비]  앱: 카탈로그 JSON + APK/XAPK 다운로드 (R2 공개 도메인 또는 커스텀 도메인)
```

R2를 쓰는 이유: 오리진 이그레스 무료, S3 호환(rclone/aws-cli 그대로 사용), 커스텀 도메인 + CDN 연결 가능,
GitHub Releases(파일 2GB 제한, 릴리스 단위 관리)보다 대량 파일 갱신에 적합.

## 준비물 (1회)

1. Cloudflare 계정 → R2 활성화 → 버킷 생성: `sem-mirror`
2. R2 → Manage R2 API Tokens → **Object Read & Write** 토큰 생성
   - Access Key ID / Secret Access Key / Account ID 확보
3. 버킷 → Settings → Public access
   - 간단: **R2.dev 공개 URL** 활성화 → `https://pub-xxxxxxxx.r2.dev`
   - 권장: 커스텀 도메인(예: `mirror.example.com`) 연결 — 캐시·속도·브랜딩
4. `~/Work/SEM/keys/cloudflare.env` (chmod 600) 에 값 입력:
   ```
   CF_ACCOUNT_ID=...
   R2_ACCESS_KEY_ID=...
   R2_SECRET_ACCESS_KEY=...
   R2_BUCKET=sem-mirror
   R2_PUBLIC_BASE=https://pub-xxxxxxxx.r2.dev
   ```

## 발행

```bash
source ~/Work/SEM/repo/scripts/env.sh
cd ~/Work/SEM/repo

# 1) 카탈로그 갱신(최신 버전·minSdk 실측)
python3 scripts/build_catalog.py

# 2) 받아둔 APK/XAPK 를 미러 트리로 스테이징 (해시 계산 + 카탈로그에 반영)
python3 scripts/mirror_stage.py --catalog catalog/apps.json \
    --files ~/Work/SEM/data/kyobo.xapk:com.kyobo.ebook.common.b2c:3.9.14 \
    --out mirror/ --public-base "$R2_PUBLIC_BASE"

# 3) R2 업로드 (증분, 체크섬 비교)
scripts/r2_publish.sh mirror/
```

## 앱 쪽 연결

`src/Config.js` 한 곳에서 관리한다.

```js
export const CATALOG_URL = 'https://<R2_PUBLIC_BASE>/catalog/update.json';
```

카탈로그도 R2에 올리면 서버·CDN·파일이 한 곳으로 통일된다(GitHub raw 폴백 유지).

## 다음 단계 (아직 안 된 것)

- [ ] 카탈로그 JSON **Ed25519 서명** + 앱에서 검증 (현재는 무서명 = 공급망 리스크)
- [ ] 다운로드 직후 `sha256` 검증 후 설치 (현재 미구현)
- [ ] R2 앞단 캐시 규칙(ETag/Immutable) — 객체 키가 `<pkg>/<version>/<file>` 라 immutable 지정 가능
- [ ] 오래된 버전 자동 정리(수명 주기 규칙)

## 함정 (실기기에서 발견, 2026-11-29)

1. **카탈로그 각 앱의 `update_history` 가 비었거나 상대경로면 새로고침 전체가 무음 실패**한다.
   `RNFS.downloadFile` 이 `MalformedURLException: no protocol` 을 내고, Promise.all 이 reject 되어 목록이 갱신되지 않는다.
   → `scripts/export_legacy.py` 가 항상 절대 URL(`<public-base>/app/<pkg>/update_history.json`)을 쓰고 해당 파일도 생성한다.
2. **`icon_url` 이 null 이면** 아이콘 다운로드 단계에서 같은 방식으로 죽는다 → placeholder 아이콘을 넣는다.
3. **GitHub raw 는 `Cache-Control: max-age=300`** 이라 갱신이 최대 5분 늦게 보인다 → 앱이 카탈로그를 요청할 때
   `?v=<timestamp>` 캐시버스터를 붙인다(`src/MainScreen.js`). R2 커스텀 도메인은 캐시 규칙을 직접 제어할 수 있어 더 안전.

## 현재 운영 상태 (2026-11-30)

- **미러 호스팅: Cloudflare R2 (운영 중)** — 버킷 `sem-mirror`, 공개 도메인 `https://pub-4e222128379e4d34bbb7d072d7235dd6.r2.dev`
  객체 키 규칙: `<package>/<version>/<파일명>` (불변 → 캐시에 유리)
  업로드: `scripts/r2_publish.sh mirror/` (rclone, S3 호환)
- GitHub Releases(`mirror-2026-11`)는 **백업/대체 경로**로 유지.

### 이전 상태 (2026-11-29)

- **미러 호스팅: GitHub Releases** (`mirror-2026-11`) — 자산 4개, 전부 HTTP 200 확인.
  `https://github.com/<user>/SEM/releases/download/mirror-2026-11/<파일명>`
- 카탈로그: `catalog/update.json` (15개 앱) → 앱이 GitHub raw에서 로드, 캐시버스터 적용.
- R2는 **결제수단 등록이 필수**라 보류(무료 한도여도 카드 요구). 자격증명이 준비되면
  `scripts/r2_publish.sh mirror/` 후 `mirror_stage.py --public-base <R2 도메인>` 재실행만 하면 URL이 일괄 치환된다.
