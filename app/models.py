from typing import Literal
from pydantic import BaseModel, Field, model_validator


class CreateVideoRequest(BaseModel):
    topic: str | None = None
    script: str | None = None
    style: str = "VOX Documentary"
    language: str = "vi-VN"
    orientation: Literal["HORIZONTAL", "VERTICAL"] = "HORIZONTAL"
    resolution: Literal["1080p"] = "1080p"
    use_vox_director: bool = False
    use_hyperframes: bool = False

    @model_validator(mode="after")
    def validate_source(self):
        if not (self.topic or self.script):
            raise ValueError("Cần cung cấp topic hoặc script")
        return self


class Scene(BaseModel):
    index: int
    title: str
    narration: str
    image_prompt: str
    video_prompt: str
    duration_seconds: float = Field(ge=3, le=30)
    entities: list[str] = []


class Plan(BaseModel):
    title: str
    script: str
    scenes: list[Scene]


class Job(BaseModel):
    id: str
    status: Literal["queued", "planning", "generating", "rendering", "completed", "failed"]
    progress: int = 0
    message: str = ""
    output_path: str | None = None

