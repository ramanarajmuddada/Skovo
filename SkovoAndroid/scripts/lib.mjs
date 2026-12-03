// Shared helpers for the SkovoAndroid scripts.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const WEB_APP = path.resolve(ROOT, '..', 'Skovo');   // the web app: read from, never written to
export const WWW = path.join(ROOT, 'www');
export const ANDROID = path.join(ROOT, 'android');

const isWin = process.platform === 'win32';

/** Where the JDK and Android SDK live: the environment first, then the folder the setup script uses. */
export function toolchain() {
  const home = path.join(os.homedir(), 'skovo-android-tools');
  const javaHome = process.env.JAVA_HOME || (existsSync(path.join(home, 'jdk21')) ? path.join(home, 'jdk21') : '');
  const sdk = process.env.ANDROID_HOME || process.env.ANDROID_SDK_ROOT
    || (existsSync(path.join(home, 'sdk')) ? path.join(home, 'sdk') : '');
  return { javaHome, sdk };
}

export function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { stdio: 'inherit', shell: isWin, ...opts });
  if (r.status !== 0) {
    console.error(`\n"${cmd} ${args.join(' ')}" failed (exit ${r.status ?? r.signal}).`);
    process.exit(r.status || 1);
  }
}

export function toolEnv() {
  const { javaHome, sdk } = toolchain();
  const env = { ...process.env };
  if (javaHome) { env.JAVA_HOME = javaHome; env.PATH = `${path.join(javaHome, 'bin')}${path.delimiter}${env.PATH}`; }
  if (sdk) { env.ANDROID_HOME = sdk; env.ANDROID_SDK_ROOT = sdk; }
  return env;
}

export { isWin };
