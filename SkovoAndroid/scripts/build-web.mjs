// Builds the existing web app (student + achiever site) into SkovoAndroid/www.
//
// The web app is built exactly as `npm run build:web` builds it for skovoai.com
// (same mode, same .env.web), but written into this folder. Nothing inside the
// web app's folder is created or changed.
import { cpSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { ROOT, WEB_APP, WWW, run } from './lib.mjs';

if (!existsSync(path.join(WEB_APP, 'package.json'))) {
  console.error(`Web app not found at ${WEB_APP}`);
  process.exit(1);
}
if (!existsSync(path.join(WEB_APP, 'node_modules'))) {
  console.error(`Install the web app's packages first:  cd "${WEB_APP}" && npm ci --legacy-peer-deps`);
  process.exit(1);
}

console.log('Building the web app into', WWW);
// vite.app.config.mjs = the web app's config + the app's own differences (no landing page).
const config = path.join(ROOT, 'mobile', 'vite.app.config.mjs');
run('npx', ['vite', 'build', '--config', `"${config}"`, '--mode', 'web', '--outDir', `"${WWW}"`, '--emptyOutDir'], { cwd: WEB_APP });

// App-only behaviour (system bar colours) lives in a separate script, added to the
// built page here so the web app's own files stay untouched.
cpSync(path.join(ROOT, 'mobile', 'mobile-bridge.js'), path.join(WWW, 'mobile-bridge.js'));
const indexPath = path.join(WWW, 'index.html');
let html = readFileSync(indexPath, 'utf8');
if (!html.includes('mobile-bridge.js')) {
  html = html.replace('</body>', '    <script src="/mobile-bridge.js"></script>\n  </body>');
}
// In the app the page must NOT be drawn under the status bar. Without
// viewport-fit=cover, Capacitor (Android 15+, edge to edge) pads the app clear
// of the status bar and the bottom navigation bar; see MainActivity.java.
// The website keeps viewport-fit=cover.
html = html.replace(/,\s*viewport-fit=cover/, '');
writeFileSync(indexPath, html);
if (/viewport-fit=cover/.test(html)) {
  console.error('Could not remove viewport-fit=cover from the app page');
  process.exit(1);
}
if (!html.includes('mobile-bridge.js')) {
  console.error('Could not add mobile-bridge.js to index.html');
  process.exit(1);
}
console.log('Web bundle ready.');
