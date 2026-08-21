from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from app.models import CreateVideoRequest, Job
from app.pipeline import JOBS, create_job

app=FastAPI(title="Vox Flow Studio", version="1.0.0")

@app.get("/health")
async def health(): return {"status":"ok"}

@app.post("/api/videos", response_model=Job, status_code=202)
async def create_video(request: CreateVideoRequest): return create_job(request)

@app.get("/api/jobs/{job_id}", response_model=Job)
async def get_job(job_id: str):
    if job_id not in JOBS: raise HTTPException(404,"Không tìm thấy job")
    return JOBS[job_id]

@app.get("/api/jobs/{job_id}/download")
async def download(job_id: str):
    job=JOBS.get(job_id)
    if not job or job.status!="completed" or not job.output_path: raise HTTPException(409,"Video chưa sẵn sàng")
    return FileResponse(job.output_path)

