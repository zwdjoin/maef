#!/usr/bin/env python3
"""Repeatable synthetic benchmark for the offline usage report.

Examples:
  PYTHONPATH=src python scripts/benchmark_usage.py
  env -u PYTHONPATH /path/to/venv/bin/python scripts/benchmark_usage.py
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def _event(index: int, *, unrelated_body: str = "") -> dict:
    event = {
        "schema": "maef_usage_event.v1", "kind": "response_usage", "provider": "synthetic",
        "response_id": f"r-{index:08d}", "timestamp": "2026-12-01T00:00:00Z",
        "session_id": "bench-session", "thread_id": "bench-thread", "turn_id": f"t-{index:08d}",
        "agent_id": "bench-agent", "role": "Luna", "model_id": "synthetic-model",
        "model_version": "synthetic-v1", "reasoning_effort": "medium", "speed": "standard",
        "usage": {"input_tokens": 120, "cached_input_tokens": 40, "cache_write_input_tokens": 0,
                  "output_tokens": 50, "reasoning_output_tokens": 15, "total_tokens": 170},
    }
    if unrelated_body:
        event["unrelated_body"] = unrelated_body
    return event


def _io_counters() -> dict[str, int | None]:
    try:
        values = {}
        for line in Path("/proc/self/io").read_text(encoding="ascii").splitlines():
            key, value = line.split(":", 1)
            if key in ("rchar", "read_bytes"):
                values[key] = int(value.strip())
        return values
    except (OSError, ValueError):
        return {"rchar": None, "read_bytes": None}


def _max_rss_kib(raw_value: int, platform: str = sys.platform) -> int:
    """Normalize getrusage.ru_maxrss (bytes on macOS, KiB elsewhere)."""
    return raw_value // 1024 if platform == "darwin" else raw_value


def _worker(source: Path) -> int:
    from maef.usage import report

    before_io = _io_counters()
    cpu_start = time.process_time()
    result = report([source])
    cpu = time.process_time() - cpu_start
    after_io = _io_counters()
    usage = resource.getrusage(resource.RUSAGE_SELF)
    io_delta = {key: (after_io[key] - before_io[key]) if before_io[key] is not None and after_io[key] is not None else None
                for key in before_io}
    print(json.dumps({"cpu_seconds": cpu, "max_rss_kib": _max_rss_kib(usage.ru_maxrss),
                      "rchar": io_delta["rchar"], "read_bytes": io_delta["read_bytes"],
                      "total_tokens": result["totals"]["total_tokens"]["value"]}, sort_keys=True))
    return 0


def _empty_worker() -> int:
    import resource
    import time
    started_cpu = time.process_time()
    io_before = _io_counters()
    # Exercise the real CLI parser's empty/version command without reading a source.
    from maef.cli import main
    original_argv = sys.argv
    try:
        sys.argv = ["maef", "--version"]
        with contextlib.redirect_stdout(io.StringIO()):
            main()
    except SystemExit as exit_status:
        if exit_status.code != 0:
            raise
    finally:
        sys.argv = original_argv
    cpu = time.process_time() - started_cpu
    io_after = _io_counters()
    rss = _max_rss_kib(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps({"cpu_seconds": cpu, "max_rss_kib": rss,
        "rchar": io_after["rchar"] - io_before["rchar"] if io_before["rchar"] is not None else None,
        "read_bytes": io_after["read_bytes"] - io_before["read_bytes"] if io_before["read_bytes"] is not None else None}, sort_keys=True))
    return 0


def _order_worker(left: Path, right: Path) -> int:
    from maef.usage import report
    forward = report([left, right])
    reverse = report([right, left])
    projection = lambda value: {
        "totals": {key: item.get("value") for key, item in value["totals"].items()
                   if isinstance(item, dict) and "value" in item},
        "groups": sorted([(json.dumps(row["dimensions"], sort_keys=True),
                           {key: item.get("value") for key, item in row["tokens"].items()})
                          for row in value["groups"]]),
        "coverage": {key: value["coverage"].get(key) for key in
                     ("selected_token_records", "complete_selected_token_records", "record_coverage_ratio")}}
    print(json.dumps({"order_invariant": projection(forward) == projection(reverse),
                      "forward": projection(forward), "reverse": projection(reverse)}, sort_keys=True))
    return 0


def _same_file_worker(source: Path) -> int:
    initial_stat = source.stat()
    before_io = _io_counters()
    wall_start = time.perf_counter()
    cpu_start = time.process_time()
    pass_hashes = []
    pass_bytes = []
    for _ in range(2):
        digest = hashlib.sha256()
        count = 0
        with source.open("rb", buffering=0) as stream:
            while True:
                block = stream.read(64 * 1024)
                if not block:
                    break
                digest.update(block)
                count += len(block)
        pass_hashes.append(digest.hexdigest())
        pass_bytes.append(count)
    cpu = time.process_time() - cpu_start
    wall = time.perf_counter() - wall_start
    after_io = _io_counters()
    final_stat = source.stat()
    usage = resource.getrusage(resource.RUSAGE_SELF)
    print(json.dumps({"cpu_seconds": cpu, "wall_seconds": wall, "max_rss_kib": _max_rss_kib(usage.ru_maxrss),
        "read_bytes": after_io["read_bytes"] - before_io["read_bytes"] if before_io["read_bytes"] is not None else None,
        "rchar": after_io["rchar"] - before_io["rchar"] if before_io["rchar"] is not None else None,
        "source_bytes": initial_stat.st_size, "logical_read_bytes_two_passes": sum(pass_bytes),
        "bytes_read_each_pass": pass_bytes, "pass_sha256": pass_hashes,
        "source_sha256_after": pass_hashes[-1],
        "source_unchanged": (initial_stat.st_size == final_stat.st_size and
                             initial_stat.st_mtime_ns == final_stat.st_mtime_ns and
                             pass_hashes[0] == pass_hashes[1])}, sort_keys=True))
    return 0


def _linked_worker(source: Path, links: Path) -> int:
    from maef.usage import report
    before_io = _io_counters()
    cpu_start = time.process_time()
    result = report([source], links=links, group_by=["task_id"])
    cpu = time.process_time() - cpu_start
    after_io = _io_counters()
    usage = resource.getrusage(resource.RUSAGE_SELF)
    print(json.dumps({"cpu_seconds": cpu, "max_rss_kib": _max_rss_kib(usage.ru_maxrss),
        "read_bytes": after_io["read_bytes"] - before_io["read_bytes"] if before_io["read_bytes"] is not None else None,
        "rchar": after_io["rchar"] - before_io["rchar"] if before_io["rchar"] is not None else None,
        "records": result["coverage"]["records_read"], "linked_task_records": sum(
            row["events"] for row in result["groups"] if row["dimensions"].get("task_id") == "anon-" + hashlib.sha256(b"benchmark-task").hexdigest()[:16])}, sort_keys=True))
    return 0


def _summary(values: list[float | int]) -> dict:
    return {"median": statistics.median(values), "min": min(values), "max": max(values), "samples": values}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, nargs="+", default=[100, 1000, 10000])
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--empty-worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--order-worker", type=Path, nargs=2, help=argparse.SUPPRESS)
    parser.add_argument("--same-file-worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--linked-worker", type=Path, nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return _worker(args.worker)
    if args.empty_worker:
        return _empty_worker()
    if args.order_worker:
        return _order_worker(*args.order_worker)
    if args.same_file_worker:
        return _same_file_worker(args.same_file_worker)
    if args.linked_worker:
        return _linked_worker(*args.linked_worker)
    if args.repeat < 1 or args.repeat > 50 or any(rows < 1 or rows > 100000 for rows in args.rows):
        parser.error("repeat must be 1..50 and rows must be 1..100000")
    results = []
    linked_lookup_results = []
    same_source_results = []
    with tempfile.TemporaryDirectory(prefix="maef-usage-bench-") as directory:
        root = Path(directory)
        empty_samples = []
        for _ in range(args.repeat):
            started = time.perf_counter()
            completed = subprocess.run([sys.executable, __file__, "--empty-worker"],
                                       check=True, capture_output=True, text=True)
            sample = json.loads(completed.stdout)
            sample["wall_seconds"] = time.perf_counter() - started
            empty_samples.append(sample)
        order_sources = []
        for index in range(2):
            path = root / f"order-{index}.jsonl"
            path.write_text(json.dumps(_event(index), separators=(",", ":")) + "\n", encoding="utf-8")
            order_sources.append(path)
        order_result = subprocess.run([sys.executable, __file__, "--order-worker", *map(str, order_sources)],
                                      check=True, capture_output=True, text=True)
        order_comparison = json.loads(order_result.stdout)
        body_growth = []
        for body_length in (0, 65536):
            path = root / f"unrelated-body-{body_length}.jsonl"
            event = _event(0, unrelated_body="x" * body_length)
            payload = (json.dumps(event, separators=(",", ":")) + "\n").encode()
            path.write_bytes(payload)
            samples = []
            for _ in range(args.repeat):
                started = time.perf_counter()
                completed = subprocess.run([sys.executable, __file__, "--worker", str(path)],
                                           check=True, capture_output=True, text=True)
                sample = json.loads(completed.stdout)
                sample["wall_seconds"] = time.perf_counter() - started
                samples.append(sample)
            body_growth.append({"unrelated_body_bytes": body_length, "source_bytes": len(payload),
                "source_sha256": hashlib.sha256(payload).hexdigest(), "samples": samples})
        for rows in args.rows:
            source = root / f"usage-{rows}.jsonl"
            with source.open("w", encoding="utf-8", newline="\n") as stream:
                for index in range(rows):
                    stream.write(json.dumps(_event(index), separators=(",", ":"), sort_keys=True) + "\n")
            payload = source.read_bytes()
            same_samples = []
            for _ in range(args.repeat):
                started = time.perf_counter()
                completed = subprocess.run([sys.executable, __file__, "--same-file-worker", str(source)],
                                           check=True, capture_output=True, text=True)
                sample = json.loads(completed.stdout)
                sample["process_wall_seconds"] = time.perf_counter() - started
                same_samples.append(sample)
            same_source_results.append({"rows": rows, "source_sha256": hashlib.sha256(payload).hexdigest(),
                                        "samples": same_samples})
            links_path = root / f"links-{rows}.json"
            links_path.write_text(json.dumps({"schema": "maef_usage_links.v1", "links": [
                {"match": "response_id", "key": f"r-{index:08d}", "task_id": "benchmark-task"}
                for index in range(rows)]}, separators=(",", ":")), encoding="utf-8")
            linked_samples = []
            for _ in range(args.repeat):
                started = time.perf_counter()
                completed = subprocess.run([sys.executable, __file__, "--linked-worker", str(source), str(links_path)],
                                           check=True, capture_output=True, text=True)
                sample = json.loads(completed.stdout)
                sample["wall_seconds"] = time.perf_counter() - started
                linked_samples.append(sample)
            linked_lookup_results.append({"rows": rows, "source_bytes": len(payload),
                "source_sha256": hashlib.sha256(payload).hexdigest(), "links": rows,
                "links_sha256": hashlib.sha256(links_path.read_bytes()).hexdigest(), "samples": linked_samples,
                "cpu_seconds": _summary([x["cpu_seconds"] for x in linked_samples]),
                "wall_seconds": _summary([x["wall_seconds"] for x in linked_samples])})
            samples = []
            for _ in range(args.repeat):
                started = time.perf_counter()
                completed = subprocess.run([sys.executable, __file__, "--worker", str(source)],
                                           check=True, capture_output=True, text=True)
                wall = time.perf_counter() - started
                sample = json.loads(completed.stdout)
                sample["wall_seconds"] = wall
                samples.append(sample)
            results.append({"rows": rows, "source_bytes": len(payload),
                "source_sha256": hashlib.sha256(payload).hexdigest(),
                "logical_read_bytes_per_pass": len(payload), "samples": samples,
                "wall_seconds": _summary([x["wall_seconds"] for x in samples]),
                "cpu_seconds": _summary([x["cpu_seconds"] for x in samples]),
                "max_rss_kib_range": [min(x["max_rss_kib"] for x in samples), max(x["max_rss_kib"] for x in samples)],
                "read_bytes_samples": [x["read_bytes"] for x in samples],
                "rchar_samples": [x["rchar"] for x in samples]})
    print(json.dumps({"benchmark": "synthetic_offline_usage_v1", "repeat": args.repeat,
                      "empty_command_baseline": empty_samples, "source_order_comparison": order_comparison,
                      "same_source_read_only_baseline": same_source_results,
                      "linked_lookup_scaling": linked_lookup_results,
                      "unrelated_body_growth": body_growth, "results": results}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
