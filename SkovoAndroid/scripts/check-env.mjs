// `npm run doctor` — is this computer ready to build the Android app?
import { existsSync } from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ANDROID, ROOT, WEB_APP, toolchain, toolEnv, isWin } from './lib.mjs';

const { javaHome, sdk } = toolchain();
const rows = [];
const check = (name, ok, detail) => rows.push({ name, ok, detail });

const major = Number(process.versions.node.split('.')[0]);
check('Node 22 or newer', major >= 22, process.version);

if (javaHome) {
  const r = spawnSync(path.join(javaHome, 'bin', isWin ? 'java.exe' : 'java'), ['-version'], { encoding: 'utf8' });
  const v = ((r.stderr || r.stdout || '').match(/version "([^"]+)"/) || [])[1];
  check('JDK 21', Boolean(v) && Number(v.split('.')[0]) >= 21, `${v || 'not found'} (${javaHome})`);
} else check('JDK 21', false, 'set JAVA_HOME');

check('Android SDK platform 36', Boolean(sdk) && existsSync(path.join(sdk, 'platforms', 'android-36')), sdk || 'set ANDROID_HOME');
check('Android build-tools 36', Boolean(sdk) && existsSync(path.join(sdk, 'build-tools', '36.0.0')), '');
check('Web app packages installed', existsSync(path.join(WEB_APP, 'node_modules')), WEB_APP);
check('Android project', existsSync(path.join(ANDROID, 'gradlew.bat')), ANDROID);
check('Release signing key (keystore.properties)', existsSync(path.join(ROOT, 'keystore.properties')),
  'needed only for the release AAB; see README.md');

let bad = 0;
for (const r of rows) { console.log(`${r.ok ? 'OK  ' : 'MISSING'}  ${r.name}${r.detail ? '  - ' + r.detail : ''}`); if (!r.ok) bad++; }
void toolEnv;
process.exit(bad ? 1 : 0);
