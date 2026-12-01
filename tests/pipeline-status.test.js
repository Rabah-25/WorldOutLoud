import test from 'node:test';
import assert from 'node:assert/strict';
import {cameraPhase, viewerPhase, savedCount} from '../dashboard/src/services/pipeline-status.js';
test('saved observations never imply a live camera', () => {
  const historical = {stream:false, publisher_state:'none', pipeline:{storage:{total_ready:121}}};
  assert.equal(cameraPhase(historical),'idle');
  assert.equal(savedCount(historical),121);
  assert.equal(savedCount(null),null);
  assert.equal(savedCount({pipeline:{storage:{total_ready:0}}}),0);
});
test('connected ICE is not decoded video and old frames are stale', () => {
  assert.equal(viewerPhase('connected',null),'waiting_frames');
  assert.equal(viewerPhase('connected',{decoded:20,age_ms:5001}),'stale');
  assert.equal(viewerPhase('connected',{decoded:21,age_ms:0}),'live');
  assert.equal(cameraPhase({publisher_state:'connected',stream:false}),'stale');
});
