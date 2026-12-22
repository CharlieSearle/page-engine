// node render.mjs job.json   (called by ../remotion_explainer.py)
// job: {props, publicDir, out, stills?: [seconds], stillsDir?}
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';

const here = path.dirname(fileURLToPath(import.meta.url));
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
// Use a headless Chrome that's already on the machine; otherwise Remotion downloads its own.
const findBrowser = () => {
  if (process.env.REMOTION_BROWSER) return process.env.REMOTION_BROWSER;
  const root = '/opt/pw-browsers';
  if (!fs.existsSync(root)) return null;
  for (const d of fs.readdirSync(root).filter((x) => x.startsWith('chromium_headless_shell-')).sort().reverse())
    for (const sub of fs.readdirSync(path.join(root, d)))
      for (const exe of ['chrome-headless-shell', 'headless_shell']) { const p = path.join(root, d, sub, exe); if (fs.existsSync(p) && fs.statSync(p).isFile()) return p; }
  return null;
};
const serveUrl = await bundle({entryPoint: path.join(here, 'src/index.ts'), publicDir: job.publicDir});
const base = {serveUrl, inputProps: job.props, browserExecutable: findBrowser(), logLevel: 'error'};
const composition = await selectComposition({...base, id: 'Explainer'});
if (job.stills) {
  fs.mkdirSync(job.stillsDir, {recursive: true});
  for (const s of job.stills) await renderStill({...base, composition, frame: Math.min(composition.durationInFrames - 1, Math.round(s * 30)), output: path.join(job.stillsDir, `still_${String(s).padStart(5, '0')}.png`)});
} else {
  await renderMedia({...base, composition, codec: 'h264', crf: 16, jpegQuality: 92, outputLocation: job.out});
}
console.log(JSON.stringify({seconds: composition.durationInFrames / 30}));
fs.rmSync(serveUrl, {recursive: true, force: true});
process.exit(0);
