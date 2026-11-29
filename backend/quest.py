"""Fresh native metadata is context, never a substitute for received camera video."""
import time
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, model_validator


DepthStatus = Literal['approximate_current_depth', 'invalid_or_unaligned',
    'camera_moved_since_capture', 'depth_not_ready', 'depth_unsupported',
    'depth_center_unavailable', 'depth_discontinuous', 'depth_outside_range',
    'depth_low_confidence', 'depth_outside_frustum', 'depth_occluded',
    'depth_no_hit', 'depth_reprojection_inconsistent']


class NativeObject(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    box: list[float] = Field(min_length=4, max_length=4)
    distance_m: float | None = Field(default=None, ge=.15, le=8, allow_inf_nan=False)
    distance_status: DepthStatus
    source: Literal['quest_yolov9t']='quest_yolov9t'
    depth_normal_confidence:float|None=Field(default=None,ge=0,le=1,allow_inf_nan=False)
    depth_association:Literal['capture_ray_current_depth','current_view_reprojection_verified']|None=None

    @model_validator(mode='after')
    def coordinates(self):
        x1, y1, x2, y2 = self.box
        if not (0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
            raise ValueError('Normalized top-left box required')
        if (self.distance_m is not None) != (self.distance_status == 'approximate_current_depth'):
            raise ValueError('Distance and status disagree')
        if self.distance_m is not None and self.depth_normal_confidence is not None and self.depth_normal_confidence<.5:
            raise ValueError('Surface normal confidence insufficient')
        return self


class NativeSurface(BaseModel):
    distance_m: float | None = Field(default=None, ge=.2, le=4, allow_inf_nan=False)
    distance_status: DepthStatus | Literal['stale_camera_pose']
    measured_at: datetime
    camera_timestamp: datetime | None = None
    source: Literal['meta_environment_raycast']
    valid_samples: int = Field(ge=0, le=5)

    @model_validator(mode='after')
    def measurement(self):
        if (self.distance_m is not None) != (self.distance_status == 'approximate_current_depth'):
            raise ValueError('Surface distance and status disagree')
        if self.measured_at.tzinfo is None or self.camera_timestamp is not None and self.camera_timestamp.tzinfo is None:
            raise ValueError('Timezone-aware surface timestamps required')
        if self.distance_m is not None and (self.valid_samples != 5 or self.camera_timestamp is None
                or abs((self.measured_at - self.camera_timestamp).total_seconds()) > .15
                or abs((datetime.now(timezone.utc) - self.measured_at).total_seconds()) > 5):
            raise ValueError('Surface distance lacks fresh corroborating samples')
        return self


class NativeBatch(BaseModel):
    sequence: int = Field(ge=1)
    camera_timestamp: datetime
    age_ms: float = Field(ge=0, le=350, allow_inf_nan=False)
    inference_ms: float = Field(ge=0, le=350, allow_inf_nan=False)
    eye: Literal['left']
    objects: list[NativeObject] = Field(max_length=30)
    surface_ahead: NativeSurface | None = None

    @model_validator(mode='after')
    def timestamp(self):
        if self.camera_timestamp.tzinfo is None:
            raise ValueError('Timezone-aware camera timestamp required')
        if abs((datetime.now(timezone.utc)-self.camera_timestamp).total_seconds()) > 5:
            raise ValueError('Camera clock skew or stale frame exceeds five seconds')
        return self


class NativeContext:
    def __init__(self):
        self.batch = None
        self.received = 0

    def update(self, batch):
        if self.batch is not None and batch.sequence<=self.batch['sequence']:return False
        self.batch = batch.model_dump(mode='json')
        self.received = time.monotonic()
        return True

    def current(self):
        if self.batch is None or time.monotonic() - self.received > .5:
            return None
        return self.batch


class CaptureTelemetry(BaseModel):
    frame_count:int=Field(ge=0)
    capture_fps:float=Field(ge=0,le=120,allow_inf_nan=False)
    camera_ready:bool
    latest_capture_utc:datetime|None=None
    completed_inferences:int=Field(default=0,ge=0)

    @model_validator(mode='after')
    def capture_time(self):
        if self.latest_capture_utc is not None and self.latest_capture_utc.tzinfo is None:raise ValueError('Timezone-aware timestamp required')
        return self
