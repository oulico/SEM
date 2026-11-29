# COMPAT — 기기 API별 설치 가능 여부 실측 (2026-11-29, Android 9 / API 28 실기기)

측정 방법: `scripts/xapk_meta.py <apkpure-url>` (zip 중앙디렉터리만 Range로 읽어 manifest.json 확인 — 전체 다운로드 불필요)
검증 기기: Galaxy S8 (SM-G950N, Android 9, API 28) — Nova 2와 동일 API 레벨

## 최신 버전 minSdk 실측표

| 앱 | 패키지 | 최신 버전 | minSdk | API 28 설치 | 배포 형태 |
|---|---|---|---|---|---|
| 리디 | com.initialcoms.ridi | 26.11.4 | **32** (Android 12L) | ❌ `INSTALL_FAILED_OLDER_SDK` | XAPK(스플릿) |
| 밀리의서재 | kr.co.millie.millieshelf | 5.47.3.0 | **29** (Android 10) | ❌ | XAPK |
| 교보eBook | com.kyobo.ebook.common.b2c | 3.9.14 | 24 | ✅ **설치·실행 확인** | XAPK |
| 예스24 eBook | com.yes24.ebook.fourth | 3.4.47 | 26 | ✅ (예상) | XAPK (18 splits) |
| 알라딘 eBook | kr.co.aladin.ebook | 2026.6.11 | 26 | ✅ (예상) | XAPK (armeabi-v7a만!) |
| 알라딘 전자도서관 | kr.co.aladin.elibrary | 2026.3.2 | 26 | ✅ (예상) | XAPK |
| 카카오페이지 | com.kakao.page | (단일 APK) | 확인 필요 | – | 단일 APK |
| 북큐브 | com.bookcube.bookplayer | (단일 APK) | 확인 필요 | – | 단일 APK |

결론:
- 리디/밀리는 **최신판이 API 28을 지원하지 않는다** → "기기 최적 버전 선택"이 유일한 정공법. 리디는 26.2.1(Uptodown 표기 Android+9)이 마지막 호환, 공식 CDN에는 없음(현재 버전만 호스팅).
- 교보/예스24/알라딘은 최신판이 API 28을 지원한다 → 즉 **최신 이북 앱을 구기기에서 쓰는 목표 자체는 달성 가능**하고, 병목은 앱 호환성이 아니라 SEM의 배포/설치 계층이다.

## 설치 실패 로그(리디 26.11.4, API 28)
```
INSTALL_FAILED_OLDER_SDK: ... Requires newer sdk version #32 (current version is #28)
```

## 결정적 제약: 스플릿(XAPK/AAB) 설치
- 2026년 기준 주요 이북 앱은 **XAPK(=AAB 스플릿) 배포**가 기본.
- SEM의 설치 모듈 `react-native-apk-installer-n`은 `Intent.ACTION_VIEW`로 **단일 파일만** 설치한다 (`RNApkInstallerNModule.java:31-46`).
- 따라서 카탈로그를 아무리 최신으로 채워도 **스플릿 앱은 설치 불가**. `PackageInstaller` 세션 + `install-multiple`(base + config.*) 구현이 P1 필수 항목.
