"""Bounded frame selection; optional pretrained detector and Tesseract OCR."""
import os
import shutil
import subprocess
import time
import cv2
import numpy as np


class Vision:
    def __init__(self, model=None, load_model=True):
        self.previous = None
        self.last_saved = 0
        self.model = model
        weights = os.getenv('YOLO_MODEL') if load_model else None
        if weights:
            from ultralytics import YOLO
            self.model = YOLO(weights)  # Explicit local weights; no automatic model download.

    def process(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        thumb = cv2.resize(gray, (32, 32)).astype(float)
        novelty = 255 if self.previous is None else float(np.abs(thumb - self.previous).mean())
        if sharpness < 40 or novelty < 8 or time.monotonic() - self.last_saved < 2:
            return None
        enhanced = image
        if gray.mean() < 65:
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            lab[:, :, 0] = cv2.createCLAHE(2, (8, 8)).apply(lab[:, :, 0])
            enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        text = ''
        if shutil.which('tesseract'):
            ok, png = cv2.imencode('.png', enhanced)
            if not ok: raise ValueError('OCR input encoding failed')
            result = subprocess.run(['tesseract', 'stdin', 'stdout', '-l', 'eng+fra'],
                                    input=png.tobytes(), capture_output=True, timeout=15)
            if result.returncode:
                raise RuntimeError('OCR failed; install Tesseract eng and fra language data')
            text = result.stdout.decode('utf-8').strip()
        objects = []
        if self.model is not None:
            result = self.model.predict(enhanced, verbose=False, conf=0.45)[0]
            for box in result.boxes:
                objects.append({'label': result.names[int(box.cls.item())],
                                'confidence': float(box.conf.item()),
                                'box': box.xyxy[0].tolist(), 'distance_m': None})
        for quality in (70,50,35):
            ok, jpg = cv2.imencode('.jpg', enhanced, [cv2.IMWRITE_JPEG_QUALITY, quality])
            if ok and len(jpg)<=150000:
                break
        if not ok:
            raise ValueError('Image encoding failed')
        if len(jpg)>150000:
            raise ValueError('Selected image exceeds private bucket limit')
        self.previous, self.last_saved = thumb, time.monotonic()
        return jpg.tobytes(), text, objects, sharpness
