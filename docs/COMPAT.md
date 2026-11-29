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

## Nova 2 실물 검증 (2026-11-29, serial cbcf9ba5)

기기: `Nova2 / Onyx / Android 9 / API 28 / arm64-v8a,armeabi-v7a / 1404×1872 @300dpi`
WebView **138.0.7204.179** (Play 스토어로 업데이트됨), GMS·Play 스토어 설치됨 → "구버전 WebView 흰화면" 리스크는 없음.

| 시험 | 결과 |
|---|---|
| SEM 1.0.06 (우리 빌드) 설치·실행 | ✅ 카탈로그 32개 로드, 설치된 앱 감지(Kindle/교보eInk/밀리eInk 버전 표시) |
| 기존 SEM 위에 덮어쓰기 | ❌ `INSTALL_FAILED_UPDATE_INCOMPATIBLE` (서명 불일치) → **재서명 시 사용자는 삭제 후 설치 필요** |
| 교보eBook 3.9.14 (최신, minSdk 24) | ✅ `install-multiple` 설치 → 실행 → 온보딩 렌더 (E-ink 가독 OK) |
| 리디 26.11.4 (minSdk 32) | ❌ `INSTALL_FAILED_OLDER_SDK` |
| **리디 26.2.1 (minSdk 28)** | ✅ **설치·실행 성공** — 홈 화면 실제 콘텐츠 렌더, 업데이트 안내 팝업은 뒤로가기로 닫힘 |
| 예스24 eBook 3.4.47 (최신, minSdk 26) | ✅ `install-multiple`(base+arm64+ko+xxhdpi) 설치 → 실행 → 권한안내·온보딩 렌더 |
| SEM 다운로드 버튼 | ⚠️ "진행 중" 표시 후 40초 뒤 조용히 원상복귀 (서버 사망, 에러 메시지 없음) |

E-ink UI 관찰(개선 후보): 하단 플로팅 버튼(새로고침/좌우 화살표)이 목록 항목 아이콘과 겹침, 진행률 바 대비 낮음, 버전/용량 보조텍스트가 작음.

비고: 기기 Wi-Fi가 꺼진 상태였고, 켠 뒤에야 카탈로그가 로드됨(앱이 네트워크 없음 배너만 띄우고 재시도 없음).

## 리디 26.2.1 확보 (2026-11-29)

- 공식 CDN(`viewer-ota.ridicdn.net`)에는 **현재 버전만** 존재(구버전 404).
- APKPure 모바일 버전 페이지(`m.apkpure.com/.../com.initialcoms.ridi/download/<버전>`)에
  `data-version-code` 가 노출된다 → 26.2.1 = **2026001476**.
- 다운로드 URL 패턴: `https://d.apkpure.com/b/XAPK/com.initialcoms.ridi?versionCode=2026001476`
- 실측: minSdk 28 / target 35 / 스플릿 20개(armeabi_v7a + 로케일 + mdpi) → 노바2에 `install-multiple`로 설치·실행 확인.
- 미러 사본: `mirror/com.initialcoms.ridi/26.2.1/ridi-26.2.1.xapk` (sha256 `31295aa9…`, 127MB) — R2 업로드 대기.
