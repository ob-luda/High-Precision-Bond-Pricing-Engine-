# src/benchmarks.py
from __future__ import annotations

import time
from decimal import Decimal

from src.pricing import default_sample_bonds, price_from_yield


def run_benchmark(iterations: int = 500) -> dict[str, float | int]:
    samples = default_sample_bonds()
    latencies_ms: list[float] = []

    start_total = time.perf_counter()
    for i in range(iterations):
        spec, ytm = samples[i % len(samples)]
        t0 = time.perf_counter()
        price_from_yield(spec, ytm)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
    elapsed_s = max(time.perf_counter() - start_total, 1e-9)

    latencies_ms.sort()
    p50 = latencies_ms[int(0.50 * (len(latencies_ms) - 1))]
    p95 = latencies_ms[int(0.95 * (len(latencies_ms) - 1))]
    p99 = latencies_ms[int(0.99 * (len(latencies_ms) - 1))]

    return {
        "valuations": iterations,
        "total_seconds": round(elapsed_s, 4),
        "throughput_per_sec": round(iterations / elapsed_s, 2),
        "p50_ms": round(p50, 4),
        "p95_ms": round(p95, 4),
        "p99_ms": round(p99, 4),
    }


if __name__ == "__main__":
    print(run_benchmark(500))