// npm run build:apk  -> android/app/build/outputs/apk/debug/app-debug.apk   (for testing)
// npm run build:aab  -> android/app/build/outputs/bundle/release/app-release.aab   (for Google Play)
import { existsSync } from 'node:fs';
import path from 'node:path';
import { ANDROID, ROOT, isWin, run, toolEnv } from './lib.mjs';

const task = process.argv[2] || 'bundleRelease';
if (!['assembleDebug', 'bundleRelease', 'assembleRelease'].includes(task)) {
  console.error('Usage: node scripts/build-android.mjs <assembleDebug|bundleRelease|assembleRelease>');
  process.exit(1);
}
if (task !== 'assembleDebug' && !existsSync(path.join(ROOT, 'keystore.properties'))) {
  console.error('keystore.properties is missing, so the release cannot be signed. See README.md ("Signing key").');
  process.exit(1);
}

// 1. fresh web bundle, copied into the Android project
run('node', ['scripts/build-web.mjs'], { cwd: ROOT, env: toolEnv() });
run('npx', ['cap', 'sync', 'android'], { cwd: ROOT, env: toolEnv() });

// 2. Gradle
run(isWin ? `"${path.join(ANDROID, 'gradlew.bat')}"` : './gradlew', [task], { cwd: ANDROID, env: toolEnv() });
