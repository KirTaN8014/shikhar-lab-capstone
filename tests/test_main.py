
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "app")
)

import main


def test_metrics_for_up_and_down_sites():

    with main.state_lock:
        main.state.clear()

        main.state["Google"] = {
            "url": "https://google.com",
            "up": True,
            "seconds": 0.12
        }

        main.state["Example"] = {
            "url": "https://example.com",
            "up": False,
            "seconds": 3.0
        }

    metrics = main.get_metrics()

    assert 'website_up{name="Google"} 1' in metrics
    assert 'website_up{name="Example"} 0' in metrics


def test_unreachable_url_returns_false(monkeypatch):

    def fake_urlopen(*args, **kwargs):
        raise OSError("Connection refused")

    monkeypatch.setattr(
        main.urllib.request,
        "urlopen",
        fake_urlopen
    )

    ok, seconds = main.check_url(
        "http://127.0.0.1:9999"
    )

    assert ok is False
    assert seconds >= 0
