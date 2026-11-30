// [sem-next] 카탈로그 서명 검증 (Ed25519).
//
// 카탈로그(update.json)는 "무엇을 설치할지"를 지시하는 파일이므로, 이 파일이 위조되면
// 앱이 공격자 서버의 APK를 설치하게 된다. 배포 시 개인키로 서명하고, 앱은 내장 공개키로
// 검증을 통과한 카탈로그만 신뢰한다.
//
// 키 관리:
//   개인키  ~/Work/SEM/keys/catalog-signing.pem  (오프라인 보관, 저장소 커밋 금지)
//   공개키  아래 PUBLIC_KEY_B64 (앱에 내장)
//   서명    python3 scripts/sign_catalog.py → catalog/update.json.sig
//
// 주의: 공개키를 바꾸면 앱도 함께 배포해야 한다(구버전 앱은 새 카탈로그를 거부).
import nacl from 'tweetnacl';

export const PUBLIC_KEY_B64 = 'NU8kZC2NysJ9DDso0y/OnuSn1iVhLoi4838aFK79zos=';

// RN(Hermes)에는 Buffer/atob 가 없으므로 자체 base64 디코더를 쓴다.
const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
const B64_LOOKUP = (() => {
  const t = new Uint8Array(256).fill(255);
  for (let i = 0; i < B64.length; i++) t[B64.charCodeAt(i)] = i;
  t['='.charCodeAt(0)] = 0;
  return t;
})();

export function base64ToBytes(b64) {
  const clean = String(b64).replace(/[\s\r\n]/g, '');
  const len = clean.length;
  let pad = 0;
  if (len && clean[len - 1] === '=') pad++;
  if (len > 1 && clean[len - 2] === '=') pad++;
  const out = new Uint8Array(((len * 3) >> 2) - pad);
  let p = 0;
  for (let i = 0; i < len; i += 4) {
    const a = B64_LOOKUP[clean.charCodeAt(i)];
    const b = B64_LOOKUP[clean.charCodeAt(i + 1)];
    const c = i + 2 < len ? B64_LOOKUP[clean.charCodeAt(i + 2)] : 0;
    const d = i + 3 < len ? B64_LOOKUP[clean.charCodeAt(i + 3)] : 0;
    const n = (a << 18) | (b << 12) | (c << 6) | d;
    if (p < out.length) out[p++] = (n >> 16) & 0xff;
    if (p < out.length) out[p++] = (n >> 8) & 0xff;
    if (p < out.length) out[p++] = n & 0xff;
  }
  return out;
}

/**
 * @param {string} jsonBase64 카탈로그 파일 원본 바이트(base64)
 * @param {string} sigBase64  서명 파일 내용(base64)
 * @returns {boolean}
 */
export function verifyCatalogSignature(jsonBase64, sigBase64) {
  try {
    if (!jsonBase64 || !sigBase64) return false;
    const pk = base64ToBytes(PUBLIC_KEY_B64);
    const sig = base64ToBytes(String(sigBase64).trim());
    if (pk.length !== 32 || sig.length !== nacl.sign.signatureLength) return false;
    const msg = base64ToBytes(String(jsonBase64));
    return nacl.sign.detached.verify(msg, sig, pk);
  } catch (e) {
    console.log('[catalog] 서명 검증 예외:', e?.message);
    return false;
  }
}

export default {PUBLIC_KEY_B64, base64ToBytes, verifyCatalogSignature};
