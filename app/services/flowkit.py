import asyncio
import httpx
from app.config import Settings
from app.models import Plan


class FlowKitClient:
    def __init__(self, cfg: Settings):
        self.cfg = cfg
        self.client = httpx.AsyncClient(base_url=cfg.flowkit_base_url, timeout=60)

    async def health(self):
        r = await self.client.get("/health"); r.raise_for_status(); return r.json()

    async def generate(self, plan: Plan, orientation: str, job_dir) -> list[str]:
        project = (await self._post("/api/projects", {"name": plan.title, "story": plan.script, "characters": []}))
        pid = project.get("id") or project.get("project_id")
        video = await self._post("/api/videos", {"project_id": pid, "title": plan.title})
        vid = video.get("id") or video.get("video_id")
        scene_ids, parent = [], None
        for s in plan.scenes:
            body = {"video_id": vid, "display_order": s.index-1, "prompt": s.image_prompt,
                    "video_prompt": s.video_prompt, "character_names": s.entities,
                    "chain_type": "ROOT" if parent is None else "CONTINUATION"}
            if parent: body["parent_scene_id"] = parent
            created = await self._post("/api/scenes", body)
            parent = created.get("id") or created.get("scene_id"); scene_ids.append(parent)
        for sid in scene_ids:
            await self._request_and_wait({"type": "GENERATE_IMAGE", "scene_id": sid, "project_id": pid, "video_id": vid, "orientation": orientation})
            await self._request_and_wait({"type": "GENERATE_VIDEO", "scene_id": sid, "project_id": pid, "video_id": vid, "orientation": orientation})
        rows = await self.client.get("/api/scenes", params={"video_id": vid}); rows.raise_for_status()
        items = rows.json(); items = items.get("items", items)
        urls = [x.get("video_url") or x.get("output_url") for x in items]
        return await self._download([u for u in urls if u], job_dir)

    async def _post(self, path, body):
        r = await self.client.post(path, json=body); r.raise_for_status(); return r.json()

    async def _request_and_wait(self, body):
        data = await self._post("/api/requests", body); rid = data.get("id") or data.get("request_id")
        deadline = asyncio.get_running_loop().time() + self.cfg.flowkit_timeout_seconds
        while asyncio.get_running_loop().time() < deadline:
            r = await self.client.get(f"/api/requests/{rid}"); r.raise_for_status(); state = r.json()
            if state.get("status") == "COMPLETED": return state
            if state.get("status") in {"FAILED", "CANCELLED"}: raise RuntimeError(str(state))
            await asyncio.sleep(5)
        raise TimeoutError(f"FlowKit request {rid} quá thời gian")

    async def _download(self, urls, directory):
        paths=[]
        for i,url in enumerate(urls):
            r=await self.client.get(url); r.raise_for_status(); p=directory/f"scene-{i+1:03}.mp4"; p.write_bytes(r.content); paths.append(str(p))
        return paths

