import {after} from 'node:test';
import {cp, mkdtemp, readdir, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

// Each test file gets a clean build. Builders freely replace dist without
// racing another suite or modifying the developer's existing preview.
export async function buildFixture() {
  const root = fileURLToPath(new URL('../../', import.meta.url));
  const fixture = await mkdtemp(path.join(tmpdir(), 'mbd-phase1-'));
  after(() => rm(fixture, {recursive: true, force: true}));
  const pages = (await readdir(root)).filter(file => file.endsWith('.html'));
  const files = [...pages, 'assets', 'demos', 'apps', 'scripts', 'ASSET_MANIFEST.json',
    'IMAGE_CHANGE_MANIFEST.json', '.firebaserc', 'firebase.launch.json', 'firebase.staging.phase1.json'];
  for (const file of files) {
    await cp(path.join(root, file), path.join(fixture, file), {recursive: true});
  }
  return fixture;
}
