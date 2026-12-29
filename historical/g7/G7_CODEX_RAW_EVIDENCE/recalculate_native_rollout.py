"""Independent arithmetic oracle for the allowlisted, sanitized rollout projection."""
import json
from collections import defaultdict
from pathlib import Path

FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
          "output_tokens", "reasoning_output_tokens", "total_tokens")
SOURCE = Path(__file__).with_name("codex-rollout-token-projection.jsonl")
rows = [json.loads(line) for line in SOURCE.read_text().splitlines() if line]
groups = defaultdict(list)
for row in rows:
    groups[row["evidence_source"]].append(row)
result = {"schema": "g7.codex_rollout_recalculation.v1", "source": SOURCE.name,
          "parser_commit": "c75d998b5078e31aaf7a9e7bf83d66a83fb6b7ef",
          "response_records": len(rows), "sessions": [], "parent_child_combined_total": "UNKNOWN"}
for alias, items in sorted(groups.items()):
    sums = {field: sum(item["usage"][field] for item in items) for field in FIELDS}
    final_snapshot = items[-1]["thread_token_usage"]
    monotonic = all(all(a["thread_token_usage"][field] <= b["thread_token_usage"][field]
                        for field in FIELDS) for a, b in zip(items, items[1:]))
    response_ids = [item["response_id"] for item in items]
    if len(response_ids) != len(set(response_ids)):
        raise SystemExit(f"duplicate response_id in {alias}")
    reconciles = sums == final_snapshot and monotonic
    result["sessions"].append({
        "evidence_source": alias,
        "source_sha256": items[0]["source_sha256"],
        "session_id": items[0]["session_id"],
        "thread_id": items[0]["thread_id"],
        "parent_agent_id": items[0]["parent_agent_id"],
        "response_records": len(items),
        "turn_ids": sorted({item["turn_id"] for item in items}),
        "model_ids": sorted({item["model_id"] for item in items}),
        "response_sum": sums,
        "final_thread_snapshot": final_snapshot,
        "snapshot_monotonic": monotonic,
        "response_sum_matches_final_snapshot": reconciles,
        "full_session_completeness": "UNKNOWN",
    })
    if not reconciles:
        raise SystemExit(f"response/snapshot reconciliation failed for {alias}")
print(json.dumps(result, indent=2, sort_keys=True))
