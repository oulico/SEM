# CODE REVIEW — 포크 1.0.06 (2026-11-29)

대상: `repo/` HEAD(`ac16bfb`+문서), RN 0.63.4 / AGP 4.2.2 / targetSdk 29 / minSdk 16

## P0 — 이대로면 목표 달성 불가 (Blockers)

1. ~~**스플릿 APK 설치 불가**~~ → **해결(2026-11-29)**: `SplitInstallerModule` 추가, 노바2에서 알라딘 eBook 스플릿 설치 검증 — `react-native-apk-installer-n`은 `ACTION_VIEW`로 단일 APK만 설치(`RNApkInstallerNModule.java:31`). 현재 주요 이북 앱(리디·밀리·교보·예스24·알라딘)은 모두 XAPK/AAB 스플릿 배포 → 카탈로그만 최신화해도 설치 단계에서 실패.
   해결: `PackageInstaller` 세션(`SessionParams.MODE_FULL_INSTALL`) + `writeSplits`로 base+config 동시 설치. 동시에 XAPK(zip) 해제·검증 로직 필요.
2. ~~**카탈로그 무서명**~~ → **해결(2026-11-30)**: Ed25519 서명(`catalog/update.json.sig`) + 앱 내 검증(공개키 내장, tweetnacl). 변조 카탈로그는 새로고침 단계에서 거부됨을 실기기로 확인. (APK sha256 검증은 미구현) — `src/MainScreen.js:868` `https://git.senia.kr/update.json`. 이 JSON이 APK URL을 지배하므로 서버 탈취 시 임의 APK 배포 경로가 된다. APK `sha256` 검증도 없음.
   해결: 카탈로그 Ed25519 서명 + 각 variant `sha256` 필수화(설치 직전 검증).
3. **(미해결) 평문 HTTP + TLS 검증 우회** — manifest `usesCleartextTraffic="true"`, 카탈로그 APK URL이 `http://`, 그리고 `RNFetchBlob.config({trusty:true})`(자체 업데이트 다운로드, `MainScreen.js:562`)로 인증서 검증을 끈다. MITM으로 악성 APK 주입 가능.
   해결: HTTPS 전용, `trusty` 제거, 서명 검증으로 최종 방어.

## P1 — 정확성/유지보수

4. **호환 판정이 수기 필드 의존** — `Platform.Version >= item.minimum_android_sdk`(`AppList.js:165` 등)로 UI는 이미 기기 필터가 있으나, `minimum_android_sdk`가 사람이 적은 값(2023년 기준). 파이프라인에서 APK 실측값으로 채워야 신뢰 가능.
5. **버전 비교 로직이 문자열 기반 + 필드 중복** — `item.versionName !== newVersion.current` 같은 비교가 여러 곳에 흩어져 있고(`AppList.js:165,262,813,820,933`), `versionCode <= newVersionCode.current` 조건이 섞여 있어 업데이트 판정이 취약. versionCode 단일 기준으로 통일 권장.
6. **minSdk 16 선언 vs 실효 하한** — 의존성(RN 0.63, AndroidX, reanimated 2.x)이 21 미만을 실질 지원하지 않음. 21로 올려 빌드/테스트 매트릭스를 정직하게.
7. **저장소 권한 모델이 구식** — `WRITE_EXTERNAL_STORAGE`+`requestLegacyExternalStorage` (targetSdk 29 기준). 다운로드는 앱 캐시만 쓰므로 외부 저장소 권한 자체를 제거 가능(권한 팝업 감소).
8. **QUERY_ALL_PACKAGES** — 설치된 앱 목록 조회용. 사이드로드는 정책 무관이나, `getInstalledPackages()` 호출을 패키지 화이트리스트 기반 `<queries>`로 좁히면 개인정보 노출면이 줄어든다.

## P2 — UX / E-ink

9. **E-ink 최적화 부재** — Animated/ProgressBar(`react-native-animated-progress`), FlatList 스크롤 애니메이션 등 잔상 유발 요소 다수. Nova 2에서 체감 품질 좌우.
10. **릴리스 서명 미설정 상태였음** — `signingConfigs.release`가 `keystore.properties` 없으면 비어 있어 unsigned/실패. 신규 키스토어 생성 완료(`android/app/sem-release.jks`, gitignore).

## 참고 — 이미 잘 되어 있는 것

- `Platform.Version` 기반 기기 호환 UI 분기, 버전 선택 모달(`past_version_list`), 설치된 앱 감지(`InstalledAppsModule`)는 재사용 가치가 높다.
- ABI 분리 빌드(arm64/armv7/x86)가 이미 구성되어 있어 Nova 2(32/64비트 무관) 대응은 문제 없음.
- MIT 라이선스, 라이선스 고지 화면(OSSLicense) 구현됨.
