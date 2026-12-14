"""Giao diện web test cho Helpdesk Agent (chỉ dùng stdlib, không thêm dependency).

Chạy:   .\\.venv\\Scripts\\python ui.py [port]     (mặc định 8787)
Mở:     http://localhost:8787
API:    GET  /        -> giao diện
        GET  /info    -> model, ngân sách, danh sách tool
        POST /ask     -> {"query": "..."} chạy run_agent, trả JSON đầy đủ
"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from agent import MAX_REPEATS, MAX_STEPS, run_agent
from common import llm
from tools import TOOLS

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "helpdesk.json").read_text(encoding="utf-8"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self._send(200, (ROOT / "ui" / "index.html").read_bytes(),
                       "text/html; charset=utf-8")
        elif path == "/info":
            self._send(200, json.dumps({
                "model": llm.MODEL,
                "max_steps": MAX_STEPS,
                "max_repeats": MAX_REPEATS,
                "tools": [t["function"]["name"] for t in TOOLS],
                "orders": len(DATA["orders"]),
                "products": len(DATA["inventory"]),
            }, ensure_ascii=False))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if urlparse(self.path).path != "/ask":
            self._send(404, json.dumps({"error": "not found"}))
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            query = json.loads(self.rfile.read(length) or b"{}").get("query", "").strip()
            if not query:
                self._send(400, json.dumps({"error": "query trống"}, ensure_ascii=False))
                return
            t0 = time.time()
            r = run_agent(query)
            self._send(200, json.dumps({
                "query": r.query,
                "intent": r.intent.model_dump(),
                "answer": r.answer,
                "handoff": r.handoff,
                "stop_reason": r.stop_reason,
                "steps": r.steps,
                "trace": r.trace,
                "elapsed_ms": int((time.time() - t0) * 1000),
            }, ensure_ascii=False))
        except Exception as e:  # báo lỗi về UI thay vì chết
            self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False))

    def log_message(self, format, *args):  # im lặng log, tránh ồn terminal
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8787))
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"TechZone Helpdesk UI: http://localhost:{port}  (Ctrl+C để dừng)")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
