from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    flowkit_base_url: str = "http://127.0.0.1:8100"
    flowkit_timeout_seconds: int = 900
    flowkit_model_key: str = ""
    vbee_base_url: str = "https://vbee.vn/api/v1"
    vbee_app_id: str = ""
    vbee_api_key: str = ""
    vbee_voice_code: str = ""
    vbee_callback_url: str = ""
    vbee_timeout_seconds: int = 360
    vbee_poll_interval_seconds: float = 2.0
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4.1-mini"
    output_dir: Path = Path("data/outputs")
    music_path: str = ""
    dry_run: bool = True


settings = Settings()
