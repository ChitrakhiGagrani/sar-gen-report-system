"""Local-only, dependency-free API for synthetic evidence revision."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import argparse
import json
from engine import summarize
from fixtures import cases
from evaluate import evaluate
from llm import availability, llm_draft, ProviderError

MAX_BODY = 128 * 1024
ROOT = Path(__file__).resolve().parent

class Handler(BaseHTTPRequestHandler):
    def send_content(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def reply(self, status, body):
        self.send_content(status, json.dumps(body, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/health":
            return self.reply(200, {"status": "ok", "scope": "synthetic research only"})
        if url.path in {"/", "/index.html"}:
            return self.send_content(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/favicon.ico":
            return self.send_content(204, b"", "image/x-icon")
        if url.path == "/api/cases":
            return self.reply(200, {"cases": [{"case_id": t["initial"]["case_id"], "revision": t["kind"]} for t in cases()]})
        if url.path == "/api/sample":
            case_id = parse_qs(url.query).get("case", ["DEMO-01"])[0]
            task = next((t for t in cases() if t["initial"]["case_id"] == case_id), None)
            if task is None:
                return self.reply(404, {"error": "Unknown synthetic case"})
            return self.reply(200, {"initial": task["initial"], "final": task["final"], "revision": task["kind"]})
        if url.path == "/api/llm-status":
            return self.reply(200, availability())
        if url.path == "/api/evaluate":
            return self.reply(200, evaluate())
        return self.reply(404, {"error": "Not found"})

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in {"/api/draft", "/api/llm-draft"}:
            return self.reply(404, {"error": "Not found"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 1 <= n <= MAX_BODY:
                raise ValueError("Invalid body size")
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Expected application/json")
            body = json.loads(self.rfile.read(n))
            self.reply(200, llm_draft(body) if path == "/api/llm-draft" else summarize(body))
        except ProviderError as exc:
            self.reply(502, {"error": str(exc)})
        except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
            self.reply(400, {"error": str(exc)})

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"SAR-GEN local demo: http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Server stopped.")
