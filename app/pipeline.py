import asyncio, json, uuid
from pathlib import Path
from app.config import settings
from app.models import CreateVideoRequest, Job
from app.services.planner import Planner
from app.services.flowkit import FlowKitClient
from app.services.vbee import VbeeClient
from app.services.render import Renderer

JOBS: dict[str, Job] = {}

async def run(job_id: str, req: CreateVideoRequest):
    job=JOBS[job_id]; directory=settings.output_dir/job_id; directory.mkdir(parents=True, exist_ok=True)
    try:
        job.status="planning"; job.progress=10; plan=await Planner(settings).create(req)
        (directory/"plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
        Renderer.subtitles(plan, directory/"subtitles.srt")
        if settings.dry_run:
            job.status="completed"; job.progress=100; job.message="Dry-run: đã tạo plan và subtitle"; job.output_path=str(directory/"plan.json"); return
        job.status="generating"; job.progress=25
        clips=await FlowKitClient(settings).generate(plan, req.orientation, directory)
        voice=await VbeeClient(settings).synthesize(plan.script, directory/"voice.mp3")
        job.status="rendering"; job.progress=85
        output=directory/"final-1080p.mp4"
        await Renderer().render(clips, voice, str(directory/"subtitles.srt"), str(output), settings.music_path)
        job.status="completed"; job.progress=100; job.output_path=str(output)
    except Exception as e:
        job.status="failed"; job.message=str(e)

def create_job(req):
    jid=str(uuid.uuid4()); JOBS[jid]=Job(id=jid,status="queued"); asyncio.create_task(run(jid,req)); return JOBS[jid]

