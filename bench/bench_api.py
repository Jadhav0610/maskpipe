"""API latency benchmark: starts the service locally, sends sequential requests over one
keep-alive connection, and reports p50 / p95 / p99. Writes bench/api_latency.md.

    python bench/bench_api.py              # 300 requests per scenario
    python bench/bench_api.py --n 1000
"""
import http.client
import json
import socket
import subprocess
import sys
import time

N = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 300

LINE = ("2026-12-07 10:14:22 INFO kyc pan=ABCPE1234F mobile=98450 12345 "
        "Dear Anitha Krishnamurthy, parcel to Flat 302, Sai Krupa Apartments, Kothrud, Pune 411038")
SCENARIOS = [
    ("/scan, logs profile, ~170 chars", "/scan", {"text": LINE, "profile": "logs"}),
    ("/redact, logs profile, ~170 chars", "/redact", {"text": LINE, "profile": "logs"}),
    ("/scan, logs profile, ~2 KB", "/scan", {"text": (LINE + "\n") * 12, "profile": "logs"}),
    ("/redact, llm_prompt profile (spaCy if installed), ~170 chars", "/redact",
     {"text": LINE, "profile": "llm_prompt"}),
]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pct(sorted_ms, q):
    return sorted_ms[min(len(sorted_ms) - 1, int(q * len(sorted_ms)))]


port = free_port()
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "maskpipe.api:app", "--port", str(port),
                           "--log-level", "warning"], stdout=subprocess.DEVNULL)
try:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    for _ in range(100):                                  # wait for startup
        try:
            conn.request("GET", "/health")
            conn.getresponse().read()
            break
        except OSError:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
            time.sleep(0.2)
    rows = ["| Scenario | Requests | p50 (ms) | p95 (ms) | p99 (ms) |", "|---|---|---|---|---|"]
    for name, path, payload in SCENARIOS:
        body = json.dumps(payload).encode()
        headers = {"content-type": "application/json"}
        for _ in range(20):                               # warm up
            conn.request("POST", path, body, headers)
            conn.getresponse().read()
        times = []
        for _ in range(N):
            t0 = time.perf_counter()
            conn.request("POST", path, body, headers)
            resp = conn.getresponse()
            resp.read()
            times.append((time.perf_counter() - t0) * 1000)
            assert resp.status == 200, resp.status
        times.sort()
        rows.append(f"| {name} | {N} | {pct(times, .50):.1f} | {pct(times, .95):.1f} | {pct(times, .99):.1f} |")
finally:
    server.terminate()
    server.wait(timeout=10)

text = "\n".join(rows)
print(text)
with open("bench/api_latency.md", "w", encoding="utf-8") as f:
    f.write(text + "\n")