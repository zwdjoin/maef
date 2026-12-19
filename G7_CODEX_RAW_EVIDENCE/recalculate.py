#!/usr/bin/env python3
"""Independent deterministic summary of the captured Codex CLI JSONL events."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = [
    "cli-A-raw.jsonl",
    "cli-B-turn1.jsonl",
    "cli-B-turn2.jsonl",
    "cli-B-turn3.jsonl",
    "cli-D-parent.jsonl",
]
FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
          "output_tokens", "reasoning_output_tokens")

def read(name):
    return [json.loads(line) for line in (ROOT / name).read_text().splitlines() if line.strip()]

def summarize(name):
    events = read(name)
    thread = next((e.get("thread_id") for e in events if e.get("type") == "thread.started"), None)
    completed = [e.get("usage") for e in events if e.get("type") == "turn.completed"]
    usage = completed[-1] if completed else None
    return {"file": name, "thread_id": thread, "completed_turn_count": len(completed),
            "usage": {field: usage.get(field) for field in FIELDS} if usage else None,
            "has_explicit_model_id": any(k in e for e in events for k in ("model_id", "model", "model_name")),
            "has_explicit_cost": any(k in e for e in events for k in ("cost", "cost_usd", "actual_cost"))}

def main():
    records = [summarize(name) for name in FILES]
    turns = [summarize(f"cli-B-turn{i}.jsonl") for i in (1, 2, 3)]
    deltas = []
    previous = {field: 0 for field in FIELDS}
    for turn in turns:
        current = turn["usage"]
        delta = {field: current[field] - previous[field] for field in FIELDS}
        deltas.append(delta)
        previous = current
    print(json.dumps({"records": records, "B_cumulative_snapshots": [t["usage"] for t in turns],
                      "B_turn_deltas": deltas, "B_final_snapshot_equals_delta_sum": {
                          field: sum(d[field] for d in deltas) == turns[-1]["usage"][field]
                          for field in FIELDS}}, ensure_ascii=False, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
