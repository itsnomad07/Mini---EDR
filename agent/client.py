import requests


def send_event(event):
    """Send one normalized telemetry event to the central collector."""
    try:
        response = requests.post(
            _server_url(),
            json=event,
            timeout=2,
        )
        response.raise_for_status()
        return True
    except requests.RequestException as exc:
        print(f"[WARN] Server unavailable: {exc}")
        return False


def _server_url():
    from .config import SERVER_URL
    return SERVER_URL
