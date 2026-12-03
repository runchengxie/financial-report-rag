import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile, rename, rm, symlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, basename } from 'node:path';
import { spawnSync } from 'node:child_process';
const routes=['','docs/','docs/guide/', 'docs/poc/', 'docs/human-run/','docs/a-share-models/','docs/validation-2026-12-02/','docs/validation-a-share-2026-12-02/','docs/memory/','docs/agent-collaboration/','docs/autogen/','docs/agent-experiments-2026-12-03/'];
async function fixture(run) {
  const output=await mkdtemp(join(tmpdir(),'financial-site-boundary-'));
  try {
    for(const locale of ['','zh-CN/']) for(const route of routes) {
      const path=join(output,locale,route);await mkdir(path,{recursive:true});
      await writeFile(join(path,'index.html'),`<html lang="${locale?'zh-CN':'en'}"><a href="/financial-report-rag/">Home</a></html>`);
    }
    const validate=()=>spawnSync(process.execPath,['scripts/validate-build.mjs'],{cwd:new URL('..',import.meta.url),env:{...process.env,SITE_OUTPUT_DIR:output},encoding:'utf8'});
    await run(output,validate);
  } finally {await rm(output,{recursive:true});}
}
test('accepts the complete locale route allowlist',()=>fixture(async(_,validate)=>assert.equal(validate().status,0)));
test('rejects a substituted route even with the expected page count',()=>fixture(async(output,validate)=>{
  await rename(join(output,'docs/guide'),join(output,'docs/unreviewed'));
  assert.notEqual(validate().status,0);
}));
test('rejects unreviewed runtime assets and symbolic links',()=>fixture(async(output,validate)=>{
  const artifact=join(output,'server.log');await writeFile(artifact,'runtime log');assert.notEqual(validate().status,0);await rm(artifact);
  await symlink(join(output,'index.html'),join(output,'copy.html'));assert.notEqual(validate().status,0);
}));
test('rejects personal paths without depending on a specific owner',()=>fixture(async(output,validate)=>{
  await writeFile(join(output,'index.html'),'<html lang="en">/home/example-owner/private/report.pdf</html>');
  assert.notEqual(validate().status,0);
}));
test('rejects broken local fragments',()=>fixture(async(output,validate)=>{
  await writeFile(join(output,'index.html'),'<html lang="en"><a href="#absent">Section</a></html>');
  assert.notEqual(validate().status,0);
}));

test('data attributes do not create fragment anchors',()=>fixture(async(output,validate)=>{
  await writeFile(join(output,'index.html'),'<html lang="en"><div data-id="section"></div><a href="#section">Section</a></html>');
  assert.notEqual(validate().status,0);
  await writeFile(join(output,'index.html'),'<html lang="en"><div id="section"></div><a href="#section">Section</a></html>');
  assert.equal(validate().status,0);
}));
test('decoded targets must remain inside the publication directory',()=>fixture(async(output,validate)=>{
  const name=basename(output)+'-outside.html';const outside=join(output,'..',name);
  await writeFile(outside,'<html lang="en"></html>',{flag:'wx'});
  try {
    await writeFile(join(output,'index.html'),`<html lang="en"><a href="/financial-report-rag/%2e%2e%2f${name}">Outside</a></html>`);
    assert.notEqual(validate().status,0);
  } finally {await rm(outside);}
}));

test('rejects an omitted reviewed agent guide',()=>fixture(async(output,validate)=>{
  await rm(join(output,'zh-CN/docs/memory'),{recursive:true});
  assert.notEqual(validate().status,0);
}));
test('rejects an extra document even beside all 24 reviewed pages',()=>fixture(async(output,validate)=>{
  const path=join(output,'docs/agent-future');await mkdir(path,{recursive:true});
  await writeFile(join(path,'index.html'),'<html lang="en"></html>');
  assert.notEqual(validate().status,0);
}));
