"""
Serves a UCI chess engine (e.g. Patricia) over HTTP.

Usage:
    python patricia_server.py ./patricia 8000

Then:
    http://localhost:8000/move?fen=<url-encoded fen>
returns:
    {"move": "e2e4"}
"""
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

ENGINE_PATH = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("ENGINE_PATH", "./patricia")
PORT = int(os.environ.get("PORT", sys.argv[2] if len(sys.argv) > 2 else 8000))
MOVETIME_MS = 500  # raise for stronger play, lower for faster replies

engine = subprocess.Popen(
    [ENGINE_PATH],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
    bufsize=1,
)


def send(cmd):
    engine.stdin.write(cmd + "\n")
    engine.stdin.flush()


def wait_for(prefix):
    while True:
        line = engine.stdout.readline()
        if line == "":
            raise RuntimeError("Engine process exited")
        if line.startswith(prefix):
            return line


send("uci")
wait_for("uciok")
send("isready")
wait_for("readyok")


def best_move(fen):
    send("ucinewgame")
    send(f"position fen {fen}")
    send(f"go movetime {MOVETIME_MS}")
    return wait_for("bestmove").split()[1]


class Handler(BaseHTTPRequestHandler):
    def _reply(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/move":
            return self._reply(404, {"error": "use /move?fen=..."})
        fen = parse_qs(url.query).get("fen", [""])[0].strip()
        if not fen:
            return self._reply(400, {"error": "missing fen"})
        try:
            self._reply(200, {"move": best_move(fen)})
        except Exception as e:
            self._reply(500, {"error": str(e)})


if __name__ == "__main__":
    print(f"Listening on http://localhost:{PORT}/move?fen=...")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
