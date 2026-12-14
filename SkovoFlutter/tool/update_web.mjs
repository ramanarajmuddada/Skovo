// Copies the latest website screens into the Flutter app.
//   node tool/update_web.mjs      (run from the SkovoFlutter folder)
// It builds the web app the same way the Android app does (no landing page),
// then copies the result into assets/www. Build the APK afterwards.
import { execSync } from 'node:child_process';
import { cpSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const mobile = path.join(app, '..', 'SkovoAndroid');
const out = path.join(app, 'assets', 'www');

execSync('node scripts/build-web.mjs', { cwd: mobile, stdio: 'inherit' });
rmSync(out, { recursive: true, force: true });
cpSync(path.join(mobile, 'www'), out, { recursive: true });
// The other Android app's helper script is not used here.
rmSync(path.join(out, 'mobile-bridge.js'), { force: true });
const index = path.join(out, 'index.html');
writeFileSync(index, readFileSync(index, 'utf8').replace(/\s*<script src="\/mobile-bridge\.js"><\/script>/, ''));
console.log('assets/www updated.');
