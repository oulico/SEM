// [sem-next] npm postinstall fixer — 멱등(idempotent).
// 이유: RN 0.63 시대 서드파티 라이브러리들이 jcenter()+구 AGP classpath 를 buildscript 에 선언하는데,
// jcenter 는 2021년 종료되어 의존성 해석이 실패한다. 빌드스크립트에서 해당 블록을 제거하면
// 루트(android/build.gradle)의 AGP 4.2.2 를 상속받아 정상 빌드된다.
const fs = require('fs');
const path = require('path');

const LIBS = [
  'react-native-fast-image',
  'react-native-exit-app',
  'rn-fetch-blob',
  'react-native-apk-installer-n',
];

function stripBuildscript(src) {
  let out = '';
  let i = 0;
  while (true) {
    const rest = src.slice(i);
    const m = rest.match(/buildscript\s*\{/);
    if (!m) { out += rest; break; }
    const start = i + m.index;
    out += src.slice(i, start);
    let j = i + m.index + m[0].length - 1; // index of '{'
    let depth = 0;
    while (j < src.length) {
      if (src[j] === '{') depth++;
      else if (src[j] === '}') { depth--; if (depth === 0) break; }
      j++;
    }
    i = j + 1;
    out += '// [sem-next] buildscript block removed: inherit root AGP (jcenter is dead)\n';
  }
  return out;
}

let changed = 0;
for (const lib of LIBS) {
  const p = path.join(__dirname, '..', 'node_modules', lib, 'android', 'build.gradle');
  if (!fs.existsSync(p)) { console.log(`[postinstall_fix] skip (missing) ${lib}`); continue; }
  const before = fs.readFileSync(p, 'utf8');
  const after = stripBuildscript(before).replace(/jcenter\(\)/g, 'mavenCentral()');
  if (after !== before) {
    fs.writeFileSync(p, after);
    changed++;
    console.log(`[postinstall_fix] patched ${lib}`);
  }
}
console.log(`[postinstall_fix] done (${changed} file(s) changed)`);
