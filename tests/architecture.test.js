import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

test('Quest is the only native application target; phones use the existing browser app', () => {
  assert.equal(fs.existsSync('android'), false);
  assert.ok(fs.existsSync('quest/WorldOutLoud/ProjectSettings/ProjectVersion.txt'));
  assert.doesNotMatch(fs.readFileSync('scripts/verify-project.ps1','utf8'), /NativeAndroid|android\/build|android\/native/);
  const manifest=JSON.parse(fs.readFileSync('public/manifest.webmanifest','utf8'));
  assert.equal(manifest.start_url,'/');
  assert.ok(fs.existsSync('web/main.jsx'));
});
