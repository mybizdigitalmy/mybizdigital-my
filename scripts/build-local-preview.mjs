// Local review package only. Never alters the Hosting artifact.
import {execFileSync} from 'node:child_process';
import {cp, readFile, writeFile, readdir, mkdtemp} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {prepareNewsletter} from './phase1-newsletter.mjs';
const cwd = fileURLToPath(new URL('../', import.meta.url));
execFileSync(process.execPath, ['scripts/build-phase1-staging.mjs'], {cwd});
const preview = await mkdtemp(path.join(tmpdir(), 'mbd-review-'));
await cp(path.join(cwd, 'dist'), preview, {recursive: true});
const script = `if (location.protocol === 'file:') {
  // Owner-only visual proof. No unverified rating in either Hosting build.
  const heading = document.getElementById('mbd-comments-title');
  if (heading) {
    const label = document.createElement('p');
    label.textContent = 'Design preview · Sample reviews, rating unverified';
    label.style.cssText = 'margin:0 0 12px;color:#655023;font-size:13px;text-align:center';
    heading.before(label);
    heading.textContent = 'Rated 5.0 by First-Time Buyers';
    const section = heading.closest('#comments');
    for (const tag of section.querySelectorAll('.mbd-example-label')) {
      tag.className = 'mbd-marquee-stars';
      tag.setAttribute('aria-hidden', 'true');
      tag.textContent = '★★★★★';
    }
  }
  (${prepareNewsletter.toString()})(document.querySelector('.mbd-f-newsletter'), null);
}`;
await writeFile(path.join(preview, 'assets/local-check.js'), script);
for (const file of (await readdir(preview)).filter(x => x.endsWith('.html'))) {
  const name = path.join(preview, file);
  const html = await readFile(name, 'utf8');
  await writeFile(name, html.replace('</body>', '<script defer src="assets/local-check.js"></script></body>'));
}
console.log(preview);
