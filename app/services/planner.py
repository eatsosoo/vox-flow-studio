import json
import httpx
from app.config import Settings
from app.models import CreateVideoRequest, Plan, Scene


SYSTEM = """Bạn là đạo diễn phim tài liệu VOX. Trả về JSON thuần gồm title, script, scenes.
Mỗi scene có index, title, narration, image_prompt, video_prompt, duration_seconds, entities.
Lời kể tiếng Việt, prompt hình/video bằng tiếng Anh, trung lập, có nhịp hook-context-turnaway.
Không bịa dữ kiện; nếu dữ kiện chưa chắc chắn hãy diễn đạt thận trọng. Không chèn chữ vào hình."""


class Planner:
    def __init__(self, cfg: Settings): self.cfg = cfg

    async def create(self, req: CreateVideoRequest) -> Plan:
        if self.cfg.llm_api_key:
            payload = {"model": self.cfg.llm_model, "response_format": {"type": "json_object"},
                       "messages": [{"role": "system", "content": SYSTEM},
                                    {"role": "user", "content": json.dumps(req.model_dump(), ensure_ascii=False)}]}
            async with httpx.AsyncClient(timeout=120) as client:
                r = await client.post(f"{self.cfg.llm_base_url.rstrip('/')}/chat/completions",
                                      headers={"Authorization": f"Bearer {self.cfg.llm_api_key}"}, json=payload)
                r.raise_for_status()
                return Plan.model_validate_json(r.json()["choices"][0]["message"]["content"])
        return self._demo(req)

    def _demo(self, req: CreateVideoRequest) -> Plan:
        topic = req.topic or "Nội dung do người dùng cung cấp"
        narr = [
            "Từ một tuổi thơ ở Hà Nội đến việc xây dựng một hệ sinh thái kinh doanh lớn, hành trình của Phạm Nhật Vượng gắn với nhiều bước ngoặt.",
            "Sau thời gian học tập ở nước ngoài, ông khởi nghiệp tại Ukraina trong lĩnh vực thực phẩm ăn liền và xây dựng thương hiệu Mivina.",
            "Thương vụ chuyển nhượng mảng thực phẩm tạo nguồn lực để ông tập trung đầu tư tại Việt Nam, trước hết ở du lịch và bất động sản.",
            "Vinpearl và Vincom dần trở thành nền tảng cho Vingroup, rồi tập đoàn mở rộng sang bán lẻ, y tế, giáo dục và nhiều lĩnh vực khác.",
            "Bước ngoặt lớn tiếp theo là VinFast: một tham vọng xây dựng thương hiệu ô tô Việt Nam và chuyển trọng tâm sang xe điện.",
            "Hành trình ấy cho thấy khả năng chuyển hướng rất nhanh, nhưng cũng đi cùng chi phí lớn, rủi ro cao và những câu hỏi về tính bền vững.",
            "Vì vậy, câu chuyện Phạm Nhật Vượng không chỉ là tiểu sử một doanh nhân, mà còn phản ánh khát vọng công nghiệp hóa của doanh nghiệp Việt Nam."
        ]
        visuals = [
            "Cinematic archival-style map transition from Hanoi to Eastern Europe, paper texture, editorial documentary graphics",
            "1990s Eastern European street and instant noodle production line, restrained colors, documentary realism",
            "Cargo routes flowing toward Vietnam, corporate transition visualized with clean red lines and newspaper collage",
            "Vietnam city skyline evolving with hospitality and commercial buildings, editorial infographic composition",
            "Modern electric vehicle factory in Vietnam, robotic assembly line, wide cinematic tracking shot",
            "Balanced split-screen of rapid expansion and financial pressure, abstract charts, sober documentary tone",
            "Vietnam industrial skyline at dawn, electric cars moving forward, thoughtful cinematic closing frame"
        ]
        scenes = [Scene(index=i+1, title=f"Chương {i+1}", narration=n, image_prompt=v,
                        video_prompt=f"0-3s: slow push-in. 3-6s: layered parallax. 6-8s: clean match cut. {v}. No readable text, no background music.",
                        duration_seconds=8, entities=[]) for i,(n,v) in enumerate(zip(narr, visuals))]
        return Plan(title=f"{topic} — hành trình và bước ngoặt", script="\n".join(narr), scenes=scenes)

