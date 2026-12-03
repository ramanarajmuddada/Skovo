// Builds the icon and splash source images from the web app's logo, then lets
// @capacitor/assets turn them into every Android size.   npm run icons
import path from 'node:path';
import { mkdirSync } from 'node:fs';
import sharp from 'sharp';
import { ROOT, WEB_APP, run } from './lib.mjs';

const logoFile = path.join(WEB_APP, 'public', 'skovo-logo-blue.jpg');
const out = path.join(ROOT, 'resources');
mkdirSync(out, { recursive: true });

const WHITE = { r: 255, g: 255, b: 255, alpha: 1 };
const DARK = { r: 2, g: 6, b: 23, alpha: 1 };       // #020617, the web app's dark background

const logo = (size) => sharp(logoFile).resize(size, size, { fit: 'contain', background: WHITE }).png().toBuffer();

// Legacy / store icon: the logo filling a white square.
await sharp({ create: { width: 1024, height: 1024, channels: 4, background: WHITE } })
  .composite([{ input: await logo(900), gravity: 'center' }]).png().toFile(path.join(out, 'icon-only.png'));

// Adaptive icon: the logo inside the safe zone (about two thirds) over a white background layer.
await sharp({ create: { width: 1024, height: 1024, channels: 4, background: WHITE } })
  .composite([{ input: await logo(680), gravity: 'center' }]).png().toFile(path.join(out, 'icon-foreground.png'));
await sharp({ create: { width: 1024, height: 1024, channels: 4, background: WHITE } })
  .png().toFile(path.join(out, 'icon-background.png'));

// Splash: a white rounded tile with the logo, on the app's dark background.
const tile = Buffer.from(
  '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="900"><rect width="900" height="900" rx="200" fill="#fff"/></svg>');
const splash = await sharp({ create: { width: 2732, height: 2732, channels: 4, background: DARK } })
  .composite([
    { input: tile, gravity: 'center' },
    { input: await logo(760), gravity: 'center' },
  ]).png().toBuffer();
await sharp(splash).toFile(path.join(out, 'splash.png'));
await sharp(splash).toFile(path.join(out, 'splash-dark.png'));

run('npx', ['capacitor-assets', 'generate', '--android',
  '--iconBackgroundColor', '"#ffffff"', '--iconBackgroundColorDark', '"#ffffff"',
  '--splashBackgroundColor', '"#020617"', '--splashBackgroundColorDark', '"#020617"'], { cwd: ROOT });
