
import os
import time
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

import yaml


CONFIG_FILE = os.getenv("CONFIG_FILE", "sites.yaml")
INTERVAL = int(os.getenv("INTERVAL", "15"))
TIMEOUT = 3

# Stores the latest result for each website.
state = {}
state_lock = threading.Lock()


def load_sites():
    """Read the website list from the YAML file."""
    try:
        with open(CONFIG_FILE, "r") as file:
            config = yaml.safe_load(file) or {}

        return config.get("sites", [])

    except Exception as error:
        print(f"Could not read configuration: {error}")
        return []


def check_url(url):
    """Return (ok, seconds) for a URL."""
    start = time.monotonic()

    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "status-board"}
        )

        with urllib.request.urlopen(
            request, timeout=TIMEOUT
        ) as response:
            ok = 200 <= response.status < 400

        return ok, round(time.monotonic() - start, 3)

    except Exception:
        return False, round(time.monotonic() - start, 3)


def poll_sites():
    """Continuously check configured websites."""
    while True:
        sites = load_sites()

        for site in sites:
            name = site["name"]
            url = site["url"]

            ok, seconds = check_url(url)

            with state_lock:
                state[name] = {
                    "url": url,
                    "up": ok,
                    "seconds": seconds
                }

        time.sleep(INTERVAL)


def get_metrics():
    """Return metrics in Prometheus text format."""
    lines = []

    with state_lock:
        for name, result in state.items():
            value = 1 if result["up"] else 0

            lines.append(
                f'website_up{{name="{name}"}} {value}'
            )

            lines.append(
                f'website_response_seconds{{name="{name}"}} '
                f'{result["seconds"]}'
            )

    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):

        if self.path == "/healthz":
            body = b"ok\n"
            content_type = "text/plain"

        elif self.path == "/metrics":
            body = get_metrics().encode()
            content_type = "text/plain; version=0.0.4"

        elif self.path == "/":
            with state_lock:
                rows = [
                    f"<tr><td>{name}</td>"
                    f"<td>{'UP' if result['up'] else 'DOWN'}</td>"
                    f"<td>{result['seconds']}s</td></tr>"
                    for name, result in state.items()
                ]

            html = (
                "<html><body>"
                "<h1>Status Board</h1>"
                "<table border='1'>"
                "<tr><th>Website</th>"
                "<th>Status</th><th>Response Time</th></tr>"
                + "".join(rows)
                + "</table></body></html>"
            )

            body = html.encode()
            content_type = "text/html"

        else:
            self.send_error(404)
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    # Start background polling thread.
    thread = threading.Thread(
        target=poll_sites,
        daemon=True
    )
    thread.start()

    # Start HTTP server.
    server = HTTPServer(("0.0.0.0", 8000), Handler)

    print("Status-board listening on port 8000")

    server.serve_forever()


if __name__ == "__main__":
    main()
