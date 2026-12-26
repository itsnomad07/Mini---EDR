import os
from pathlib import Path

SERVER_URL = os.getenv("MINIEDR_SERVER_URL", "http://127.0.0.1:8000/events")
SCAN_INTERVAL = float(os.getenv("MINIEDR_PROCESS_INTERVAL", "1.0"))
NETWORK_INTERVAL = float(os.getenv("MINIEDR_NETWORK_INTERVAL", "2.0"))
MONITORED_PATH = Path(
    os.getenv("MINIEDR_MONITORED_PATH", str(Path.home() / "MiniEDR_Test"))
)
