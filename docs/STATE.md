# STATE — 지금 어디까지 왔나

_최종 갱신: 2026-11-29_

## 한 줄 상태

포크·진단·계획 수립 완료. **P0(빌드 재현) 진행 중** — 툴체인 설치중, 아직 APK 미생성.

## 완료

- [x] 포크 생성: `oulico/SEM` (origin), upstream=`nerious2/SEM`, 클론 `~/Work/SEM/repo`
- [x] 코드 구조 분석 → `docs/PLAN.md` §3
- [x] 카탈로그 스냅샷 확보 `data/catalog_update_snapshot_2602.json`, 표로 정리 `data/catalog_2023.csv` (32개 앱, 최신 2024-01-30)
- [x] **전수 URL 헬스체크: 32/32 사망(Cloudflare 522)** → `data/url_health.json`
- [x] 리디 공식 OS 지원표 확인 → Android 9 = v25.8.1~26.3 (`docs/RESEARCH.md`)
- [x] 툴체인 로컬 설치: Temurin JDK 11·17 (`toolchain/`), cmdline-tools (`~/Android/Sdk`)
- [x] 헬스체크 스크립트 `scripts/catalog_audit.py`, 환경 `scripts/env.sh`

## 진행 중

- [x] Android SDK 패키지 설치: platform-tools, platforms 29·34, build-tools 29.0.2·30.0.2·34.0.0
- [x] `npm install` (RN 0.63.4 의존성, postinstall=jetifier+patch-package)
- [ ] `./gradlew assembleRelease` 로 1.0.06 베이스라인 APK 생성
- [ ] Galaxy S8(API 28) 설치·실행 검증 → Nova 2 검증

## 빌드 함정 기록 (재현용)

1. **jcenter 사망** → `react-native-fast-image`(AGP 2.3.3), `react-native-exit-app`(3.1.4), `rn-fetch-blob`, `react-native-apk-installer-n`이 buildscript에서 jcenter+구 AGP를 참조 → 해석 실패.
   해결: `scripts/postinstall_fix.js`(postinstall에 연결)가 해당 buildscript 블록 제거 + jcenter→mavenCentral. 루트 AGP 4.2.2 상속.
   ※ patch-package로는 불가(레지스트리에서 원본 태그를 못 받아옴) → 스크립트 방식 채택.
2. **metro md4 + OpenSSL 3** → `ERR_OSSL_EVP_UNSUPPORTED` (node 17+). 해결: `NODE_OPTIONS=--openssl-legacy-provider` (`scripts/env.sh`).
3. **JDK**: sdkmanager 최신판은 JDK17 필요, AGP 4.2.2/Gradle 6.9 빌드는 JDK11 필요 → 둘 다 로컬 보관(`toolchain/jdk11`, `toolchain/jdk17`).


## Nova 2 설치 검증 완료 목록
- 교보eBook 3.9.14 (2026 최신, minSdk 24) — 실행 확인
- 예스24 eBook 3.4.47 (2026 최신, minSdk 26) — 실행 확인
- 두 앱 모두 XAPK(스플릿) 배포 → **앱 내 설치를 위해 스플릿 설치 지원 필수**

## 다음 (P1)

- [ ] `catalog/apps.json` 스키마 v2 정의 + 구 포맷 변환기
- [ ] 앱 내 하드코딩 URL(`git.senia.kr/update.json`) 제거 → 설정/캐시/서명 검증
- [ ] 릴리스 자산 호스팅(GitHub Releases) 결정 및 업로드 자동화

## 열린 결정

- 릴리스 서명 키: 기존 `keystore.properties` 없음 → 신규 keystore 생성 필요(업데이트 경로 상속 포기 = 사용자는 재설치)
- 배포 채널: GitHub Releases 만? F-Droid 등재 여부
- 패치 기능(케이스 B) 유지 여부 — 기본 D3에 따라 후순위

## 실행 방법 (치트시트)

```bash
source ~/Work/SEM/repo/scripts/env.sh          # JDK11 + SDK
cd ~/Work/SEM/repo && npx react-native --version
cd android && ./gradlew assembleRelease        # → app/build/outputs/apk/release/

python3 ~/Work/SEM/repo/scripts/catalog_audit.py ~/Work/SEM/data/catalog_update_snapshot_2602.json
adb -s ce031713a39650d10c install -r app-arm64-v8a-release.apk
```

## 2026-11-29 세션 2 — 호환성 실측 + 코드리뷰

- [x] `scripts/xapk_meta.py`: 원격 XAPK의 manifest.json만 Range로 읽어 minSdk/versionCode/splits 확인 (전체 다운로드 불필요)
- [x] 최신판 minSdk 실측: 리디 32 / 밀리 29 / 교보 24 / 예스24 26 / 알라딘 26 → `docs/COMPAT.md`
- [x] API 28 실기기(S8) 검증: 교보eBook 3.9.14 설치·실행 성공 / 리디 26.11.4는 INSTALL_FAILED_OLDER_SDK
- [x] 코드리뷰 `docs/REVIEW.md` — 블로커 3건(스플릿 설치 불가·카탈로그 무서명·TLS 검증 우회)
- [x] **Nova 2 실물 검증 완료** (SEM 실행·카탈로그 로드·최신 교보eBook 설치/실행 성공, 리디 최신은 불가 확인) (adb 연결된 기기는 Galaxy S8뿐). 연결되면: 설치→목록 렌더→앱 설치 플로우→E-ink 잔상 확인
