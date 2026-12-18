#!/usr/bin/env python3
"""Measure bounded-queue backpressure for persistent Julia trace workers."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "examples/canonical_trace_scenario.json"
WORKER = ROOT / "scripts/julia_persistent_trace_worker.jl"


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * p / 100
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def rss_bytes(pid: int) -> int:
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except (FileNotFoundError, ProcessLookupError):
        pass
    return 0


def start_worker(julia: str) -> subprocess.Popen[str]:
    proc = subprocess.Popen(
        [julia, "--startup-file=no", "--project=.", str(WORKER)],
        cwd=ROOT,
        env={**os.environ, "CSP_SCENARIO": str(SCENARIO)},
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1,
    )
    ready = proc.stdout.readline().strip() if proc.stdout else ""
    if ready != "READY":
        detail = proc.stderr.read() if proc.stderr else ""
        proc.kill()
        raise RuntimeError(f"worker startup failed: {ready!r} {detail}")
    return proc


def execute(proc: subprocess.Popen[str]) -> float:
    if not proc.stdin or not proc.stdout:
        raise RuntimeError("worker pipes unavailable")
    started = time.perf_counter()
    proc.stdin.write("RUN\n")
    proc.stdin.flush()
    response = proc.stdout.readline().strip()
    elapsed = time.perf_counter() - started
    if response != "10":
        raise RuntimeError(f"unexpected worker response: {response!r}")
    return elapsed


def run_case(julia: str, workers_count: int, arrival_rate: int, duration_s: float, queue_size: int) -> dict[str, Any]:
    workers = [start_worker(julia) for _ in range(workers_count)]
    for proc in workers:
        execute(proc)  # warmup outside the measured interval
    work: queue.Queue[object] = queue.Queue(maxsize=queue_size)
    latencies: list[float] = []
    errors = 0
    dropped = 0
    accepted = 0
    queue_peak = 0
    lock = threading.Lock()
    stop_sampling = threading.Event()
    rss_peak = {proc.pid: rss_bytes(proc.pid) for proc in workers}

    def sample() -> None:
        nonlocal queue_peak
        while not stop_sampling.is_set():
            with lock:
                queue_peak = max(queue_peak, work.qsize())
            for proc in workers:
                rss_peak[proc.pid] = max(rss_peak.get(proc.pid, 0), rss_bytes(proc.pid))
            time.sleep(0.005)

    def consume(proc: subprocess.Popen[str]) -> None:
        nonlocal errors
        while True:
            item = work.get()
            if item is None:
                work.task_done()
                return
            try:
                elapsed = execute(proc)
                with lock:
                    latencies.append(elapsed)
            except Exception:
                with lock:
                    errors += 1
            finally:
                work.task_done()

    sampler = threading.Thread(target=sample, daemon=True)
    consumers = [threading.Thread(target=consume, args=(proc,)) for proc in workers]
    for thread in consumers:
        thread.start()
    sampler.start()
    started = time.perf_counter()
    deadline = started + duration_s
    next_arrival = started
    while time.perf_counter() < deadline:
        now = time.perf_counter()
        if now < next_arrival:
            time.sleep(next_arrival - now)
            continue
        try:
            work.put_nowait(object())
            accepted += 1
        except queue.Full:
            dropped += 1
        next_arrival += 1.0 / arrival_rate
    offered = accepted + dropped
    work.join()
    for _ in workers:
        work.put(None)
    for thread in consumers:
        thread.join()
    stop_sampling.set()
    sampler.join(timeout=1)
    for proc in workers:
        if proc.stdin:
            proc.stdin.write("STOP\n")
            proc.stdin.flush()
    for proc in workers:
        proc.wait(timeout=10)
    elapsed = time.perf_counter() - started
    completed = len(latencies)
    result = {
        "workers": workers_count,
        "arrival_rate_req_s": arrival_rate,
        "duration_s": duration_s,
        "queue_size": queue_size,
        "offered": offered,
        "accepted": accepted,
        "dropped": dropped,
        "drop_rate": dropped / offered if offered else 0.0,
        "completed": completed,
        "errors": errors,
        "queue_peak": queue_peak,
        "observed_completion_rate_req_s": completed / elapsed if elapsed else 0.0,
        "latency_ms": {
            "p50": percentile([v * 1000 for v in latencies], 50),
            "p95": percentile([v * 1000 for v in latencies], 95),
            "p99": percentile([v * 1000 for v in latencies], 99),
            "max": max(latencies, default=0.0) * 1000,
        },
        "peak_rss_mib_total": sum(rss_peak.values()) / 1024 / 1024,
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--julia", default="julia")
    parser.add_argument("--duration-s", type=float, default=2.0)
    parser.add_argument("--queue-size", type=int, default=256)
    parser.add_argument("--rates", nargs="+", type=int, default=[1000, 2500, 5000, 10000])
    parser.add_argument("--workers", nargs="+", type=int, default=[1, 2, 4])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = [run_case(args.julia, workers, rate, args.duration_s, args.queue_size)
             for workers in args.workers for rate in args.rates]
    result = {
        "schema": "civilian-safety-worker-backpressure/1.0",
        "hardware": {"cpu_count": os.cpu_count(), "memory_mib": 11264, "cpu_model": "Neoverse-N1"},
        "scenario": str(SCENARIO.relative_to(ROOT)),
        "cases": cases,
    }
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"cases": len(cases), "max_drop_rate": max((c["drop_rate"] for c in cases), default=0.0)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
