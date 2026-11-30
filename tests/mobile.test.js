import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

test('mobile manifest has standalone mode and real install icons',()=>{
 const manifest=JSON.parse(fs.readFileSync('dashboard/public/manifest.webmanifest','utf8'));
 assert.equal(manifest.display,'standalone');
 for(const icon of manifest.icons){
  const bytes=fs.readFileSync('dashboard/public'+icon.src);
  assert.equal(bytes.subarray(1,4).toString(),'PNG');
  const size=Number(icon.sizes.split('x')[0]);
  assert.equal(bytes.readUInt32BE(16),size);assert.equal(bytes.readUInt32BE(20),size);
 }
});
