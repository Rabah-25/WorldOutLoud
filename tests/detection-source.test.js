import test from 'node:test';
import assert from 'node:assert/strict';
import {detectionSource} from '../dashboard/src/services/detection-source.js';
test('Gemini/legacy labels are never silently represented as native YOLO',()=>{
  assert.equal(detectionSource('quest_yolov9t'),'Quest YOLOv9t');
  assert.equal(detectionSource('backend_yolov9t'),'Server YOLOv9t');
  assert.equal(detectionSource('gemini'),'Gemini interpretation');
  assert.equal(detectionSource(undefined),'Source not recorded');
  assert.equal(detectionSource('gemini','fr'),'Interprétation Gemini');
});
