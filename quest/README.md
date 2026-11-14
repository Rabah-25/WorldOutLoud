# Quest integration status

This folder is an integration component, **not a built Quest application**.
There is no Unity editor, Android SDK or connected headset available in this workspace.
Camera capture, on-device inference, aligned depth, headset voice and Quest WebRTC
must not be reported as tested or complete.

Start from Meta's official project, not a screenshot of the rendered headset view:
https://github.com/oculus-samples/Unity-PassthroughCameraApiSamples

Verified upstream README on 2026-11-14: Unity 6000.0.38f1+, MRUK 81+,
Inference Engine 2.2.1, Quest 3/3S Horizon OS 74+, HEADSET_CAMERA permission.
Use the upstream checked-out package manifest as the actual compatibility authority.
Clone with Git LFS and record its commit before importing. Do not redistribute
SDK/model assets without respecting their individual upstream licenses.

1. Build CameraViewer unmodified, grant camera permission, record device and OS.
2. Import WorldOutLoudFramePublisher.cs. Call SetCameraTexture with the actual
   PassthroughCameraAccess camera texture after startup; this binding depends on
   the pinned MRUK version. Never use screen capture as camera evidence.
3. Connect a consent toggle and session-secret input to the component's setters.
   Use a trusted HTTPS backend URL; never bypass certificate validation.
4. Confirm real frames arrive in /api/observations. This path is snapshots only.
5. Validate upstream MultiObjectDetection with its supplied pretrained YOLO model.
   Record model name/hash and inference timings. Do not call the upstream model
   YOLOv9 until its actual metadata proves that architecture.
6. Use upstream CameraToWorld / MultiObjectDetection depth raycasting with scene
   permission. Align camera timestamp, intrinsics, eye and pose. Sample multiple
   pixels within the object box, reject unavailable/discontinuous depth, and report
   median valid range with uncertainty. Never derive distance from box size.
7. Add Unity WebRTC video-track publishing using the same /api/rtc contract as web.
   Keep camera capture, video transport and inference rates independent. This is
   outstanding; the working phone browser transport is not Quest transport proof.
8. Add Quest microphone STT and speaker playback in EN/FR; measure interruptions,
   echo and latency on-device. Browser speech is not headset speech proof.

Distances in server results remain null until measured aligned depth is integrated.
Quest 3S must not be described as having Quest 3's dedicated depth sensor.
