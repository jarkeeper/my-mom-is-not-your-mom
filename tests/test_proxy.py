"""The proxy against a fake upstream: cache, ledger, the model lock, the money stops and offline replay."""

import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from mymom import proxy as px

CONFIG = {
    "provider": "fake",
    "cap_usd": 1.0,
    "chat": {"model": "chat-1", "input_per_m": 1000.0, "output_per_m": 2000.0},
    "embedding": {"model": "embed-1", "input_per_m": 100.0},
}


class Upstream:
    def __init__(self):
        self.calls = 0
        self.models = []
        self.auth = []
        self.paths = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                return

            def do_POST(self):
                outer.calls += 1
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.models.append(body["model"])
                outer.paths.append(self.path)
                outer.auth.append(self.headers["Authorization"])
                if "input" in body:
                    data = json.dumps({"data": [{"embedding": [0.1, 0.2]}], "usage": {"prompt_tokens": 5}}).encode()
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                payload = {"choices": [{"message": {"content": f"echo {body['messages'][-1]['content']}"}}],
                           "usage": {"prompt_tokens": 100, "completion_tokens": 10}}
                data = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"


@pytest.fixture
def setup(tmp_path):
    up = Upstream()

    def make(step="s", estimate=1.0, namespace="main", offline=False):
        p = px.Proxy(CONFIG, {"UPSTREAM_BASE_URL": up.url, "UPSTREAM_API_KEY": "k"}, tmp_path / "cache",
                     px.Ledger(tmp_path / "ledger.csv"), step, estimate, namespace, offline)
        server = px.serve(p, 0)
        return p, f"http://127.0.0.1:{server.server_port}/v1"

    yield up, make, tmp_path
    up.server.shutdown()


def post(url, body):
    req = urllib.request.Request(url + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def chat(text, model="chat-1"):
    return {"model": model, "temperature": 0, "messages": [{"role": "user", "content": text}]}


def test_a_repeated_request_is_served_from_the_cache(setup):
    up, make, tmp = setup
    _, url = make()
    s1, r1 = post(url, chat("hi"))
    s2, r2 = post(url, chat("hi"))
    assert s1 == s2 == 200 and r1 == r2
    assert up.calls == 1
    rows = px.Ledger(tmp / "ledger.csv").rows()
    assert len(rows) == 1 and rows[0]["model"] == "chat-1" and rows[0]["input_tokens"] == "100"
    assert float(rows[0]["cost_usd"]) == pytest.approx(100 * 1000 / 1e6 + 10 * 2000 / 1e6)


def test_another_model_is_refused(setup):
    up, make, _ = setup
    _, url = make()
    status, payload = post(url, chat("hi", model="other"))
    assert status == 400 and "pinned" in payload["error"]["message"]
    assert up.calls == 0


def test_the_step_stops_at_one_and_a_half_times_its_estimate(setup):
    up, make, _ = setup
    _, url = make(estimate=0.15)  # each call costs 0.12: after two, 0.24 passes 0.225 and the third is refused
    assert post(url, chat("a"))[0] == 200
    assert post(url, chat("b"))[0] == 200
    status, payload = post(url, chat("c"))
    assert status == 402 and "1.5x" in payload["error"]["message"]
    assert up.calls == 2


def test_the_study_cap_stops_everything(setup):
    up, make, _ = setup
    _, url = make(step="one", estimate=100)
    for i in range(9):
        post(url, chat(f"x{i}"))  # 9 x 0.12 = 1.08, past the cap of 1.0
    _, url2 = make(step="two", estimate=100)
    status, payload = post(url2, chat("new"))
    assert status == 402 and "cap" in payload["error"]["message"]


def test_offline_replays_and_refuses_misses(setup):
    up, make, _ = setup
    _, url = make()
    post(url, chat("hi"))
    _, off = make(offline=True)
    assert post(off, chat("hi"))[0] == 200
    assert post(off, chat("new"))[0] == 503
    assert up.calls == 1


def test_namespaces_do_not_share_answers(setup):
    up, make, _ = setup
    _, url = make(namespace="main")
    post(url, chat("hi"))
    _, url2 = make(namespace="rep2")
    post(url2, chat("hi"))
    assert up.calls == 2


def test_each_model_goes_to_its_own_upstream_with_its_upstream_name(tmp_path):
    chat_up, embed_up = Upstream(), Upstream()
    config = dict(CONFIG, embedding={"model": "embed-1", "input_per_m": 100.0, "env": "OTHER",
                                     "provider": "other", "upstream_model": "vendor/embed-1"})
    env = {"UPSTREAM_BASE_URL": chat_up.url, "UPSTREAM_API_KEY": "k1",
           "OTHER_BASE_URL": embed_up.url, "OTHER_API_KEY": "k2"}
    ledger = px.Ledger(tmp_path / "ledger.csv")
    p = px.Proxy(config, env, tmp_path / "cache", ledger, "s", 1.0, "main", False)
    url = f"http://127.0.0.1:{px.serve(p, 0).server_port}/v1"
    assert post(url, chat("hi"))[0] == 200
    req = urllib.request.Request(url + "/embeddings", data=json.dumps({"model": "embed-1", "input": ["x"]}).encode(),
                                 method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        assert r.status == 200
    assert chat_up.models == ["chat-1"] and chat_up.auth == ["Bearer k1"]
    assert embed_up.models == ["vendor/embed-1"] and embed_up.auth == ["Bearer k2"]
    assert chat_up.paths == ["/v1/chat/completions"] and embed_up.paths == ["/v1/embeddings"]
    assert [r["provider"] for r in ledger.rows()] == ["fake", "other"]
    assert [r["model"] for r in ledger.rows()] == ["chat-1", "embed-1"]
