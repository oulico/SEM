# RESEARCH — 구기기 이북 앱 호환성 조사 노트

## 1. 대상 기기

| 기기 | OS | API | 비고 |
|---|---|---|---|
| Onyx Boox Nova 2 (사용자 메인) | Android 9 | 28 | 확인 필요: ABI(arm64?), RAM 2GB, E-ink 7.8" |
| Galaxy S8 (SM-G950N, adb 연결됨) | Android 9 | 28 | 테스트 기기로 동일 API — 1차 검증에 사용 |

기기 스펙 실측 명령:
```bash
adb shell 'getprop ro.product.model; getprop ro.build.version.sdk; getprop ro.product.cpu.abilist; getprop ro.build.version.security_patch'
```

## 2. 벤더별 "Android 9에서 쓸 수 있는 마지막 버전" (2026-11 기준)

리디 공식 고객센터([OS/기기별 최소 지원 환경 안내](https://ridihelp.ridibooks.com)) 기준:

| Android | 지원 리디 앱 버전 |
|---|---|
| 10.0 이상 | 26.3.1 ~ 최신(26.11.4) |
| **9.0 (API 28)** | **25.8.1 ~ 26.3** |
| 8.0 (API 26) | 24.10.6 ~ 25.8 |

→ Nova 2에서 "최신 리디"를 그냥 설치하면 실패/차단되는 것이 정상. **정답은 26.3 계열**이다.
이 한 가지 사실이 프로젝트의 핵심 가치제안: "최신"이 아니라 **"내 기기에서 작동하는 최신"**.

SEM 2023 카탈로그의 리디는 24.1.2(2024-01-24) — 이미 2단계 뒤처짐.

## 3. 미확인 항목 (TODO)

- [ ] 각 벤더(교보/예스24/알라딘/북큐브/밀리/네이버시리즈/카카오페이지)의 API별 최소 지원 표 — 고객센터 또는 APK minSdk 실측으로 대체
- [ ] 각 앱의 최신 배포 형태: 단일 APK vs AAB 스플릿 여부
- [ ] 구기기 실행 실패 원인 분류(서버측 버전 차단 / WebView / Play Services / DRM)
- [ ] 공식 직링크가 실제로 열려 있는지(`Content-Type: application/vnd.android.package-archive`)

## 4. 벤더 공식 배포 경로 (자동 갱신 파이프라인의 1순위 소스)

**리디 — 공식 APK CDN (확인됨 2026-11-29)**
- 포인터 페이지: `https://getapp.ridibooks.com/apk` → 302 → `https://ridi.github.io/RIDI-Android-APK/`
- 그 페이지의 `js/index.js`에 `var current = '26.11.4';` — **버전을 기계적으로 읽을 수 있음**
- CDN 패턴: `https://viewer-ota.ridicdn.net/android/RIDI-<ver>-PlayStore.apk`
  변형: `-PlayStore-ARMv7aOnly.apk`, `-PlayStore-WithAIVoice.apk`, `-OneStore*.apk`
- 실측: 26.11.4 = HTTP 200, 300,945,427 bytes. **CDN에는 현재 버전만 존재** (26.3 / 25.8.1 → 404)
  → Android 9용 구버전은 미러(Uptodown/APKMirror 등) 아카이브가 필요하다.

## 5. 참고 링크

- 리디 지원 환경: https://ridihelp.ridibooks.com/support/solutions/articles/154000207409
- 리디 다운로드: https://ridibooks.com/support/app/download
- SEM 원본: https://github.com/nerious2/SEM
