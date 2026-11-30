# 모두의 이북 Next (SEM Next)

<img src="https://img.shields.io/badge/Onyx%20Boox%20Nova%202-Android%209%20(API%2028)-3DDB85?style=flat&logo=Android&logoColor=white">
<img src="https://img.shields.io/badge/React%20Native-0.63.4-61DAFB?style=flat&logo=react">
<img src="https://img.shields.io/badge/license-MIT-blue">

**오닉스 북스 노바 2(Onyx Boox Nova 2, Android 9 / API 28)를 기준으로 만들어진 이북 앱 통합 설치기입니다.**

<img width="90" src="https://github.com/nerious2/SEM/assets/19905566/083744c8-8cab-4cd2-8f89-8f65584d043c">

원본 [nerious2/SEM](https://github.com/nerious2/SEM)(2023-07-11, v1.0.06)은 서버가 내려가고 카탈로그가 2024년 1월에 멈춘 상태였습니다.
이 포크는 **"최신 앱"이 아니라 "내 기기에서 실제로 작동하는 최신 앱"** 을 설치하는 것을 목표로 다시 만들었습니다.

## 노바 2에서 검증된 결과

2026-11-29, 실제 노바 2(Android 9 / API 28, WebView 138, Play 스토어 있음)에서 확인:

| 앱 | 설치된 버전 | minSdk | 결과 |
|---|---|---|---|
| 리디 | **26.2.1** | 28 | ✅ 설치·실행 (홈 화면 정상, 업데이트 팝업은 뒤로가기로 닫힘) |
| 교보eBook | 3.9.14 | 24 | ✅ 설치·실행 |
| 예스24 eBook | 3.4.47 | 26 | ✅ 설치·실행 |
| 알라딘 eBook | 2026.6.11 | 26 | ✅ 앱 내 다운로드 → 설치까지 완료 |
| 교보eBook EInk | 1.1.2 | 21 | ✅ (기기에서 추출해 미러링) |
| 밀리의서재 E ink | 2.1.0.0 | 19 | ✅ (기기에서 추출해 미러링) |

**리디 최신판(26.11.4)은 minSdk 32(Android 12L)** 라 노바 2에 설치되지 않습니다.
리디가 공식적으로 밝힌 Android 9 지원 마지막 계열이 26.2.x 이고, 이 앱은 그 버전을 자동으로 골라 줍니다.

<p>
  <img width="280" src="docs/images/catalog-nova2.png">
  <img width="280" src="docs/images/ridi-26.2.1-nova2.png">
  <img width="280" src="docs/images/kyobo-3.9.14-nova2.png">
</p>

## 원본과 달라진 점

| 항목 | 원본(1.0.06) | 이 포크 |
|---|---|---|
| 카탈로그 | 외부 서버 1곳(현재 사망) | **저장소 내 JSON** + GitHub/CDN, 자동 갱신 파이프라인 |
| APK 호스팅 | 자체 서버(사망, 링크 32/32 404) | **Cloudflare R2 미러**(자체 운영, sha256 기록 · GitHub Releases 백업) |
| 설치 방식 | 단일 APK만 | **XAPK(AAB 스플릿) 지원** — `PackageInstaller` 세션으로 base+splits 설치 |
| 버전 선택 | 수기로 적은 단일 버전 | **기기 API별 호환 최고 버전 자동 선택**(minSdk 실측) |
| 카탈로그 URL | 코드에 하드코딩 | `src/Config.js` 한 곳 + 캐시버스터 |
| 카탈로그 위변조 | 방어 없음 | **Ed25519 서명 검증** — 서명이 맞지 않으면 카탈로그를 쓰지 않음 |

## 다운로드 & 설치

1. [Releases](../../releases)에서 기기 ABI에 맞는 APK를 받습니다. (노바 2는 `arm64-v8a`)
2. 기기에 넣고 설치합니다. 기존 원본 모두의이북이 설치돼 있다면 **서명이 달라 삭제 후 설치**해야 합니다.
3. 설정 → 앱 → 모두의 이북 → **"알 수 없는 앱 설치" 허용**을 켭니다. (Android 8+ 에서 필요)
4. Play 프로텍트가 "검사를 위해 앱을 전송할까요?"라고 물으면 **무시하고 설치**를 누릅니다.

> 앱 자체는 안드로이드 4.1(API 16)부터 빌드되지만, **실사용 기준 검증 대상은 노바 2(API 28)** 입니다.
> 다른 안드로이드 이북 리더기(크레마 등)에서도 동작할 수 있으나 보증하지 않습니다.

## 지원 앱

카탈로그(`catalog/update.json`)에 등록된 앱입니다. 기기 API에서 설치 불가능한 버전은 자동으로 제외/하위 정렬됩니다.

리디 · 밀리의서재(일반/E ink) · 교보eBook(일반/EInk) · 교보도서관 · 예스24 eBook · MY YES · 예스24 전자도서관 ·
알라딘 eBook · 알라딘 전자도서관 · 북큐브 · 네이버 시리즈 · 카카오페이지 · 노벨피아 · 문피아 · 조아라 · Amazon Kindle · Libby

## 동작 방식

```
catalog/update.json   ← 저장소가 단일 진실 소스(앱이 GitHub raw에서 로드, ?v= 캐시버스터)
   ▲ 생성
scripts/build_catalog.py    패키지별 최신판의 minSdk·splits·versionCode 실측
scripts/mirror_stage.py     받아둔 APK/XAPK → sha256 계산 + 미러 트리 + 카탈로그 URL 반영
scripts/export_legacy.py    앱이 읽는 레거시 포맷(update.json)으로 내보내기
   ▼ 배포
GitHub Releases (mirror-2026-11)  또는  Cloudflare R2 (scripts/r2_publish.sh)
```

설치 흐름: 다운로드 → zip 해제 → `*.apk`가 여러 개면 **스플릿 설치**(base + config.\*), 하나면 일반 설치.
자세한 설계·실측 기록은 [`docs/PLAN.md`](docs/PLAN.md) · [`docs/COMPAT.md`](docs/COMPAT.md) · [`docs/REVIEW.md`](docs/REVIEW.md) · [`docs/MIRROR.md`](docs/MIRROR.md).

## 빌드

```bash
# 툴체인: JDK 11 + Android SDK(compileSdk 29) + Node 18
source scripts/env.sh          # JAVA_HOME/ANDROID_HOME/NODE_OPTIONS 설정
npm install --legacy-peer-deps
cd android && ./gradlew assembleRelease
# → android/app/build/outputs/apk/release/app-<abi>-release.apk
```

빌드 함정(이미 스크립트로 처리됨):
- `jcenter` 폐쇄로 4개 라이브러리의 `buildscript`가 깨짐 → `scripts/postinstall_fix.js`가 정리(postinstall에 연결)
- metro의 md4 해시 + OpenSSL 3 → `NODE_OPTIONS=--openssl-legacy-provider`
- `sdkmanager`는 JDK 17, Gradle 빌드는 JDK 11 필요

## 라이선스 · 고지

- 코드: **MIT** (원본 [nerious2/SEM](https://github.com/nerious2/SEM) © nerious2, 포크 수정 © [oulico](https://github.com/oulico))
- 각 이북 앱 APK의 저작권은 **각 벤더**에 있습니다. 이 저장소의 미러는 사용자가 자신의 기기에서 쓰기 위한 보관본이며,
  배포 권리는 원 권리자에게 있습니다. 문제가 있으면 이슈로 알려주시면 즉시 내리겠습니다.
- 원본 프로젝트의 후원/문의 링크는 [원본 저장소](https://github.com/nerious2/SEM)를 참고하세요.
