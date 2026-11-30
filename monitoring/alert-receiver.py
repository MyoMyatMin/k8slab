"""Local Alertmanager webhook sink. Log only selected notification fields."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Receiver(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        self.send_response(200 if self.path == "/health" else 404)
        self.end_headers()

    def do_POST(self):
        routes = {"/warning": "lab-warning", "/critical": "lab-critical"}
        expected = routes.get(self.path)
        if expected is None:
            self.send_error(404)
            return

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                self.send_error(413)
                return
            payload = json.loads(self.rfile.read(size))
            if payload["receiver"] != expected:
                raise ValueError("unexpected receiver")
            alerts = [
                {
                    "alert": item["labels"]["alertname"],
                    "severity": item["labels"]["severity"],
                    "service": item["labels"]["service"],
                    "namespace": item["labels"]["namespace"],
                    "state": item["status"],
                    "summary": item["annotations"]["summary"],
                    "runbook": item["annotations"]["runbook_url"],
                }
                for item in payload["alerts"]
            ]
        except (KeyError, ValueError, TypeError, TimeoutError):
            self.send_error(400)
            return

        print(json.dumps({
            "receiver": expected,
            "state": payload.get("status"),
            "alerts": alerts,
        }), flush=True)
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Receiver).serve_forever()
