from typing import Literal

from pydantic import BaseModel, Field


class Offer(BaseModel):
    sdp: str = Field(max_length=100000)
    type: Literal["offer"]
    role: Literal["publish", "view"]
    platform: Literal["quest", "android", "web"] = "web"
    rotation: Literal[0, 90, 180, 270] = 0
    mirrored: bool = False
    device_name: str = Field(default="Default camera", min_length=1, max_length=80)
