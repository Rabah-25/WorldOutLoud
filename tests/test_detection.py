import numpy as np
from backend.services.vision.detection import OnnxDetector


def test_yolo_letterbox_boxes_class_nms_and_confidence():
    detector=OnnxDetector.__new__(OnnxDetector)
    detector.names=['class-'+str(i) for i in range(80)]
    rows=np.zeros((4,84),np.float32)
    rows[:,:4]=[320,320,160,80]
    rows[0,4]=.9;rows[1,4]=.8;rows[2,5]=.85;rows[3,6]=.2
    result=detector.decode(rows,640,320,1,0,160,.45)
    assert len(result)==2
    assert [r['label'] for r in result]==['class-0','class-1']
    assert result[0]['box']==[240.,120.,400.,200.]
    assert all(r['distance_m'] is None for r in result)
