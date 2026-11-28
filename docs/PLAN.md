# 모두의이북 Next — 프로젝트 계획 (v0.1)

포크 대상: `nerious2/SEM` (모두의 이북, MIT) — 마지막 릴리즈 **1.0.06 / 2023-07-11**
포크 위치: `oulico/SEM` (origin) / upstream = `nerious2/SEM`
작업 디렉터리: `~/Work/SEM` (`repo/` = 포크 클론, `data/` = 수집 데이터, `toolchain/` = 로컬 JDK, `build/` = 산출물)

## 1. 목표

Onyx Boox Nova 2(Android 9 / API 28) 같은 구형 안드로이드 이북 리더에서
**최신 이북 앱을 설치·실행할 수 있는 통합 설치 앱**을 유지보수 가능한 형태로 되살린다.

성공 판정(Phase 3 종료 시):
- Nova 2에서 리디(공식 지원 최대 26.3.x) 설치 → 로그인 → 도서 열람 성공
- 밀리의서재 / 교보eBook / 예스24 eBook 중 2개 이상 신규 버전 설치·실행 성공
- 카탈로그가 **사람 손 없이** 주기적으로 갱신됨(주 1회 크론), 깨진 링크 0건

## 2. 현재 상태 진단 (2026-11-29 실측)

| 항목 | 상태 |
|---|---|
| 앱 코드 | React Native 0.63.4 / AGP 4.2.2 / Gradle 6.9 / Hermes / minSdk 16, compile&target 29 |
| 마지막 커밋 | 2023-07-11 (`update 1.0.06`) |
| 카탈로그 소스 | **리포에 없음** — 앱이 `https://git.senia.kr/update.json`을 런타임에 받아옴 (`app` 키, 32개) |
| 카탈로그 최신 항목 | 2024-01-30 (카카오페이지 완전판) / 리디 24.1.2 (2024-01-24) |
| APK 호스팅 | `repo.senia.kr` — **32/32 전부 Cloudflare 522 (오리진 다운)** → 현재 아무 앱도 설치 불가 |
| 자체 업데이터 | `https://git.senia.kr/update.json` → `update_url: http://repo.senia.kr/sem/release/1.0.06.apk` (호스팅 사망) |
| 라이선스 | MIT (코드), 앱 APK는 각 벤더 저작권 |

즉 사용자가 겪은 "리디북스 설치해도 작동 안 함"의 1차 원인은 **배포 백엔드 사망**, 2차 원인은 **카탈로그 정지(2024-01)** 와 리디의 클라이언트 최소버전 강제 상향이다.

## 3. 아키텍처 (as-is → to-be)

**as-is (중앙 서버 의존)**
```
앱(하드코딩 URL) ─GET→ git.senia.kr/update.json ─> repo.senia.kr/app/<pkg>/files/<ver>.apk
                                                   git.senia.kr/app/<pkg>/{update_history,past_version_list}.json
```
서버 운영자 1인에게 모든 것이 묶여 있어 서버가 죽으면 앱 가치 = 0.

**to-be (리포 = 단일 진실 소스)**
```
apps.json (리포 내, 스키마 v2 + 서명)
   ▲ 생성: scripts/pipeline (주 1회 크론)
   │  ├ 소스 탐색: 공식 다운로드 페이지 → APKMirror/Uptodown/Aptoide/APKPure 폴백
   │  ├ APK 프로브: aapt2 badging → minSdk/targetSdk/ABI/splits/versionCode
   │  ├ 호환 필터: 기기 API별 "설치 가능한 최신 버전" 산출
   │  └ 무결성: sha256 + 릴리스 자산 업로드(GitHub Releases / R2)
   ▼
앱 ─GET→ https://raw.githubusercontent.com/<fork>/main/catalog/apps.json (CDN, 무료·내구성)
     └ 다운로드: GitHub Releases 자산 (또는 공식 벤더 URL 직결)
```

핵심 데이터 모델: 앱마다 `variants[]`(버전 × minSdk × ABI × 소스 URL × sha256 × 검증일)를 두고,
앱은 **기기 API/ABI를 보내 "내 기기에서 가장 높은 호환 버전"** 을 요청한다. (구 카탈로그의 단일 `version` 필드 폐기)

## 4. 단계 (Phase)

**P0 — 빌드 재현 (0.5주)** ✅ 착수
- 로컬 툴체인: Temurin JDK 11(`toolchain/jdk11`), Android cmdline-tools + SDK 29/34(`~/Android/Sdk`)
- 목표: 무수정 1.0.06 릴리즈 APK 빌드 + 기기 설치 (베이스라인 확보, 이후 diff 기준)
- 종료 조건: `app-release-*.apk` 생성, `adb install` 성공, 실행 스크린샷

**P1 — 데이터 탈중앙화 (1주)**
- 카탈로그를 리포 `catalog/apps.json`으로 이관(구 update.json → 스키마 v2 변환기 작성, `data/catalog_2023.csv` 참조)
- 앱의 하드코딩 URL 제거 → 설정 가능한 카탈로그 URL + 로컬 캐시 + 서명(JSON) 검증
- 호스팅: GitHub Releases(+ R2 옵션). 죽은 repo.senia.kr 의존 제거

**P2 — 자동 갱신 파이프라인 (2주)**
- 소스 어댑터: (1) 벤더 공식 직링크(교보·리디·예스24·알라딘·북큐브·밀리·네이버시리즈) (2) 미러 API 폴백
- `aapt2 dump badging` 기반 APK 프로브 → minSdk/targetSdk/ABI/splits/versionCode 수집
- 버전 선택 규칙: `minSdk <= 기기API` 중 versionCode 최대. 스플릿 번들(AAB)은 base+split 병합 또는 단일 APK 변형 우선
- 주 1회 크론 + 링크 헬스체크(`scripts/catalog_audit.py`), 실패 시 알림

**P3 — 구기기 호환성 엔진 (2~3주)**
- 케이스 A: 호환 최고 버전 서빙(기본값, 무해) — 예: 리디 Android 9 → 26.3.x
- 케이스 B: minSdk만 높은 앱의 매니페스트 패치·재서명(실험적, 서명 불일치 → 기존 앱 삭제 필요 안내)
- 케이스 C: 런타임 실패 진단(구 WebView, Play Services 부재, DRM/SafetyNet) — 설치 후 실행 로그 수집
- 법적 가드: 재배포는 벤더 약관 리스크 → **공식 URL 우선**, 미러는 링크 사망 시에만

**P4 — 앱 현대화 (3주+)**
- 택1: (a) RN 0.63 → 0.7x 업그레이드 (b) Kotlin/Compose 네이티브 재작성
- E-ink UX: 흑백 대비, 전체 리프레시 회피, 큰 터치 타깃, 스크롤 대신 페이지
- targetSdk 35, minSdk 21 유지, ABI arm64+armeabi-v7a
- 보안: QUERY_ALL_PACKAGES 최소화, 평문 HTTP 제거, 카탈로그 서명 검증

**P5 — 배포·운영**
- GitHub Releases(+자체 업데이터), 설치 가이드, Play Protect 경고 안내, 개인정보 처리방침(설치 앱 목록 로컬만)

## 5. 리스크

| 리스크 | 영향 | 대응 |
|---|---|---|
| 벤더 APK 재배포 약관 위반 | 프로젝트 중단 | 공식 다운로드 URL 직결 우선, 미러는 최후·비공개 옵션 |
| 벤더가 구버전 서버측 차단 | 앱 실행 불가 | "호환 최고 버전" 실측 검증, 실패 시 사용자에게 한계 명시 |
| AAB 스플릿 전용 배포 | 설치 실패 | base+config split 병합, ABI별 단일 APK 우선 |
| 서명 불일치로 업데이트 불가 | 재설치 강요 | 패치본은 별도 패키지명/안내 |
| DRM·Play Integrity | 열람 실패 | 케이스 C 진단, 불가 앱은 카탈로그에서 "미지원" 표기 |

## 6. 결정 기록 (Decisions)

- D1 (2026-11-29): 카탈로그를 외부 서버가 아닌 **포크 리포 내 JSON**으로 이관한다 — 서버 단일점 의존이 이 프로젝트를 죽인 원인이므로.
- D2: 배포는 **공식 벤더 URL 우선 + GitHub Releases 미러 폴백**. (약관 리스크 최소화)
- D3: 구기기 대응의 기본 전략은 **패치가 아니라 "호환 최고 버전 선택"**. 패치는 opt-in 실험 기능.
- D4: 앱 현대화는 재작성보다 **RN 업그레이드 우선**(기능 동등성 유지 비용 낮음). P3 완료 후 재평가.
