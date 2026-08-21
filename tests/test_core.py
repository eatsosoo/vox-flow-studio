from app.models import CreateVideoRequest
from app.services.planner import Planner
from app.services.render import srt_timestamp
from app.config import Settings

def test_requires_source():
    try: CreateVideoRequest()
    except ValueError: return
    assert False

def test_timestamp(): assert srt_timestamp(3661.234)=="01:01:01,234"

def test_demo_plan():
    plan=Planner(Settings())._demo(CreateVideoRequest(topic="Kể về cuộc đời của Phạm Nhật Vượng"))
    assert len(plan.scenes)==7 and plan.scenes[0].narration

