from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(dotenv_path: str = ".env") -> None:
    path = Path(dotenv_path)
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class Settings:
    orthanc_base_url: str
    orthanc_username: str
    orthanc_password: str
    orthanc_timeout_seconds: int


def get_settings() -> Settings:
    load_dotenv()
    return Settings(
        orthanc_base_url=os.getenv("ORTHANC_BASE_URL", "http://127.0.0.1:8042").rstrip("/"),
        orthanc_username=os.getenv("ORTHANC_USERNAME", ""),
        orthanc_password=os.getenv("ORTHANC_PASSWORD", ""),
        orthanc_timeout_seconds=int(os.getenv("ORTHANC_TIMEOUT_SECONDS", "30")),
    )
