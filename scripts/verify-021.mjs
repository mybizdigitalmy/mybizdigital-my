import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const cwd=fileURLToPath(new URL('../',import.meta.url));
const run=(exe,...args)=>execFileSync(exe,args,{cwd,stdio:'inherit'});
run(process.execPath,'scripts/build-021.mjs',...process.argv.slice(2));
run(process.execPath,'--test','tests/phase1/phase1-012.test.mjs','tests/phase1/021.test.mjs');
run('python3','tests/phase1/021-links.py');
run('python3','tests/phase1/021-browser.py');
