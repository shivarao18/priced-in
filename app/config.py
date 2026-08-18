import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = field(default_factory=lambda: os.environ.get("OPENAI_API_KEY", ""))
    model: str = field(default_factory=lambda: os.environ.get("OPENAI_MODEL", "gpt-4o-mini"))
    odds_api_key: str = field(default_factory=lambda: os.environ.get("ODDS_API_KEY", ""))
    log_dir: str = field(default_factory=lambda: os.environ.get("LOG_DIR", "logs"))
    eval_pass_threshold: float = field(
        default_factory=lambda: float(os.environ.get("EVAL_PASS_THRESHOLD", "0.85"))
    )
    max_agent_steps: int = 6
    # Slightly above 0 so the banter has life; all NUMBERS come from tools, so
    # temperature never touches the math.
    temperature: float = 0.4


settings = Settings()
