"""Local, non-identifying face redaction. Never substitute the input on failure."""
from threading import local
import cv2
import numpy as np
from aiortc import VideoStreamTrack
from av import VideoFrame
import asyncio

POLICY = 'opencv-face-pixelation-v1'
_models = local()

def detector():
    if not hasattr(_models, 'face'):
        model = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        if model.empty(): raise ValueError('FACE_MODEL_UNAVAILABLE')
        _models.face = model
    return _models.face

def profile_detector():
    if not hasattr(_models,'profile'):
        model=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_profileface.xml')
        if model.empty():raise ValueError('FACE_MODEL_UNAVAILABLE')
        _models.profile=model
    return _models.profile

def redact(image):
    gray = cv2.equalizeHist(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    safe = image.copy()
    model = detector()
    # Rotate the view, including its writable mask, so sideways faces map back to source pixels.
    mask = np.zeros(gray.shape, np.uint8)
    for turns in range(4):
        view = np.ascontiguousarray(np.rot90(gray, turns))
        rotated_mask = np.rot90(mask, turns)
        height, width = view.shape
        # Mirror edges to give a partly clipped frontal face a complete candidate window.
        pad=min(64,min(height,width)//4)
        scan=cv2.copyMakeBorder(view,pad,pad,pad,pad,cv2.BORDER_REFLECT_101)
        for x, y, w, h in model.detectMultiScale(scan, scaleFactor=1.1, minNeighbors=4, minSize=(20,20)):
            x,y=x-pad,y-pad
            if x+w<=0 or y+h<=0 or x>=width or y>=height:continue
            dx, dy = max(3,w//3), max(3,h//3)
            rotated_mask[max(0,y-dy):min(height,y+h+dy), max(0,x-dx):min(width,x+w+dx)] = 255
    profile=profile_detector()
    for mirrored in (False,True):
        view=cv2.flip(gray,1) if mirrored else gray
        view_mask=np.fliplr(mask) if mirrored else mask
        height,width=view.shape
        for x,y,w,h in profile.detectMultiScale(view,scaleFactor=1.1,minNeighbors=4,minSize=(20,20)):
            dx,dy=max(3,w//3),max(3,h//3)
            view_mask[max(0,y-dy):min(height,y+h+dy),max(0,x-dx):min(width,x+w+dx)]=255
    safe[mask != 0] = 96  # Solid blocks remove detail from every detected face and its margin.
    return safe

def protected_jpeg(data):
    image=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
    if image is None: raise ValueError('INVALID_PRIVATE_IMAGE')
    ok,jpeg=cv2.imencode('.jpg',redact(image),[cv2.IMWRITE_JPEG_QUALITY,70])
    if not ok: raise ValueError('REDACTION_ENCODING_FAILED')
    return jpeg.tobytes()

class PrivateVideoTrack(VideoStreamTrack):
    def __init__(self, source):
        super().__init__(); self.source=source
    async def recv(self):
        frame=await self.source.recv()
        def convert():
            image=frame.to_ndarray(format='bgr24');h,w=image.shape[:2]
            if max(h,w)>640:image=cv2.resize(image,(max(1,round(w*640/max(h,w))),max(1,round(h*640/max(h,w)))))
            out=VideoFrame.from_ndarray(redact(image),format='bgr24');out.pts=frame.pts;out.time_base=frame.time_base
            return out
        return await asyncio.to_thread(convert)
    def stop(self):
        self.source.stop();super().stop()
