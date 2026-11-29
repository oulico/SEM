// [sem-next] 다운로드한 파일(APK 또는 XAPK)을 설치한다.
// 2026년 기준 주요 이북 앱은 XAPK(AAB 스플릿) 배포가 기본이라, zip 안에 APK가 여러 개면
// PackageInstaller 세션으로 base + splits 를 한 번에 설치한다(SplitInstaller 네이티브 모듈).
import {NativeModules} from 'react-native';
import RNFS from 'react-native-fs';
import RNApkInstallerN from 'react-native-apk-installer-n';

const {unzip} = require('react-native-zip-archive');

const EXTRACT_DIR = `${RNFS.CachesDirectoryPath}/@sem_extract`;

async function cleanDir(dir) {
  const exists = await RNFS.exists(dir);
  if (exists) {
    await RNFS.unlink(dir);
  }
  await RNFS.mkdir(dir);
}

/**
 * @param {string} filePath 다운로드된 파일 경로 (.apk 여도 zip 구조면 스플릿으로 처리)
 * @returns {Promise<{mode: 'split'|'single', count?: number}>}
 */
export async function installDownloadedPackage(filePath) {
  let entries = [];
  try {
    await cleanDir(EXTRACT_DIR);
    await unzip(filePath, EXTRACT_DIR);
    entries = await RNFS.readDir(EXTRACT_DIR);
  } catch (e) {
    // zip 이 아니면 단일 APK 로 간주
    console.log('[install] unzip 실패 → 단일 APK 로 처리', e?.message);
  }

  const apks = entries
    .filter(f => f.isFile() && f.name.toLowerCase().endsWith('.apk'))
    .sort((a, b) => {
      // base(config. 으로 시작하지 않는 것)를 먼저
      const av = a.name.toLowerCase().startsWith('config.') ? 1 : 0;
      const bv = b.name.toLowerCase().startsWith('config.') ? 1 : 0;
      return av - bv;
    });

  if (apks.length > 0 && NativeModules.SplitInstaller) {
    console.log('[install] split install:', apks.map(a => a.name).join(', '));
    await NativeModules.SplitInstaller.install(apks.map(a => a.path));
    RNFS.unlink(EXTRACT_DIR).catch(() => {});
    return {mode: 'split', count: apks.length};
  }

  // 폴백: 구형 기기 / 순수 APK
  if (NativeModules.SplitInstaller) {
    await NativeModules.SplitInstaller.installSingle(filePath);
  } else {
    RNApkInstallerN.install(filePath);
  }
  RNFS.unlink(EXTRACT_DIR).catch(() => {});
  return {mode: 'single'};
}

export default {installDownloadedPackage};
