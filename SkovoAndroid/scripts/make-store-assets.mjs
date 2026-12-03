// Play Store graphics that do not need the app running:  npm run store:assets
//   store/assets/icon-512.png             512x512 app icon
//   store/assets/feature-graphic.png      1024x500 banner
import path from 'node:path';
import { mkdirSync } from 'node:fs';
import sharp from 'sharp';
import { ROOT, WEB_APP } from './lib.mjs';

const out = path.join(ROOT, 'store', 'assets');
mkdirSync(out, { recursive: true });
const logoFile = path.join(WEB_APP, 'public', 'skovo-logo-blue.jpg');
const WHITE = { r: 255, g: 255, b: 255, alpha: 1 };

// 512x512 icon (the store applies its own rounded mask, so keep it square).
await sharp(path.join(ROOT, 'resources', 'icon-only.png')).resize(512, 512).png().toFile(path.join(out, 'icon-512.png'));

// 1024x500 feature graphic: logo tile on the left, name and promise on the right.
const W = 1024, H = 500;
const bg = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">
  <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#020617"/><stop offset="1" stop-color="#1e1b4b"/></linearGradient></defs>
  <rect width="${W}" height="${H}" fill="url(#g)"/>
  <circle cx="930" cy="60" r="220" fill="#7c3aed" opacity="0.18"/>
  <circle cx="1000" cy="470" r="160" fill="#f97316" opacity="0.14"/>
  <text x="440" y="215" font-family="Arial, Helvetica, sans-serif" font-size="96" font-weight="800" fill="#ffffff" letter-spacing="2">SKOVO</text>
  <text x="444" y="278" font-family="Arial, Helvetica, sans-serif" font-size="34" fill="#c7d2fe">Cohorts, colleges and career</text>
  <text x="444" y="322" font-family="Arial, Helvetica, sans-serif" font-size="34" fill="#c7d2fe">readiness for Indian students</text>
  <text x="444" y="396" font-family="Arial, Helvetica, sans-serif" font-size="26" fill="#fdba74">Learn live from verified achievers</text>
</svg>`);
const tile = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><rect width="300" height="300" rx="64" fill="#fff"/></svg>');
const logo = await sharp(logoFile).resize(260, 260, { fit: 'contain', background: WHITE }).png().toBuffer();
await sharp(bg).composite([
  { input: tile, left: 90, top: 100 },
  { input: logo, left: 110, top: 120 },
]).png().toFile(path.join(out, 'feature-graphic.png'));
console.log('Wrote', out);
