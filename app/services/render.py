import asyncio
import subprocess
from pathlib import Path
from app.models import Plan


def srt_timestamp(seconds: float) -> str:
    ms=round(seconds*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


class Renderer:
    @staticmethod
    def subtitles(plan: Plan, path: Path):
        cursor=0.0; blocks=[]
        for i,s in enumerate(plan.scenes,1):
            end=cursor+s.duration_seconds
            blocks.append(f"{i}\n{srt_timestamp(cursor)} --> {srt_timestamp(end)}\n{s.narration}\n")
            cursor=end
        path.write_text("\n".join(blocks), encoding="utf-8"); return path

    async def render(self, clips: list[str], voice: str, srt: str, output: str, music: str=""):
        concat=Path(output).with_suffix(".txt")
        concat.write_text("\n".join(f"file '{Path(p).resolve()}'" for p in clips), encoding="utf-8")
        video=Path(output).with_name("video-concat.mp4")
        await self._run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c:v","libx264","-pix_fmt","yuv420p","-an",str(video)])
        inputs=["-i",str(video),"-i",voice]; filt=f"subtitles='{Path(srt).resolve()}':force_style='FontName=Arial,FontSize=18,Outline=2,Alignment=2,MarginV=48'"
        cmd=["ffmpeg","-y",*inputs,"-vf",filt,"-map","0:v","-map","1:a","-c:v","libx264","-c:a","aac","-b:a","192k","-shortest",output]
        if music:
            cmd=["ffmpeg","-y",*inputs,"-stream_loop","-1","-i",music,"-filter_complex",f"[1:a]volume=1[a];[2:a]volume=0.12[m];[a][m]amix=2:duration=first[mix]","-vf",filt,"-map","0:v","-map","[mix]","-c:v","libx264","-c:a","aac","-shortest",output]
        await self._run(cmd); return output

    async def _run(self, cmd):
        proc=await asyncio.create_subprocess_exec(*cmd, stdout=subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
        _,err=await proc.communicate()
        if proc.returncode: raise RuntimeError(err.decode(errors="replace")[-3000:])

