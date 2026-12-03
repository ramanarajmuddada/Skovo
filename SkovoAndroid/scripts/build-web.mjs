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
run('npx', ['vite', 'build', '--mode', 'web', '--outDir', `"${WWW}"`, '--emptyOutDir'], { cwd: WEB_APP });

// App-only behaviour (system bar colours) lives in a separate script, added to the
// built page here so the web app's own files stay untouched.
cpSync(path.join(ROOT, 'mobile', 'mobile-bridge.js'), path.join(WWW, 'mobile-bridge.js'));
const indexPath = path.join(WWW, 'index.html');
let html = readFileSync(indexPath, 'utf8');
if (!html.includes('mobile-bridge.js')) {
  html = html.replace('</body>', '    <script src="/mobile-bridge.js"></script>\n  </body>');
  writeFileSync(indexPath, html);
}
if (!html.includes('mobile-bridge.js')) {
  console.error('Could not add mobile-bridge.js to index.html');
  process.exit(1);
}
console.log('Web bundle ready.');
