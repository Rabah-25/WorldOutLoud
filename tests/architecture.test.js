import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { build } from 'vite';

test('Quest is the only native application target; phones use the existing browser app', () => {
  assert.equal(fs.existsSync('android'), false);
  assert.ok(fs.existsSync('quest/WorldOutLoud/ProjectSettings/ProjectVersion.txt'));
  assert.doesNotMatch(fs.readFileSync('scripts/verify-project.ps1','utf8'), /NativeAndroid|android\/build|android\/native/);
  const manifest=JSON.parse(fs.readFileSync('dashboard/public/manifest.webmanifest','utf8'));
  assert.equal(manifest.start_url,'/');
  assert.ok(fs.existsSync('dashboard/src/main.jsx'));
});

test('dashboard is the sole frontend root and builds the production entry into root dist', async () => {
  for (const folder of ['quest', 'supabase', 'backend', 'dashboard']) {
    assert.ok(fs.statSync(folder).isDirectory(), folder);
  }
  for (const oldPath of ['web', 'public', 'deploy', 'index.html']) {
    assert.equal(fs.existsSync(oldPath), false, oldPath);
  }

  for (const file of ['_headers', 'icon-192.png', 'icon-512.png', 'manifest.webmanifest']) {
    assert.ok(fs.statSync(path.join('dashboard', 'public', file)).isFile(), file);
  }
  for (const file of ['account-api.mjs', 'cloudflare-worker.mjs', 'quest-discovery.mjs']) {
    assert.ok(fs.statSync(path.join('dashboard', 'deploy', file)).isFile(), file);
  }
  assert.match(fs.readFileSync('dashboard/index.html', 'utf8'), /src="\/src\/main\.jsx"/);
  assert.ok(fs.statSync('dashboard/src/app/router.js').isFile());
  assert.ok(fs.statSync('dashboard/src/components/common/WorkspaceGraphics.jsx').isFile());
  assert.equal(fs.existsSync('dashboard/src/workspace.jsx'), false);

  let outputDirectory;
  const result = await build({
    logLevel: 'silent',
    build: { write: false },
    plugins: [{
      name: 'check-dashboard-output',
      configResolved(config) {
        outputDirectory = config.build.outDir;
      },
    }],
  });
  assert.equal(outputDirectory, path.join(fs.realpathSync('.'), 'dist'));
  assert.ok(result.output.some(({ fileName }) => fileName === 'index.html'));
  assert.ok(result.output.some(({ fileName }) => /^assets\/pcm-worklet-.+\.js$/.test(fileName)));
});
