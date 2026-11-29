// [sem-next] 카탈로그 위치를 한 곳에서 관리한다.
// 외부 서버(git.senia.kr) 단일 의존이 이 프로젝트를 죽인 원인이므로,
// 카탈로그는 포크 리포가 단일 진실 소스가 된다.
//
// 기본값: 포크 리포의 catalog/update.json (GitHub raw = CDN, 무료·내구성)
// 로컬 검증 시: SEM_CATALOG_URL 환경 대신 아래 문자열을 LAN 주소로 바꿔 빌드한다.
export const CATALOG_URL =
    'https://raw.githubusercontent.com/oulico/SEM/main/catalog/update.json';

export const CATALOG_FALLBACK_URLS = [
  'https://git.senia.kr/update.json', // 구 서버(2026년 현재도 살아있음) — 폴백
];

export default {CATALOG_URL, CATALOG_FALLBACK_URLS};
