"""A local OpenAI-compatible proxy that every model call goes through, including the calls systems make inside.

    uv run python -I -m mymom.proxy --step pilot --estimate 2.50 [--namespace main] [--offline] [--port 8765]

- **Cache**: a response is stored under the sha256 of (namespace, path, request body) in `cache/<namespace>/`, and
  a repeated request is answered from it with no call. `--offline` answers only from the cache (replay mode).
- **Ledger**: every paid call appends a row to `ledger.csv` (date, provider, model, tokens, cost, step, namespace).
- **Money**: a call is refused (HTTP 402) when the step's spend has reached 1.5 times its estimate or the study's
  total has reached the cap in `config/models.json`.
- **One model**: a request naming any model other than the pinned chat or embedding model is refused (HTTP 400),
  so no system can quietly use another model.

The upstream base URL and key come from `.env` (`UPSTREAM_BASE_URL`, `UPSTREAM_API_KEY`, or another prefix a model
names with `env`, such as `OPENROUTER_`), which git ignores; the
key is never written anywhere else. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
LEDGER_FIELDS = ["date", "provider", "model", "input_tokens", "output_tokens", "cost_usd", "step", "namespace", "key"]
STEP_FACTOR = 1.5


def read_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def request_key(namespace: str, path: str, body: dict[str, Any]) -> str:
    canonical = json.dumps({"ns": namespace, "path": path, "body": body}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def usage_tokens(response: dict[str, Any]) -> tuple[int, int]:
    u = response.get("usage") or {}
    inp = u.get("prompt_tokens", u.get("input_tokens", 0)) or 0
    out = u.get("completion_tokens", u.get("output_tokens", 0)) or 0
    return int(inp), int(out)


class Ledger:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()

    def rows(self) -> list[dict[str, str]]:
        if not self.path.exists():
            return []
        with open(self.path, newline="") as f:
            return list(csv.DictReader(f))

    def spent(self, step: str | None = None) -> float:
        return sum(float(r["cost_usd"]) for r in self.rows() if step is None or r["step"] == step)

    def append(self, row: dict[str, Any]) -> None:
        with self.lock:
            new = not self.path.exists()
            with open(self.path, "a", newline="") as f:
                w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
                if new:
                    w.writeheader()
                w.writerow(row)


class Proxy:
    def __init__(self, config: dict[str, Any], env: dict[str, str], cache: Path, ledger: Ledger, step: str,
                 estimate: float, namespace: str, offline: bool):
        self.config = config
        self.env = env
        self.cache = cache
        self.ledger = ledger
        self.step = step
        self.estimate = estimate
        self.namespace = namespace
        self.offline = offline
        self.lock = threading.Lock()
        self.models = {config["chat"]["model"]: config["chat"], config["embedding"]["model"]: config["embedding"]}
        self.hits = 0
        self.misses = 0

    def cost(self, model: str, inp: int, out: int) -> float:
        price = self.models[model]
        return inp * price["input_per_m"] / 1e6 + out * price.get("output_per_m", 0.0) / 1e6

    def handle(self, path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        model = body.get("model")
        if model not in self.models:
            return 400, {"error": {"message": f"model {model!r} is not the pinned model", "type": "proxy"}}
        key = request_key(self.namespace, path, body)
        file = self.cache / self.namespace / key[:2] / f"{key}.json"
        if file.exists():
            self.hits += 1
            return 200, json.loads(file.read_text())["response"]
        self.misses += 1
        if self.offline:
            return 503, {"error": {"message": "offline: not in cache", "type": "proxy"}}
        with self.lock:
            step_spent = self.ledger.spent(self.step)
            total = self.ledger.spent()
        if step_spent >= STEP_FACTOR * self.estimate:
            return 402, {"error": {"message": f"step {self.step} reached 1.5x its estimate", "type": "proxy"}}
        if total >= self.config["cap_usd"]:
            return 402, {"error": {"message": "the study's cap is reached", "type": "proxy"}}
        status, response = self.forward(path, body)
        if status != 200:
            return status, response
        inp, out = usage_tokens(response)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({"path": path, "request": body, "response": response}, sort_keys=True))
        self.ledger.append({
            "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "provider": self.models[model].get("provider", self.config["provider"]), "model": model, "input_tokens": inp, "output_tokens": out,
            "cost_usd": f"{self.cost(model, inp, out):.8f}", "step": self.step, "namespace": self.namespace,
            "key": key[:16],
        })
        return 200, response

    def upstream(self, model: str) -> str:
        """The `.env` prefix of a model's upstream: `UPSTREAM` unless its config names another (`env`)."""
        return self.models[model].get("env", "UPSTREAM")

    def forward(self, path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        entry = self.models[body["model"]]
        prefix = self.upstream(body["model"])
        base = self.env[f"{prefix}_BASE_URL"].rstrip("/")
        sent = dict(body, model=entry.get("upstream_model", body["model"]))
        req = urllib.request.Request(
            base + path.removeprefix("/v1"), data=json.dumps(sent).encode(), method="POST",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.env[f'{prefix}_API_KEY']}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read())
            except Exception:
                return e.code, {"error": {"message": f"upstream HTTP {e.code}", "type": "upstream"}}
        except Exception as e:  # network trouble: never cached, never billed
            return 502, {"error": {"message": f"upstream unreachable: {type(e).__name__}", "type": "upstream"}}


def make_handler(proxy: Proxy) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:  # quiet
            return

        def _send(self, status: int, payload: dict[str, Any]) -> None:
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.path.rstrip("/").endswith("/models"):
                self._send(200, {"object": "list", "data": [{"id": m, "object": "model"} for m in proxy.models]})
            else:
                self._send(404, {"error": {"message": "not found"}})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self._send(400, {"error": {"message": "bad json"}})
                return
            if body.get("stream"):
                self._send(400, {"error": {"message": "streaming is not supported by the proxy", "type": "proxy"}})
                return
            path = self.path if self.path.startswith("/v1") else "/v1" + self.path
            status, payload = proxy.handle(path, body)
            self._send(status, payload)

    return Handler


def load_config() -> dict[str, Any]:
    return json.loads((ROOT / "config" / "models.json").read_text())


def serve(proxy: Proxy, port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(proxy))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="mymom.proxy")
    p.add_argument("--step", required=True)
    p.add_argument("--estimate", type=float, required=True, help="the step's estimate in dollars")
    p.add_argument("--namespace", default="main")
    p.add_argument("--offline", action="store_true")
    p.add_argument("--port", type=int, default=8765)
    a = p.parse_args(argv)
    if not a.offline and not load_config().get("approved"):
        print("config/models.json is not approved by the owner: only --offline may run", file=sys.stderr)
        return 2
    env = read_env(ROOT / ".env")
    config = load_config()
    prefixes = {m.get("env", "UPSTREAM") for m in (config["chat"], config["embedding"])}
    env.update({k: v for k, v in os.environ.items() if any(k.startswith(f"{p}_") for p in prefixes)})
    missing = [f"{p}_{n}" for p in sorted(prefixes) for n in ("BASE_URL", "API_KEY") if not env.get(f"{p}_{n}")]
    if not a.offline and missing:
        print(f"proxy: {', '.join(missing)} must be set in .env", file=sys.stderr)
        return 1
    proxy = Proxy(load_config(), env, ROOT / "cache", Ledger(ROOT / "ledger.csv"), a.step, a.estimate,
                  a.namespace, a.offline)
    server = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(proxy))
    print(f"proxy: serving on 127.0.0.1:{a.port}, step {a.step}, namespace {a.namespace}, "
          f"{'offline' if a.offline else 'online'}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
