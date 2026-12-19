"""Deterministic, offline accounting for normalized usage event streams.

Codex discovery and native rollout projection live in usage_codex.py; this module
keeps the shared parser, deduplication, cumulative accounting, and report engine.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from .common import MAEFError

MAX_LINE_BYTES = 1_048_576
MAX_SOURCE_BYTES = 64 * 1024 * 1024
MAX_SOURCES = 128
MAX_EVENTS = 250_000
MAX_KEYS = 250_000
MAX_GROUPS = 100_000
MAX_RATE_ENTRIES = 1_024
MAX_RATES_PER_MODEL = 16
MAX_METADATA_BYTES = 4 * 1024 * 1024
MAX_INTEGER = 2**63 - 1
TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
                "output_tokens", "reasoning_output_tokens", "total_tokens")
DIMENSIONS = ("role", "model", "model_id", "model_version", "reasoning_effort", "speed", "session_id",
              "source_type", "project_id", "thread_id", "turn_id", "agent_id", "parent_agent_id",
              "task_id", "feature_id", "activity", "stage", "pr_number", "commit_sha")
SCHEMA_EVENT = "maef_usage_event.v1"
SCHEMA_RATES = "maef_rate_snapshot.v1"
SCHEMA_LINKS = "maef_usage_links.v1"


def _utc(value, label):
    if not isinstance(value, str):
        raise MAEFError(f"{label} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise MAEFError(f"{label} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise MAEFError(f"{label} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _integer(value, label, *, optional=False):
    if value is None and optional:
        return None
    if type(value) is not int or value < 0 or value > MAX_INTEGER:
        raise MAEFError(f"{label} must be a non-negative integer")
    return value


def _safe_text(value, label, *, maximum=256, optional=True):
    if value is None and optional:
        return None
    if (not isinstance(value, str) or not value or len(value) > maximum or not value.isprintable() or
            "/" in value or "\\" in value or re.match(r"^[A-Za-z]:[/\\]", value)):
        raise MAEFError(f"invalid {label}")
    return value


def _safe_label(value, label, *, maximum=128, optional=True):
    value = _safe_text(value, label, maximum=maximum, optional=optional)
    if value is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:+-]{0,127}", value):
        raise MAEFError(f"invalid {label}")
    return value


def _validate_labels(event):
    for field in ("provider", "role", "model_id", "model_version", "reasoning_effort", "speed",
                  "activity", "stage", "service_tier"):
        if field in event:
            _safe_label(event.get(field), field)
    if event.get("role") not in (None, "Luna", "Sol", "Astra"):
        raise MAEFError("role must be Luna, Sol, or Astra")
    if event.get("activity") not in (None, "implementation", "testing", "test", "review", "design",
                                       "planning", "rework", "restore", "integration", "verification", "other", "shared",
                                       "read", "search", "retry", "agent_delegate", "repeat_read", "repeat_search",
                                       "repeat_retry", "repeat_requirement", "repeat_design", "repeat_review", "repeat_test",
                                       "overdesign_rework", "over_recovery", "over_management", "tool_misuse", "environment_misuse"):
        raise MAEFError("activity must be a supported activity label")
    if event.get("stage") is not None and not re.fullmatch(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*", event["stage"]):
        raise MAEFError("stage must be an uppercase stage label")
    if event.get("pr_number") is not None:
        value = event["pr_number"]
        if not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]{0,8}", value):
            raise MAEFError("pr_number must be a positive decimal identifier")
    if event.get("commit_sha") is not None:
        if not isinstance(event["commit_sha"], str) or not re.fullmatch(r"[a-fA-F0-9]{7,64}", event["commit_sha"]):
            raise MAEFError("commit_sha must be a hexadecimal Git identifier")


def _open_regular(path):
    """Open an explicit regular file without following symlinks in any component."""
    raw = os.fspath(path)
    if not isinstance(raw, str) or not raw or "\x00" in raw:
        raise MAEFError("input path must be a nonempty text path")
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise MAEFError("safe no-follow file access is unavailable on this platform")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
    current_fd = None
    try:
        absolute = os.path.isabs(raw)
        current_fd = os.open(os.path.sep if absolute else ".", directory_flags)
        parts = [part for part in raw.split(os.path.sep) if part not in ("", ".")]
        if not parts:
            raise MAEFError("input must be a regular file")
        for part in parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=current_fd)
            os.close(current_fd)
            current_fd = next_fd
        file_fd = os.open(parts[-1], file_flags, dir_fd=current_fd)
        info = os.fstat(file_fd)
        if not stat.S_ISREG(info.st_mode):
            os.close(file_fd)
            raise MAEFError("input must be a regular file")
        return os.fdopen(file_fd, "rb")
    except MAEFError:
        raise
    except (OSError, ValueError, TypeError) as exc:
        raise MAEFError("cannot safely open explicitly selected input file") from exc
    finally:
        if current_fd is not None:
            os.close(current_fd)


def _json_lines(path, aggregate_bytes, *, allow_partial_tail=False):
    try:
        with _open_regular(path) as stream:
            initial = os.fstat(stream.fileno())
            number = 0
            while True:
                raw = stream.readline(MAX_LINE_BYTES + 1)
                if not raw:
                    break
                number += 1
                if len(raw) > MAX_LINE_BYTES:
                    raise MAEFError(f"input line exceeds {MAX_LINE_BYTES} bytes")
                aggregate_bytes[0] += len(raw)
                if aggregate_bytes[0] > MAX_SOURCE_BYTES:
                    raise MAEFError(f"combined source size exceeds {MAX_SOURCE_BYTES} bytes")
                try:
                    value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
                except (json.JSONDecodeError, UnicodeDecodeError, ValueError, RecursionError) as exc:
                    if allow_partial_tail and not raw.endswith(b"\n"):
                        if len(aggregate_bytes) < 2:
                            aggregate_bytes.append(True)
                        else:
                            aggregate_bytes[1] = True
                        break
                    raise MAEFError(f"invalid JSON at input line {number}") from exc
                if not isinstance(value, dict):
                    raise MAEFError(f"input line {number} must be a JSON object")
                yield value
            final = os.fstat(stream.fileno())
            changed = (initial.st_size != final.st_size or initial.st_mtime_ns != final.st_mtime_ns or
                       initial.st_ino != final.st_ino)
            if changed:
                if len(aggregate_bytes) < 2:
                    aggregate_bytes.append(True)
                else:
                    aggregate_bytes[1] = True
    except OSError as exc:
        raise MAEFError("cannot read explicitly selected input file") from exc


def _load_single(path, schema):
    try:
        with _open_regular(path) as stream:
            raw = stream.read(MAX_METADATA_BYTES + 1)
        if len(raw) > MAX_METADATA_BYTES:
            raise MAEFError("metadata file exceeds size limit")
        value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
        raise MAEFError(f"invalid {schema} file") from exc
    if not isinstance(value, dict) or value.get("schema") != schema:
        raise MAEFError(f"expected schema {schema}")
    return value


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def _usage_fields(record):
    usage = record.get("usage")
    if not isinstance(usage, dict):
        raise MAEFError("usage must be an object")
    result = {}
    for field in TOKEN_FIELDS:
        result[field] = _integer(usage.get(field), f"usage.{field}", optional=True)
    if all(result[f] is not None for f in ("input_tokens", "cached_input_tokens")):
        if result["cached_input_tokens"] > result["input_tokens"]:
            raise MAEFError("cached input cannot exceed input_tokens")
    if all(result[f] is not None for f in ("output_tokens", "reasoning_output_tokens")):
        if result["reasoning_output_tokens"] > result["output_tokens"]:
            raise MAEFError("reasoning output cannot exceed output_tokens")
    if all(result[f] is not None for f in ("input_tokens", "output_tokens", "total_tokens")):
        if result["total_tokens"] < result["input_tokens"] + result["output_tokens"]:
            raise MAEFError("total_tokens is inconsistent with input and output")
    return result


def _event(record, source_index, line_number):
    if record.get("schema") != SCHEMA_EVENT:
        raise MAEFError(f"unsupported event schema at source {source_index}, line {line_number}")
    kind = record.get("kind")
    if kind not in ("response_usage", "cumulative_usage", "credit_transaction", "quota_snapshot", "activity_observation", "provider_credit_estimate"):
        raise MAEFError(f"unsupported event kind at source {source_index}, line {line_number}")
    common = ("schema", "kind", "provider", "timestamp", "task_id", "feature_id", "activity",
              "stage", "pr_number", "commit_sha", "rate_region", "rate_endpoint", "rate_plan", "service_tier",
              "source_type", "source_id", "project_id", "event_id", "evidence_reference", "field_provenance",
              "completeness", "cost", "cost_source")
    kind_fields = {
        "response_usage": ("response_id", "session_id", "thread_id", "turn_id", "root_turn_id", "agent_id", "parent_agent_id",
                           "role", "model_id", "model_version", "reasoning_effort", "speed", "usage", "cache_write_billing",
                           "includes_child_usage"),
        "cumulative_usage": ("counter_id", "snapshot_id", "sequence", "session_id", "thread_id", "turn_id",
                             "root_turn_id", "agent_id", "parent_agent_id", "role", "model_id", "model_version", "reasoning_effort",
                             "speed", "usage", "starts_at_zero", "reset", "cache_write_billing", "includes_child_usage"),
        "credit_transaction": ("transaction_id", "status", "credits_micros", "source_ref"),
        "quota_snapshot": ("quota_id", "window", "unit", "used", "limit"),
        "provider_credit_estimate": ("estimate_id", "scope_id", "scope_type", "scope_set_id", "source_ref",
                                      "scope_non_overlapping", "credits_micros", "session_id", "thread_id",
                                      "turn_id", "role", "model_id", "model_version"),
        "activity_observation": ("event_id", "related_response_id", "activity_kind", "input_fingerprint", "result_fingerprint",
                                 "environment_fingerprint", "state_fingerprint"),
    }
    event = {key: record[key] for key in common + kind_fields[kind] if key in record}
    event["_source"] = source_index
    event["_line"] = line_number
    for field in ("provider", "response_id", "counter_id", "snapshot_id", "transaction_id", "quota_id",
                  "estimate_id", "scope_id", "scope_set_id", "source_ref", "related_response_id", "session_id", "thread_id",
                  "turn_id", "root_turn_id", "agent_id", "parent_agent_id", "task_id", "feature_id", "stage", "pr_number", "commit_sha",
                  "rate_region", "rate_endpoint", "rate_plan", "service_tier", "project_id"):
        value = event.get(field)
        if value is not None:
            _safe_text(value, field)
    if event.get("provider") is not None:
        _safe_label(event["provider"], "provider")
    for field in ("source_type", "source_id", "event_id", "completeness"):
        if event.get(field) is not None:
            _safe_text(event[field], field)
    reference = event.get("evidence_reference")
    if reference is not None and (not isinstance(reference, dict) or len(reference) > 8 or
                                  any(not isinstance(key, str) or not isinstance(value, (str, int))
                                      for key, value in reference.items())):
        raise MAEFError("evidence_reference must be a small object of safe scalar values")
    provenance = event.get("field_provenance")
    if provenance is not None:
        if not isinstance(provenance, dict) or len(provenance) > 32:
            raise MAEFError("field_provenance must be an object with at most 32 fields")
        for field, detail in provenance.items():
            _safe_label(field, "field_provenance field", maximum=64, optional=False)
            if not isinstance(detail, dict) or detail.get("status") not in ("native_observed", "derived", "unknown"):
                raise MAEFError("field_provenance entries require a supported status")
            if set(detail) - {"status", "source_field", "reason"}:
                raise MAEFError("field_provenance entry contains unsupported keys")
            for name in ("source_field", "reason"):
                if detail.get(name) is not None:
                    _safe_text(detail[name], f"field_provenance.{name}", maximum=128)
    if event.get("cost_source") not in (None, "actual_settlement", "product_estimate", "rate_estimate", "unknown"):
        raise MAEFError("cost_source must use the multi-environment usage contract")
    if event.get("cost") is not None and (not isinstance(event["cost"], str) or
            not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", event["cost"])):
        raise MAEFError("cost must be a non-negative decimal string when supplied")
    _validate_labels(event)
    if kind in ("response_usage", "cumulative_usage"):
        event["usage"] = _usage_fields(record)
        for field in DIMENSIONS:
            value = event.get(field)
            if value is not None:
                _safe_text(value, field)
        event["timestamp_parsed"] = _utc(record.get("timestamp"), "timestamp")
        if kind == "response_usage" and not record.get("response_id"):
            raise MAEFError("response_usage requires response_id")
        if kind == "cumulative_usage" and (not record.get("counter_id") or not record.get("snapshot_id")):
            raise MAEFError("cumulative_usage requires counter_id and snapshot_id")
        if kind == "cumulative_usage" and (type(record.get("sequence")) is not int or record["sequence"] < 0 or record["sequence"] > MAX_INTEGER):
            raise MAEFError("cumulative_usage requires a non-negative integer sequence")
        if record.get("includes_child_usage") is not None and type(record["includes_child_usage"]) is not bool:
            raise MAEFError("includes_child_usage must be boolean when supplied")
        if kind == "cumulative_usage" and any(field in record and type(record[field]) is not bool for field in ("starts_at_zero", "reset")):
            raise MAEFError("starts_at_zero and reset must be booleans when supplied")
        if kind in ("response_usage", "cumulative_usage") and record.get("cache_write_billing") not in (None, "additional", "included"):
            raise MAEFError("cache_write_billing must be additional or included")
    elif kind == "credit_transaction":
        if not event.get("transaction_id") or event.get("status") != "settled" or not isinstance(event.get("source_ref"), str) or not event["source_ref"]:
            raise MAEFError("actual Credits require a settled transaction_id and source_ref")
        amount = event.get("credits_micros")
        if type(amount) is not int or abs(amount) > MAX_INTEGER:
            raise MAEFError("credits_micros must be an in-range integer")
        event["timestamp_parsed"] = _utc(record.get("timestamp"), "timestamp")
    elif kind == "quota_snapshot":
        if not event.get("quota_id"):
            raise MAEFError("quota snapshot requires quota_id")
        _safe_label(event.get("window"), "quota.window", maximum=128, optional=False)
        _safe_label(event.get("unit"), "quota.unit", maximum=64, optional=False)
        event["used"] = _integer(event.get("used"), "used")
        event["limit"] = _integer(event.get("limit"), "limit", optional=True)
        event["timestamp_parsed"] = _utc(record.get("timestamp"), "timestamp")
    elif kind == "provider_credit_estimate":
        if (not event.get("estimate_id") or not event.get("scope_id") or not event.get("source_ref") or
                event.get("scope_type") not in ("response", "turn", "thread", "session", "account")):
            raise MAEFError("provider estimate requires estimate_id, scope_id, and scope_type")
        event["credits_micros"] = _integer(event.get("credits_micros"), "credits_micros")
        if type(event.get("scope_non_overlapping")) is not bool:
            raise MAEFError("scope_non_overlapping must be boolean")
        event["timestamp_parsed"] = _utc(record.get("timestamp"), "timestamp")
    else:
        if not isinstance(event.get("event_id"), str) or not event.get("event_id") or len(event["event_id"]) > 256 or event.get("activity_kind") not in (
                "read", "search", "retry", "review", "test", "agent_delegate", "restore", "repeat_read",
                "repeat_search", "repeat_retry", "repeat_requirement", "repeat_design", "repeat_review",
                "repeat_test", "rework", "overdesign_rework", "over_recovery", "over_management",
                "tool_misuse", "environment_misuse", "other"):
            raise MAEFError("activity observation requires event_id and a supported activity_kind")
        for field in ("input_fingerprint", "result_fingerprint", "environment_fingerprint", "state_fingerprint"):
            value = record.get(field)
            if value is not None and (not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{16,128}", value)):
                raise MAEFError(f"{field} must be a hexadecimal digest")
        event["timestamp_parsed"] = _utc(record.get("timestamp"), "timestamp")
    return event


def _activity_summary(events, token_events=()):
    tokens_by_id = {(event.get("provider", "unknown"), event.get("response_id")): event
                    for event in token_events if event.get("response_id")}
    by_id, unique_events, conflicts = {}, [], 0
    for event in events:
        if event["kind"] != "activity_observation":
            continue
        event_id = (event.get("provider", "unknown"), event["event_id"])
        signature = tuple(sorted((key, value) for key, value in event.items()
                                 if key not in ("_source", "_line", "timestamp", "timestamp_parsed"))) + (
                                     ("timestamp_parsed", event["timestamp_parsed"]),)
        if event_id in by_id and by_id[event_id] != signature:
            conflicts += 1
            raise MAEFError("conflicting activity event_id; activity attribution is ambiguous")
        if event_id not in by_id:
            by_id[event_id] = signature
            unique_events.append(event)
    groups = defaultdict(list)
    candidates = defaultdict(int)
    kinds = defaultdict(int)
    counted_candidate_responses = defaultdict(set)
    for event in unique_events:
        if event["kind"] != "activity_observation":
            continue
        kinds[event["activity_kind"]] += 1
    for event in unique_events:
        if event["kind"] != "activity_observation":
            continue
        linked = tokens_by_id.get((event.get("provider", "unknown"), event.get("related_response_id")), {})
        task_id = event.get("task_id") or linked.get("task_id")
        feature_id = event.get("feature_id") or linked.get("feature_id")
        fingerprint = (event["activity_kind"], task_id, feature_id,
                       event.get("input_fingerprint"), event.get("result_fingerprint"),
                       event.get("environment_fingerprint"), event.get("state_fingerprint"))
        if all(value is not None for value in fingerprint[3:]):
            groups[fingerprint].append(event)
    candidate_usage = defaultdict(list)
    scoped_candidates = defaultdict(int)
    scoped_candidate_usage = defaultdict(list)
    for fingerprint, group_events in sorted(groups.items(), key=lambda pair: repr(pair[0])):
        group_events = sorted(group_events, key=lambda event: (event["timestamp_parsed"], event["event_id"]))
        if len(group_events) > 1:
            candidates[fingerprint[0]] += len(group_events) - 1
            linked_events = [tokens_by_id.get((event.get("provider", "unknown"), event.get("related_response_id")), {})
                             for event in group_events]
            task_id = fingerprint[1] or next((item.get("task_id") for item in linked_events if item.get("task_id")), None)
            feature_id = fingerprint[2] or next((item.get("feature_id") for item in linked_events if item.get("feature_id")), None)
            scope = (fingerprint[0], task_id, feature_id)
            scoped_candidates[scope] += len(group_events) - 1
            seen_response_ids = set()
            for index, event in enumerate(group_events):
                response_id = event.get("related_response_id")
                response_key = (event.get("provider", "unknown"), response_id)
                if not response_id or response_key in seen_response_ids:
                    continue
                seen_response_ids.add(response_key)
                if (index > 0 and response_key in tokens_by_id and
                        response_key not in counted_candidate_responses[fingerprint[0]]):
                    candidate_usage[fingerprint[0]].append(tokens_by_id[response_key])
                    counted_candidate_responses[fingerprint[0]].add(response_key)
                    scoped_candidate_usage[scope].append(tokens_by_id[response_key])
    return {"observations": len(by_id), "conflicting_ids": conflicts,
            "by_kind": dict(sorted(kinds.items())),
            "exact_repeat_candidates": dict(sorted(candidates.items())),
            "linked_repeat_candidate_tokens": {kind: {field: _metric(value, "tokens", "exact" if value is not None else "unknown", None if value is not None else "incomplete_linked_events")
                for field, value in _sum_usage(items).items()} for kind, items in sorted(candidate_usage.items())},
            "by_scope": [{"activity_kind": scope[0], "task_id": scope[1], "feature_id": scope[2],
                          "repeat_candidates": count,
                          "linked_repeat_candidate_tokens": {field: _metric(value, "tokens", "exact" if value is not None else "unknown", None if value is not None else "incomplete_linked_events")
                              for field, value in _sum_usage(scoped_candidate_usage.get(scope, [])).items()}}
                         for scope, count in sorted(scoped_candidates.items(), key=lambda item: repr(item[0]))],
            "interpretation": "Deterministic identical-fingerprint candidates only; not a judgement of waste or invalid work."}


def _load_events(paths):
    events = []
    count = 0
    aggregate_bytes = [0]
    if len(paths) > MAX_SOURCES:
        raise MAEFError(f"source file limit exceeded ({MAX_SOURCES})")
    for source_index, path in enumerate(paths):
        for line_number, record in enumerate(_json_lines(path, aggregate_bytes), 1):
            count += 1
            if count > MAX_EVENTS:
                raise MAEFError(f"event limit exceeded ({MAX_EVENTS})")
            events.append(_event(record, source_index, line_number))
            if len(events) > MAX_KEYS:
                raise MAEFError(f"event/key limit exceeded ({MAX_KEYS}); split only into proven disjoint scopes")
    return events, count


def _apply_links(events, path):
    if not path:
        return {}
    doc = _load_single(path, SCHEMA_LINKS)
    links = doc.get("links", [])
    if not isinstance(links, list):
        raise MAEFError("links must be a list")
    indexes = {}
    for link in links:
        if not isinstance(link, dict) or link.get("match") not in ("response_id", "turn_id", "session_id"):
            raise MAEFError("each link requires match=response_id|turn_id|session_id")
        key = link.get("key")
        _safe_text(key, "link.key", optional=False)
        provider = link.get("provider")
        if provider is not None:
            _safe_label(provider, "link.provider", optional=False)
        ref = (link["match"], key, provider)
        if ref in indexes:
            raise MAEFError("conflicting duplicate activity link")
        indexes[ref] = {k: link[k] for k in ("task_id", "feature_id", "activity", "agent_id", "stage", "pr_number", "commit_sha") if isinstance(link.get(k), str)}
        if any(len(value) > 256 for value in indexes[ref].values()):
            raise MAEFError("activity link field too long")
        for field, value in indexes[ref].items():
            _safe_text(value, f"link.{field}")
        _validate_labels(indexes[ref])
        if "rework" in link:
            if type(link["rework"]) is not bool:
                raise MAEFError("link rework must be boolean")
            indexes[ref]["rework"] = link["rework"]
        for field in ("started_at", "ended_at"):
            if field in link:
                indexes[ref][field] = _utc(link[field], f"link.{field}")
        if ("started_at" in indexes[ref]) != ("ended_at" in indexes[ref]):
            raise MAEFError("activity link requires both started_at and ended_at")
        if "started_at" in indexes[ref] and indexes[ref]["started_at"] > indexes[ref]["ended_at"]:
            raise MAEFError("activity link interval is inverted")
    providers_by_value = defaultdict(set)
    for event in events:
        for field in ("response_id", "turn_id", "session_id"):
            if isinstance(event.get(field), str):
                providers_by_value[(field, event[field])].add(event.get("provider"))
    for event in events:
        candidates = []
        for field, link_field in (("response_id", "response_id"), ("turn_id", "turn_id"), ("session_id", "session_id")):
            if not isinstance(event.get(field), str):
                continue
            exact = indexes.get((link_field, event[field], event.get("provider")))
            generic = indexes.get((link_field, event[field], None))
            if exact is not None and generic is not None and exact != generic:
                raise MAEFError("ambiguous provider-specific and unscoped activity links")
            if generic is not None:
                providers = providers_by_value[(field, event[field])]
                if len(providers) > 1:
                    raise MAEFError("activity link key is ambiguous across providers; specify provider")
            selected = exact if exact is not None else generic
            if selected is not None:
                candidates.append(selected)
        if candidates:
            unique = {json.dumps(c, sort_keys=True, default=str) for c in candidates}
            if len(unique) != 1:
                raise MAEFError("ambiguous activity links; event remains unassignable")
            for key, value in candidates[0].items():
                if event.get(key) not in (None, value):
                    raise MAEFError("activity link conflicts with event field")
                event[key] = value.isoformat() if isinstance(value, datetime) else value
            _validate_labels(event)
    features = {}
    feature_entries = doc.get("features", [])
    if not isinstance(feature_entries, list):
        raise MAEFError("features must be a list")
    for item in feature_entries:
        if not isinstance(item, dict):
            raise MAEFError("feature entries require feature_id")
        feature_id = _safe_text(item.get("feature_id"), "feature.feature_id", optional=False)
        if feature_id in features:
            raise MAEFError("duplicate feature_id in links")
        authorized = _utc(item["authorized_at"], "feature.authorized_at") if item.get("authorized_at") else None
        accepted = _utc(item["accepted_at"], "feature.accepted_at") if item.get("accepted_at") else None
        if authorized and accepted and accepted < authorized:
            raise MAEFError("feature acceptance precedes authorization")
        features[feature_id] = {"authorized_at": authorized, "accepted_at": accepted}
        for field in ("comparison_id", "quality_standard_id", "acceptance_ref"):
            value = item.get(field)
            if value is not None:
                _safe_text(value, f"feature.{field}")
                if field == "acceptance_ref" and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value):
                    raise MAEFError("acceptance_ref must be a safe evidence identifier")
            features[feature_id][field] = value
    return features


def _interval_stats(items):
    intervals = set()
    by_agent = defaultdict(set)
    missing_agent = False
    missing_interval = False
    for event in items:
        if event.get("started_at") and event.get("ended_at"):
            start, end = _utc(event["started_at"], "started_at"), _utc(event["ended_at"], "ended_at")
            if end >= start:
                intervals.add((start, end))
                agent = event.get("agent_id")
                if not agent:
                    missing_agent = True
                else:
                    by_agent[agent].add((start, end))
        else:
            missing_interval = True
    if not intervals:
        return None, None
    def interval_union(values):
        ordered = sorted(values)
        total = 0.0
        start, end = ordered[0]
        for next_start, next_end in ordered[1:]:
            if next_start <= end:
                if next_end > end:
                    end = next_end
            else:
                total += (end - start).total_seconds()
                start, end = next_start, next_end
        total += (end - start).total_seconds()
        return total
    union = None if missing_interval else interval_union(intervals)
    effort = None if missing_agent or missing_interval else sum(interval_union(values) for values in by_agent.values())
    return union, effort


def _feature_reports(features, events, rate_entries, *, token_integrity_unknown=False, report_start=None, report_until=None):
    output = []
    by_feature = defaultdict(list)
    for event in events:
        if event.get("feature_id"):
            by_feature[event["feature_id"]].append(event)
    for feature_id, bounds in sorted(features.items()):
        authorized, accepted = bounds["authorized_at"], bounds["accepted_at"]
        bounded = authorized is not None and accepted is not None
        items = []
        feature_window_unknown = False
        if bounded and ((report_start is not None and report_start > authorized) or
                        (report_until is not None and report_until <= accepted)):
            feature_window_unknown = True
        for event in by_feature.get(feature_id, []):
            if not event.get("usage") or not bounded:
                continue
            interval_start = event.get("_counter_interval_start")
            event_time = event["timestamp_parsed"]
            if interval_start is not None:
                crosses_authorization = interval_start < authorized <= event_time
                overlaps = interval_start < accepted and event_time > authorized
                contained = interval_start >= authorized and event_time <= accepted
                if (crosses_authorization or overlaps) and not contained:
                    feature_window_unknown = True
                    continue
            if authorized <= event_time <= accepted:
                items.append(event)
        evidence = _event_refs(items)
        rework = [e for e in items if e.get("rework") is True]
        tokens = _sum_usage(items) if items else {field: None for field in TOKEN_FIELDS + ("ordinary_input_tokens",)}
        rework_tokens = _sum_usage(rework) if rework else {field: None for field in TOKEN_FIELDS + ("ordinary_input_tokens",)}
        estimated, api = Decimal(0), Decimal(0)
        estimated_complete = api_complete = bool(items)
        rework_estimated, rework_api = Decimal(0), Decimal(0)
        rework_estimated_complete, rework_api_complete = bool(rework), bool(rework)
        for event in items:
            value, _ = _price(event, rate_entries, "estimated_credits")
            if value is None: estimated_complete = False
            else: estimated += Decimal(value)
            value, _ = _price(event, rate_entries, "api_equivalent")
            if value is None: api_complete = False
            else: api += Decimal(value)
        for event in rework:
            value, _ = _price(event, rate_entries, "estimated_credits")
            if value is None: rework_estimated_complete = False
            else: rework_estimated += Decimal(value)
            value, _ = _price(event, rate_entries, "api_equivalent")
            if value is None: rework_api_complete = False
            else: rework_api += Decimal(value)
        intervals, effort = _interval_stats(items)
        rework_intervals, _ = _interval_stats(rework)
        accepted_with_evidence = accepted is not None and bool(bounds.get("acceptance_ref"))
        if token_integrity_unknown or feature_window_unknown:
            tokens = {key: None for key in tokens}
            rework_tokens = {key: None for key in rework_tokens}
            estimated_complete = api_complete = rework_estimated_complete = rework_api_complete = False
        if feature_window_unknown:
            intervals = effort = rework_intervals = None
        output.append({"feature_id": feature_id, "accepted": accepted_with_evidence,
            "token_integrity_unknown": token_integrity_unknown or feature_window_unknown or not bounded,
            "comparison_id": bounds.get("comparison_id"), "quality_standard_id": bounds.get("quality_standard_id"),
            "acceptance_ref": bounds.get("acceptance_ref"),
            "tokens": {key: _metric(value, "tokens", "exact" if value is not None else "unknown", None if value is not None else ("query_window_incomplete" if feature_window_unknown else "no_complete_linked_events"), evidence_ref=evidence) for key, value in tokens.items()},
            "estimated_credits": _metric(str(estimated) if estimated_complete else None, "Credits", "estimated" if estimated_complete else "unknown", None if estimated_complete else ("query_window_incomplete" if feature_window_unknown else "official_rate_missing"), evidence_ref=evidence),
            "api_equivalent": _metric(str(api) if api_complete else None, "USD", "estimated" if api_complete else "unknown", None if api_complete else ("query_window_incomplete" if feature_window_unknown else "official_rate_missing"), evidence_ref=evidence),
            "delivery_seconds": _metric((accepted - authorized).total_seconds() if authorized and accepted_with_evidence else None, "seconds", "observed" if authorized and accepted_with_evidence else "unknown", None if authorized and accepted_with_evidence else "authorization_or_acceptance_evidence_missing"),
            "active_interval_union_seconds": _metric(intervals, "seconds", "observed" if intervals is not None else "unknown", None if intervals is not None else ("query_window_incomplete" if feature_window_unknown else "activity_intervals_missing")),
            "parallel_effort_seconds": _metric(effort, "agent-seconds", "observed" if effort is not None else "unknown", None if effort is not None else ("query_window_incomplete" if feature_window_unknown else "activity_intervals_missing")),
            "rework": {"events": None if feature_window_unknown else len(rework), "tokens": {key: _metric(value, "tokens", "exact" if value is not None else "unknown", None if value is not None else ("query_window_incomplete" if feature_window_unknown else "no_complete_linked_events")) for key, value in rework_tokens.items()},
                "estimated_credits": _metric(str(rework_estimated) if rework_estimated_complete else None, "Credits", "estimated" if rework_estimated_complete else "unknown", None if rework_estimated_complete else ("query_window_incomplete" if feature_window_unknown else "official_rate_missing")),
                "api_equivalent": _metric(str(rework_api) if rework_api_complete else None, "USD", "estimated" if rework_api_complete else "unknown", None if rework_api_complete else ("query_window_incomplete" if feature_window_unknown else "official_rate_missing")),
                "interval_union_seconds": _metric(rework_intervals, "seconds", "observed" if rework_intervals is not None else "unknown", None if rework_intervals is not None else ("query_window_incomplete" if feature_window_unknown else "rework_intervals_missing"))}})
    return output


def _comparison_reports(feature_rows, events, rate_entries, feature_bounds, *, token_integrity_unknown=False):
    cohorts = defaultdict(list)
    for feature in feature_rows:
        if feature.get("comparison_id"):
            cohorts[(feature["comparison_id"], feature.get("quality_standard_id"))].append(feature)
    reports = []
    by_feature = defaultdict(list)
    for event in events:
        feature_id = event.get("feature_id")
        bounds = feature_bounds.get(feature_id)
        if (feature_id and event.get("usage") and bounds and bounds["authorized_at"] and bounds["accepted_at"] and
                bounds["authorized_at"] <= event["timestamp_parsed"] <= bounds["accepted_at"]):
            by_feature[feature_id].append(event)
    for (comparison_id, quality_id), features in sorted(cohorts.items(), key=lambda item: str(item[0])):
        role_groups = defaultdict(list)
        for feature in features:
            for event in by_feature.get(feature["feature_id"], []):
                role_groups[(event.get("role") or "unknown", event.get("model_id") or "unknown",
                             event.get("model_version") or "unknown")].append(event)
        models = []
        for (role, model_id, version), items in sorted(role_groups.items()):
            totals = _sum_usage(items)
            feature_ids = {e.get("feature_id") for e in items}
            accepted_ids = {f["feature_id"] for f in features if f["accepted"]}
            accepted_feature_ids = feature_ids & accepted_ids
            accepted_items = [event for event in items if event.get("feature_id") in accepted_feature_ids]
            accepted_token_totals = (_sum_usage(accepted_items) if accepted_items else
                                     {field: None for field in TOKEN_FIELDS + ("ordinary_input_tokens",)})
            duration_values = sorted({f["feature_id"]: f["delivery_seconds"]["value"] for f in features
                                      if f["feature_id"] in feature_ids and f["accepted"] and
                                      f["delivery_seconds"]["value"] is not None}.values())
            credits, credits_complete = Decimal(0), bool(items)
            accepted_credits, accepted_credits_complete = Decimal(0), bool(accepted_items)
            rework_items = [event for event in items if event.get("rework") is True]
            rework_tokens = _sum_usage(rework_items) if rework_items else {field: None for field in TOKEN_FIELDS + ("ordinary_input_tokens",)}
            for event in items:
                price, _ = _price(event, rate_entries, "estimated_credits")
                if price is None: credits_complete = False
                else: credits += Decimal(price)
            for event in accepted_items:
                price, _ = _price(event, rate_entries, "estimated_credits")
                if price is None: accepted_credits_complete = False
                else: accepted_credits += Decimal(price)
            affected_feature_ids = {feature["feature_id"] for feature in features if feature.get("token_integrity_unknown")}
            comparison_integrity_unknown = token_integrity_unknown or bool(feature_ids & affected_feature_ids)
            if comparison_integrity_unknown:
                totals = {field: None for field in totals}
                accepted_token_totals = {field: None for field in accepted_token_totals}
                rework_tokens = {field: None for field in rework_tokens}
                credits_complete = accepted_credits_complete = False
            unit_tokens = {field: _metric(
                str(Decimal(value) / Decimal(len(accepted_feature_ids))) if value is not None and accepted_feature_ids else None,
                "tokens/accepted-feature", "derived" if value is not None and accepted_feature_ids else "unknown",
                None if value is not None and accepted_feature_ids else "no_complete_accepted_feature_sample")
                for field, value in accepted_token_totals.items()}
            models.append({"role": role, "model_id": model_id, "model_version": version,
                           "feature_samples": len(feature_ids),
                           "accepted_samples": len(feature_ids & accepted_ids),
                           "total_tokens": _metric(totals["total_tokens"], "tokens", "exact" if totals["total_tokens"] is not None else "unknown"),
                           "estimated_credits": _metric(str(credits) if credits_complete else None, "Credits", "estimated" if credits_complete else "unknown", None if credits_complete else "official_rate_missing"),
                           "tokens_per_accepted_feature": unit_tokens,
                           "estimated_credits_per_accepted_feature": _metric(
                               str(accepted_credits / Decimal(len(accepted_feature_ids)))
                               if accepted_credits_complete and accepted_feature_ids else None,
                               "Credits/accepted-feature",
                               "derived" if accepted_credits_complete and accepted_feature_ids else "unknown",
                               None if accepted_credits_complete and accepted_feature_ids else "accepted_feature_cost_or_rate_missing"),
                           "delivery_seconds_samples": duration_values,
                           "delivery_seconds_median": statistics.median(duration_values) if duration_values else None,
                           "delivery_seconds_range": [duration_values[0], duration_values[-1]] if duration_values else None,
                           "rework_total_tokens": _metric(rework_tokens["total_tokens"], "tokens", "exact" if rework_tokens["total_tokens"] is not None else "unknown")})
        roles = {model["role"] for model in models}
        complete = (quality_id is not None and {"Luna", "Sol", "Astra"}.issubset(roles)
                    and all(feature["accepted"] for feature in features))
        reports.append({"comparison_id": comparison_id, "quality_standard_id": quality_id,
                        "status": "three_role_input_present" if complete else "incomplete_comparison",
                        "models": models,
                        "claim_limit": "Input grouping only; common requirements, blind quality, and trial controls require independent evidence."})
    return reports


def _sum_usage(items):
    result = {}
    for field in TOKEN_FIELDS:
        values = [item["usage"].get(field) for item in items]
        result[field] = sum(values) if values and all(v is not None for v in values) else None
    inp, cached = result["input_tokens"], result["cached_input_tokens"]
    result["ordinary_input_tokens"] = inp - cached if inp is not None and cached is not None else None
    return result


def _deduplicate(events):
    responses, cumulative, estimates, other = {}, {}, {}, []
    duplicates = 0
    conflicts = []
    bad_responses, bad_cumulative, bad_estimates = set(), set(), set()
    for event in events:
        kind = event["kind"]
        if kind == "response_usage":
            key = (event.get("provider", "unknown"), event.get("response_id"))
            previous = responses.get(key)
            if previous is None:
                responses[key] = event
            elif previous["usage"] == event["usage"] and previous.get("timestamp_parsed") == event.get("timestamp_parsed"):
                if previous.get("includes_child_usage") != event.get("includes_child_usage"):
                    bad_responses.add(key)
                    conflicts.append(dict(kind="response_id_conflict", source=event["_source"], line=event["_line"]))
                    duplicates += 1
                    continue
                attribution_fields = ("session_id", "thread_id", "turn_id", "root_turn_id", "agent_id", "role",
                                     "parent_agent_id",
                                     "model_id", "model_version", "reasoning_effort", "speed", "task_id",
                                     "feature_id", "activity", "stage", "pr_number", "commit_sha",
                                     "rate_region", "rate_endpoint", "rate_plan", "service_tier",
                                     "cache_write_billing")
                changed = False
                for field in attribution_fields:
                    if previous.get(field) != event.get(field):
                        previous[field] = None
                        changed = True
                if changed:
                    conflicts.append(dict(kind="response_attribution_conflict", source=event["_source"], line=event["_line"]))
                duplicates += 1
            else:
                bad_responses.add(key)
                conflicts.append(dict(kind="response_id_conflict", source=event["_source"], line=event["_line"]))
        elif kind == "cumulative_usage":
            key = (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
                   event.get("agent_id"), event.get("model_id"), event.get("counter_id"))
            identity = (key, event.get("snapshot_id"))
            previous = cumulative.get(identity)
            if previous is None:
                cumulative[identity] = event
            elif {k: v for k, v in previous.items() if k not in ("_source", "_line")} == {k: v for k, v in event.items() if k not in ("_source", "_line")}:
                duplicates += 1
            else:
                bad_cumulative.add(identity)
                conflicts.append(dict(kind="snapshot_id_conflict", source=event["_source"], line=event["_line"]))
        elif kind == "provider_credit_estimate":
            key = (event.get("provider", "unknown"), event["estimate_id"])
            signature = tuple(event.get(field) for field in ("scope_id", "scope_type", "scope_set_id", "scope_non_overlapping", "credits_micros", "source_ref", "timestamp"))
            previous = estimates.get(key)
            if previous is None:
                estimates[key] = (signature, event)
            elif previous[0] == signature:
                duplicates += 1
            else:
                bad_estimates.add(key)
                conflicts.append(dict(kind="provider_estimate_conflict", source=event["_source"], line=event["_line"]))
        elif kind in ("credit_transaction", "quota_snapshot", "activity_observation"):
            other.append(event)
    other.extend(event for key, (_, event) in estimates.items() if key not in bad_estimates)
    return ([event for key, event in responses.items() if key not in bad_responses],
            [event for key, event in cumulative.items() if key not in bad_cumulative],
            other, duplicates, conflicts)


def _expand_cumulative(events):
    groups = defaultdict(list)
    for event in events:
        key = (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
               event.get("agent_id"), event.get("model_id"), event.get("counter_id"))
        groups[key].append(event)
    deltas, conflicts = [], []
    for key, items in groups.items():
        items.sort(key=lambda x: x["sequence"])
        if (any(left["sequence"] == right["sequence"] for left, right in zip(items, items[1:])) or
                any(left["timestamp_parsed"] > right["timestamp_parsed"] for left, right in zip(items, items[1:]))):
            conflicts.append(dict(kind="ambiguous_snapshot_order", source=items[0]["_source"], line=items[0]["_line"]))
            continue
        previous = None
        broken = False
        for item in items:
            if previous is None:
                if item.get("starts_at_zero") is True:
                    delta = dict(item)
                    delta["kind"] = "response_usage"
                    delta["response_id"] = _synthetic_counter_id(item)
                    delta["_counter_interval_start"] = item["timestamp_parsed"]
                    deltas.append(delta)
                previous = item
                continue
            before, current = previous["usage"], item["usage"]
            reset = item.get("reset") is True
            if reset:
                delta = dict(item)
                delta["usage"] = current
                delta["kind"] = "response_usage"
                delta["response_id"] = _synthetic_counter_id(item)
                delta["_counter_interval_start"] = item["timestamp_parsed"]
                deltas.append(delta)
                previous = item
                broken = False
                continue
            if broken:
                previous = item
                continue
            changed = {}
            for field in TOKEN_FIELDS:
                if current[field] is None or before[field] is None:
                    changed[field] = None
                elif current[field] < before[field]:
                    changed[field] = None
                else:
                    changed[field] = current[field] - before[field]
            if any(current[f] is not None and before[f] is not None and current[f] < before[f] for f in TOKEN_FIELDS):
                conflicts.append(dict(kind="unmarked_counter_decrease", source=item["_source"], line=item["_line"]))
                previous = item
                broken = True
                continue
            if ((changed["input_tokens"] is not None and changed["cached_input_tokens"] is not None and
                 changed["cached_input_tokens"] > changed["input_tokens"]) or
                (changed["output_tokens"] is not None and changed["reasoning_output_tokens"] is not None and
                 changed["reasoning_output_tokens"] > changed["output_tokens"]) or
                (changed["input_tokens"] is not None and changed["output_tokens"] is not None and
                 changed["total_tokens"] is not None and changed["total_tokens"] < changed["input_tokens"] + changed["output_tokens"])):
                conflicts.append(dict(kind="invalid_cumulative_subset_delta", source=item["_source"], line=item["_line"]))
                previous = item
                continue
            delta = dict(item)
            delta["usage"] = changed
            delta["kind"] = "response_usage"
            delta["response_id"] = _synthetic_counter_id(item)
            delta["_counter_interval_start"] = previous["timestamp_parsed"]
            for field in ("model_version", "role", "reasoning_effort", "speed", "turn_id", "root_turn_id",
                          "task_id", "feature_id", "activity", "stage", "pr_number", "commit_sha"):
                if previous.get(field) != item.get(field):
                    delta[field] = None
            deltas.append(delta)
            previous = item
    return deltas, conflicts


def _synthetic_counter_id(event):
    return f"counter-{event.get('counter_id')}-{event.get('snapshot_id')}-{event['_source']}-{event['_line']}"


def _resolve_token_overlaps(responses, cumulative_deltas):
    """Keep only proven-disjoint sources; ambiguous parent/child scopes become unknown."""
    entries = list(responses) + list(cumulative_deltas)
    roots = defaultdict(list)
    sessions = defaultdict(list)
    session_rootless_counts = defaultdict(int)
    cumulative_domains = defaultdict(list)
    for event in entries:
        session_scope = (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"))
        sessions[session_scope].append(event)
        turn = event.get("root_turn_id") or event.get("turn_id")
        if not event.get("root_turn_id"):
            session_rootless_counts[session_scope] += 1
        if turn:
            roots[(event.get("provider", "unknown"), turn)].append(event)
        if event.get("_counter_interval_start") is not None:
            cumulative_domains[(event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
                                event.get("agent_id"), event.get("model_id"))].append(event)
    excluded = set()
    conflicts = []
    parent_excluded = 0
    ambiguous_parent_scopes = set()
    # Two cumulative counter IDs in one token domain may be overlapping views;
    # absent an explicit disjoint-category contract, exclude the whole domain.
    for items in cumulative_domains.values():
        if len({item.get("counter_id") for item in items}) > 1:
            excluded.update(id(item) for item in items)
            conflicts.append(dict(kind="counter_domain_ambiguous", turn_id=None))
    for item in entries:
        if item.get("includes_child_usage") is not True:
            continue
        scope = (item.get("provider", "unknown"), item.get("session_id"), item.get("thread_id"))
        if scope in ambiguous_parent_scopes:
            continue
        turn = item.get("root_turn_id") or item.get("turn_id")
        scope_items = sessions[scope]
        related_count = len(scope_items) - 1
        unrooted_count = session_rootless_counts[scope]
        if related_count and (not turn or unrooted_count > 0):
            excluded.update(id(candidate) for candidate in scope_items)
            excluded.add(id(item))
            conflicts.append(dict(kind="parent_child_scope_ambiguous", turn_id=None))
            ambiguous_parent_scopes.add(scope)
    for (provider, turn), items in roots.items():
        sessions = {item.get("session_id") for item in items}
        if len(sessions) > 1:
            excluded.update(id(item) for item in items)
            conflicts.append(dict(kind="root_turn_cross_session_ambiguity", turn_id=turn))
            continue
        agents = {item.get("agent_id") for item in items}
        if len(agents) <= 1 and not any(item.get("includes_child_usage") is True for item in items):
            continue
        declared_parents = [item for item in items if item.get("includes_child_usage") is True]
        parent_sources = {(item.get("kind"), item.get("agent_id"), item.get("model_id"),
                           item.get("counter_id") if item.get("_counter_interval_start") is not None else item.get("response_id"))
                          for item in declared_parents}
        parent_ids = {id(item) for item in declared_parents}
        unknown_relations = any(item.get("includes_child_usage") is None and id(item) not in parent_ids for item in items)
        if declared_parents and len(parent_sources) == 1 and not unknown_relations:
            # The aggregate is authoritative; retain it and discard children/other views.
            parent_source = next(iter(parent_sources))
            def is_parent_source(item):
                source = (item.get("kind"), item.get("agent_id"), item.get("model_id"),
                          item.get("counter_id") if item.get("_counter_interval_start") is not None else item.get("response_id"))
                return source == parent_source
            discarded = [item for item in items if not is_parent_source(item)]
            parent_items = [item for item in items if is_parent_source(item)]
            child_items = [item for item in items if not is_parent_source(item)]
            parent_usage = _sum_usage(parent_items)
            child_usage = _sum_usage(child_items) if child_items else None
            if child_items and any(parent_usage[field] is None or child_usage[field] is None or parent_usage[field] < child_usage[field]
                                   for field in TOKEN_FIELDS):
                excluded.update(id(item) for item in items)
                conflicts.append(dict(kind="parent_aggregate_inconsistent", turn_id=turn))
                continue
            excluded.update(id(item) for item in discarded)
            parent_excluded += len(discarded)
            for item in items:
                if is_parent_source(item):
                    # Aggregate tokens contain child work; model attribution is unknown.
                    for field in ("agent_id", "role", "model_id", "model_version", "reasoning_effort", "speed"):
                        item[field] = None
        elif unknown_relations or declared_parents:
            excluded.update(id(item) for item in items)
            conflicts.append(dict(kind="parent_child_scope_ambiguous", turn_id=turn))
    kept_responses = [event for event in responses if id(event) not in excluded]
    kept_cumulative = [event for event in cumulative_deltas if id(event) not in excluded]
    return kept_responses, kept_cumulative, conflicts, parent_excluded


def _load_rates(path):
    if not path:
        return None, [], None
    doc = _load_single(path, SCHEMA_RATES)
    version = doc.get("version")
    entries = doc.get("entries", [])
    if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", version) or not isinstance(entries, list):
        raise MAEFError("rate snapshot requires version and entries")
    if len(entries) > MAX_RATE_ENTRIES:
        raise MAEFError(f"rate entry limit exceeded ({MAX_RATE_ENTRIES})")
    per_model = defaultdict(int)
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("kind") not in ("estimated_credits", "api_equivalent"):
            raise MAEFError("rate entries require kind=estimated_credits|api_equivalent")
        source_url = entry.get("source_url")
        try:
            parsed_source = urlsplit(source_url) if isinstance(source_url, str) else None
            valid_source = (parsed_source is not None and parsed_source.scheme == "https" and
                            parsed_source.hostname and not parsed_source.username and not parsed_source.password and
                            not parsed_source.query and not parsed_source.fragment and
                            len(source_url) <= 2048 and source_url.isprintable())
        except ValueError:
            valid_source = False
        if not valid_source:
            raise MAEFError("rate entries require an official HTTPS source_url")
        for field in ("provider", "service_tier", "model_id", "model_version", "reasoning_effort", "speed", "region", "endpoint", "plan"):
            _safe_label(entry.get(field), f"rate.{field}", optional=False)
        if not isinstance(entry.get("effective_from"), str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["effective_from"]):
            raise MAEFError("rate entries require effective_from")
        per_model[entry["model_id"]] += 1
        if per_model[entry["model_id"]] > MAX_RATES_PER_MODEL:
            raise MAEFError(f"rate variants per model exceed {MAX_RATES_PER_MODEL}")
        try:
            datetime.strptime(entry["effective_from"], "%Y-%m-%d")
        except ValueError as exc:
            raise MAEFError("effective_from must be a valid YYYY-MM-DD date") from exc
        if "effective_until" in entry and entry["effective_until"] is not None:
            if not isinstance(entry["effective_until"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["effective_until"]):
                raise MAEFError("effective_until must be YYYY-MM-DD when supplied")
            try:
                datetime.strptime(entry["effective_until"], "%Y-%m-%d")
            except ValueError as exc:
                raise MAEFError("effective_until must be a valid YYYY-MM-DD date") from exc
            if entry["effective_until"] <= entry["effective_from"]:
                raise MAEFError("effective_until must be later than effective_from")
        if entry.get("kind") == "api_equivalent" and entry.get("currency") != "USD":
            raise MAEFError("API-equivalent rates must declare currency=USD")
        if entry.get("kind") == "estimated_credits" and entry.get("currency") != "Credits":
            raise MAEFError("estimated Credits rates must declare currency=Credits")
        if not isinstance(entry.get("rates"), dict):
            raise MAEFError("rate entry rates must be an object")
        if entry.get("unit") != "token" or entry.get("quantity_base") != 1_000_000:
            raise MAEFError("rate entries currently require unit=token and quantity_base=1000000")
        allowed_rate_fields = {"input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens"}
        if set(entry["rates"]) - allowed_rate_fields:
            raise MAEFError("rate entry contains an unsupported token category")
        for field, rate in entry["rates"].items():
            if len(str(rate)) > 64:
                raise MAEFError(f"rate value too long for {field}")
            try:
                value = Decimal(str(rate))
            except InvalidOperation as exc:
                raise MAEFError(f"invalid rate for {field}") from exc
            if not value.is_finite() or value < 0 or value.adjusted() > 12 or value.adjusted() < -30:
                raise MAEFError(f"invalid rate for {field}")
    digest = hashlib.sha256(json.dumps(doc, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return version, entries, digest


_PRIVATE_LABELS = {"session_id", "thread_id", "turn_id", "root_turn_id", "response_id", "counter_id",
                   "snapshot_id", "transaction_id", "quota_id", "estimate_id", "scope_id", "scope_set_id",
                   "source_ref", "task_id", "feature_id", "acceptance_ref", "event_id", "agent_id",
                   "commit_sha", "comparison_id", "quality_standard_id", "provider"}


def _anonymize_report(value, key=None):
    if isinstance(value, dict):
        return {name: _anonymize_report(item, name) for name, item in value.items()}
    if isinstance(value, list):
        return [_anonymize_report(item, key) for item in value]
    if isinstance(value, str) and key in _PRIVATE_LABELS and value not in ("unknown", "unavailable"):
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
        return f"anon-{digest}"
    return value


def _rate_index(entries):
    result = defaultdict(list)
    for entry in entries:
        result[(entry["kind"], entry["model_id"])].append(entry)
    return result


def _price(event, entries, kind):
    if not entries:
        return None, "no_verified_rate"
    date = event["timestamp_parsed"].date().isoformat()
    match = []
    candidates = entries.get((kind, event.get("model_id")), []) if isinstance(entries, dict) else entries
    for entry in candidates:
        # A rate applies only when every declared billing dimension is observed
        # and exactly matches; no alias, default plan, region, or mode is guessed.
        scope_matches = all(event.get(event_field) == entry[rate_field] for event_field, rate_field in (
            ("provider", "provider"), ("service_tier", "service_tier"),
            ("model_version", "model_version"), ("reasoning_effort", "reasoning_effort"),
            ("speed", "speed"), ("rate_region", "region"), ("rate_endpoint", "endpoint"),
            ("rate_plan", "plan")))
        if not scope_matches:
            continue
        if entry["effective_from"] > date or (entry.get("effective_until") and date >= entry["effective_until"]):
            continue
        match.append(entry)
    if len(match) != 1:
        return None, "missing_or_ambiguous_rate"
    entry = match[0]
    subtotal = Decimal(0)
    found = False
    usage = event["usage"]
    if usage.get("input_tokens") is None or usage.get("cached_input_tokens") is None or usage.get("output_tokens") is None:
        return None, "incomplete_input_or_output_usage"
    input_tokens = usage.get("input_tokens")
    cached_tokens = usage.get("cached_input_tokens")
    ordinary_tokens = input_tokens - cached_tokens if input_tokens is not None and cached_tokens is not None else None
    quantities = {
        "input_tokens": ordinary_tokens,
        "cached_input_tokens": usage.get("cached_input_tokens"),
        "output_tokens": usage.get("output_tokens"),
    }
    cache_write = usage.get("cache_write_input_tokens")
    if (cache_write is None and
            (event.get("cache_write_billing") == "additional" or
             "cache_write_input_tokens" in entry["rates"])):
        return None, "missing_usage:cache_write_input_tokens"
    if cache_write not in (None, 0):
        write_basis = event.get("cache_write_billing")
        if write_basis not in ("additional", "included"):
            return None, "cache_write_billing_semantics_unknown"
        if write_basis == "additional":
            quantities["cache_write_input_tokens"] = cache_write
    for field, quantity in quantities.items():
        rate = entry["rates"].get(field)
        if rate is None:
            if quantity not in (None, 0):
                return None, f"missing_rate:{field}"
            continue
        if quantity is None:
            return None, f"missing_usage:{field}"
        subtotal += Decimal(quantity) * Decimal(str(rate)) / Decimal("1000000")
        found = True
    return (str(subtotal), None) if found else (None, "no_rate_components")


def _metric(value, unit, status, reason=None, *, scope="explicit_input", method="deterministic", evidence_ref=None):
    return dict(value=value, unit=unit, status=status, scope=scope, method=method,
                reason=reason, evidence_ref=evidence_ref)


def _event_refs(items):
    refs = sorted({(event["_source"], event["_line"]) for event in items})
    return {"records": [f"source_{source + 1}:line_{line}" for source, line in refs[:20]],
            "truncated": len(refs) > 20}


def report(sources, *, links=None, rates=None, group_by=None, start=None, until=None,
           source_conflicts=None):
    if not sources:
        raise MAEFError("at least one explicit --source is required")
    events, read_count = _load_events(sources)
    feature_bounds = _apply_links(events, links)
    rate_version, rate_entries, rate_digest = _load_rates(rates)
    rate_index = _rate_index(rate_entries)
    start_dt = _utc(start, "--from") if start else None
    until_dt = _utc(until, "--until") if until else None
    if start_dt and until_dt and start_dt >= until_dt:
        raise MAEFError("--from must be earlier than --until")
    in_window = [e for e in events if (start_dt is None or e["timestamp_parsed"] >= start_dt)
                 and (until_dt is None or e["timestamp_parsed"] < until_dt)]
    responses_all, cumulative_all, other_all, duplicates, conflicts = _deduplicate(events)
    if source_conflicts:
        for conflict in source_conflicts:
            if not isinstance(conflict, dict) or not isinstance(conflict.get("kind"), str):
                raise MAEFError("source conflicts must be objects with a text kind")
            conflicts.append(dict(conflict))
    cumulative_deltas, counter_conflicts = _expand_cumulative(cumulative_all)
    conflicts.extend(counter_conflicts)
    in_period = lambda e: (start_dt is None or e["timestamp_parsed"] >= start_dt) and (until_dt is None or e["timestamp_parsed"] < until_dt)
    responses = [e for e in responses_all if in_period(e)]
    cumulative = [e for e in cumulative_all if in_period(e)]
    cumulative_in_period = [e for e in cumulative_deltas if in_period(e)]
    window_conflicts = []
    uncovered_counters = set()
    if start_dt is not None:
        snapshot_groups = defaultdict(list)
        for event in cumulative_all:
            identity = (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
                       event.get("agent_id"), event.get("model_id"), event.get("counter_id"))
            snapshot_groups[identity].append(event)
        for identity, snapshots in snapshot_groups.items():
            snapshots.sort(key=lambda event: event["sequence"])
            first = snapshots[0]
            if first["timestamp_parsed"] > start_dt and (until_dt is None or first["timestamp_parsed"] < until_dt):
                uncovered_counters.add(identity)
                window_conflicts.append(dict(kind="cumulative_window_boundary_unresolved",
                                             source=first["_source"], line=first["_line"]))
        for event in cumulative_in_period:
            interval_start = event.get("_counter_interval_start")
            changed_across_boundary = any(value is None or value != 0 for value in event["usage"].values())
            identity = (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
                        event.get("agent_id"), event.get("model_id"), event.get("counter_id"))
            crosses_start = (interval_start is not None and interval_start < start_dt <= event["timestamp_parsed"])
            if (changed_across_boundary and crosses_start and identity not in uncovered_counters):
                window_conflicts.append(dict(kind="cumulative_window_boundary_unresolved",
                                             source=event["_source"], line=event["_line"]))
            if identity in uncovered_counters:
                event["usage"] = {field: None for field in TOKEN_FIELDS}
    if until_dt is not None:
        for event in cumulative_deltas:
            interval_start = event.get("_counter_interval_start")
            identity = (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
                        event.get("agent_id"), event.get("model_id"), event.get("counter_id"))
            if interval_start is not None and interval_start < until_dt <= event["timestamp_parsed"]:
                uncovered_counters.add(identity)
                window_conflicts.append(dict(kind="cumulative_window_boundary_unresolved",
                                             source=event["_source"], line=event["_line"]))
        for event in cumulative_in_period:
            identity = (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
                        event.get("agent_id"), event.get("model_id"), event.get("counter_id"))
            if identity in uncovered_counters:
                event["usage"] = {field: None for field in TOKEN_FIELDS}
    conflicts.extend(window_conflicts)
    responses, cumulative_in_period, overlap_conflicts, excluded_parent_children = _resolve_token_overlaps(responses, cumulative_in_period)
    conflicts.extend(overlap_conflicts)
    def token_scope(event):
        return (event.get("provider", "unknown"), event.get("session_id"), event.get("thread_id"),
                event.get("agent_id"), event.get("model_id"))
    response_groups = defaultdict(list)
    for event in responses:
        response_groups[token_scope(event)].append(event)
    cumulative_groups = defaultdict(list)
    for event in cumulative_in_period:
        cumulative_groups[token_scope(event)].append(event)
    cumulative_present = {token_scope(event) for event in cumulative if event["kind"] == "cumulative_usage"}
    cumulative_snapshot_by_scope = {}
    for event in cumulative:
        cumulative_snapshot_by_scope.setdefault(token_scope(event), event)
    excluded_overlap = 0
    for scope in response_groups.keys() & cumulative_present:
        response_items = response_groups[scope]
        cumulative_items = cumulative_groups.get(scope, [])
        response_total = _sum_usage(response_items)
        cumulative_total = _sum_usage(cumulative_items) if cumulative_items else None
        same_counter = len({item.get("counter_id") for item in cumulative_items}) == 1
        exact_vectors = (cumulative_total is not None and all(response_total.get(field) is not None and
                         cumulative_total.get(field) is not None and response_total[field] == cumulative_total[field]
                         for field in TOKEN_FIELDS))
        if not same_counter or not exact_vectors:
            snapshot = cumulative_snapshot_by_scope[scope]
            conflicts.append(dict(kind="response_cumulative_coverage_unproven",
                                  source=snapshot["_source"], line=snapshot["_line"]))
        else:
            excluded_overlap += len(cumulative_items)
    kept_cumulative = [event for event in cumulative_in_period
                       if token_scope(event) not in response_groups or token_scope(event) not in cumulative_present]
    token_events = responses + kept_cumulative
    other = [e for e in other_all if in_period(e)]
    token_conflict_kinds = {"response_id_conflict", "snapshot_id_conflict", "ambiguous_snapshot_order",
                            "unmarked_counter_decrease", "invalid_cumulative_subset_delta",
                            "root_turn_cross_session_ambiguity", "parent_child_scope_ambiguous",
                            "parent_aggregate_inconsistent", "counter_domain_ambiguous",
                            "cumulative_window_boundary_unresolved", "response_cumulative_coverage_unproven",
                            "codex_native_initial_baseline", "codex_native_snapshot_mismatch"}
    token_integrity_unknown = any(item.get("kind") in token_conflict_kinds for item in conflicts)
    dimensions = group_by if group_by is not None else ["role", "model_id", "model_version", "reasoning_effort", "speed", "session_id"]
    if not isinstance(dimensions, (list, tuple)) or not dimensions or any(not isinstance(d, str) for d in dimensions):
        raise MAEFError("--group-by must contain text dimensions")
    aliases = {"model": "model_id", "version": "model_version", "session": "session_id"}
    dimensions = [aliases.get(d, d) for d in dimensions]
    valid_dims = set(DIMENSIONS) | {"model_id"}
    if not dimensions or any(d not in valid_dims for d in dimensions):
        raise MAEFError("unsupported --group-by dimension")
    groups = defaultdict(list)
    for e in token_events:
        key = tuple(e.get(d) if e.get(d) is not None else "unknown" for d in dimensions)
        groups[key].append(e)
    if len(groups) > MAX_GROUPS:
        raise MAEFError(f"group limit exceeded ({MAX_GROUPS})")
    group_rows = []
    api_total = Decimal(0)
    api_complete = True
    for key, items in sorted(groups.items(), key=lambda pair: tuple(str(v) for v in pair[0])):
        usage = _sum_usage(items)
        evidence = _event_refs(items)
        api_values = []
        credit_values = []
        api_group_complete = credit_group_complete = bool(items)
        for event in items:
            api, api_reason = _price(event, rate_index, "api_equivalent")
            credit, credit_reason = _price(event, rate_index, "estimated_credits")
            if api is None:
                api_complete = False
                api_group_complete = False
            else:
                api_values.append(Decimal(api)); api_total += Decimal(api)
            if credit is not None:
                credit_values.append(Decimal(credit))
            else:
                credit_group_complete = False
        group_rows.append({
            "dimensions": dict(zip(dimensions, key)),
            "events": len(items),
            "tokens": {f: _metric(None if token_integrity_unknown else v, "tokens", "unknown" if token_integrity_unknown else ("exact" if v is not None else "unknown"), "source_integrity_conflict" if token_integrity_unknown else (None if v is not None else "field_missing"), evidence_ref=evidence) for f, v in usage.items()},
            "estimated_credits": _metric(str(sum(credit_values)) if credit_group_complete and not token_integrity_unknown else None, "Credits", "estimated" if credit_group_complete and not token_integrity_unknown else "unknown", None if credit_group_complete and not token_integrity_unknown else "official_rate_or_usage_missing_or_source_conflict", evidence_ref=evidence),
            "api_equivalent": _metric(str(sum(api_values)) if api_group_complete and not token_integrity_unknown else None, "USD", "estimated" if api_group_complete and not token_integrity_unknown else "unknown", None if api_group_complete and not token_integrity_unknown else "official_rate_or_usage_missing_or_source_conflict", evidence_ref=evidence),
        })
    transactions = {}
    provider_estimates = []
    bad_transactions = set()
    quota_events = []
    for event in other:
        if event["kind"] == "credit_transaction":
            key = (event.get("provider", "unknown"), event["transaction_id"])
            signature = (event["credits_micros"], event["source_ref"], event["timestamp_parsed"])
            existing = transactions.get(key)
            if existing is None:
                transactions[key] = signature
            elif existing != signature:
                bad_transactions.add(key)
                conflicts.append(dict(kind="transaction_id_conflict", source=event["_source"], line=event["_line"]))
        elif event["kind"] == "quota_snapshot":
            quota_events.append(event)
        elif event["kind"] == "provider_credit_estimate":
            provider_estimates.append(event)
    quota_candidates = defaultdict(list)
    for event in quota_events:
        key = (event.get("provider", "unknown"), event["quota_id"], event["window"])
        quota_candidates[key].append(event)
    quota = {}
    for key, items in quota_candidates.items():
        latest_time = max(event["timestamp_parsed"] for event in items)
        latest = [event for event in items if event["timestamp_parsed"] == latest_time]
        signatures = {(event["used"], event["limit"], event["unit"]) for event in latest}
        if len(signatures) != 1:
            conflicts.append(dict(kind="quota_snapshot_conflict", source=latest[0]["_source"], line=latest[0]["_line"]))
            continue
        quota[key] = (latest_time, next(iter(signatures)))
    actual_credits = sum(value[0] for key, value in transactions.items() if key not in bad_transactions)
    activities = _activity_summary(other, token_events)
    complete_events = [event for event in token_events
                       if all(value is not None for value in event["usage"].values())]
    coverage = {
        "records_read": read_count, "records_in_window": len(in_window), "response_records": len(responses),
        "cumulative_snapshots": len(cumulative), "cumulative_deltas_used": len(kept_cumulative),
        "selected_token_records": len(token_events), "complete_selected_token_records": len(complete_events),
        "record_coverage_ratio": (len(complete_events) / len(token_events)) if token_events else None,
        "duplicates_removed": duplicates, "conflicts": conflicts, "overlapping_cumulative_excluded": excluded_overlap,
        "parent_selected_excluded_child_or_duplicate_views": excluded_parent_children,
        "unattributed_token_records": sum(1 for e in token_events if all(e.get(x) is None for x in ("task_id", "feature_id"))),
        "unknown_model_records": sum(1 for e in token_events if not e.get("model_id") or not e.get("model_version")),
        "token_scope": "partial" if token_integrity_unknown or any(any(v is None for v in e["usage"].values()) for e in token_events) else "observed_events",
    }
    totals = _sum_usage(token_events) if token_events else {field: None for field in TOKEN_FIELDS + ("ordinary_input_tokens",)}
    if token_integrity_unknown:
        totals = {field: None for field in totals}
    token_evidence = _event_refs(token_events)
    totals = {k: _metric(v, "tokens", "exact" if v is not None else "unknown", None if v is not None else "no_complete_source", evidence_ref=token_evidence) for k, v in totals.items()}
    # This is explicitly a subtotal of complete, selected records; it must never
    # be mistaken for the report total. Global integrity conflicts suppress it.
    known_rows = complete_events if not token_integrity_unknown else []
    known_values = _sum_usage(known_rows) if known_rows else {field: None for field in TOKEN_FIELDS + ("ordinary_input_tokens",)}
    totals["known_subtotal"] = {
        field: _metric(value, "tokens", "partial_observed" if value is not None else "unknown",
                       "complete_selected_records_only" if value is not None else "source_integrity_or_no_complete_records",
                       evidence_ref=_event_refs(known_rows))
        for field, value in known_values.items()
    }
    token_total = totals["total_tokens"]["value"]
    estimated_credits = [row["estimated_credits"]["value"] for row in group_rows if row["estimated_credits"]["value"] is not None]
    estimated_complete = bool(group_rows) and len(estimated_credits) == len(group_rows)
    provider_scopes = {(e.get("scope_type"), e.get("scope_set_id")) for e in provider_estimates}
    provider_scope_ids = [(e.get("scope_type"), e.get("scope_id")) for e in provider_estimates]
    provider_conflicted = any(item.get("kind") == "provider_estimate_conflict" for item in conflicts)
    provider_complete = (bool(provider_estimates) and not provider_conflicted and len(provider_scopes) == 1 and
                        len(set(provider_scope_ids)) == len(provider_scope_ids))
    if len(provider_estimates) > 1:
        scope_sets = {e.get("scope_set_id") for e in provider_estimates}
        provider_complete = (provider_complete and len(scope_sets) == 1 and None not in scope_sets
                             and all(e.get("scope_non_overlapping") is True for e in provider_estimates))
    provider_total = sum(e["credits_micros"] for e in provider_estimates) if provider_complete else None
    rate_estimate_metric = _metric(str(sum(Decimal(x) for x in estimated_credits)) if estimated_complete else None,
                                   "Credits", "estimated" if estimated_complete else "unknown", None if estimated_complete else "official_rate_missing_or_partial_coverage", evidence_ref=token_evidence)
    provider_estimate_metric = _metric(str(Decimal(provider_total) / Decimal(1_000_000)) if provider_complete else None,
                                       "Credits", "provider_reported_estimate" if provider_complete else "unknown",
                                       None if provider_complete else "missing_or_overlapping_provider_estimate_scope",
                                       evidence_ref=_event_refs(provider_estimates))
    # Provider estimates remain separately attributable until explicit scope
    # coverage can prove they match the Token report window and selected events.
    selected_estimate = rate_estimate_metric
    totals.update({
        "estimated_credits": selected_estimate,
        "provider_estimated_credits": provider_estimate_metric,
        "rate_estimated_credits": rate_estimate_metric,
        "actual_credits": _metric(str(Decimal(actual_credits) / Decimal(1_000_000)) if transactions and not bad_transactions else None, "Credits", "source_reported_settled" if transactions and not bad_transactions else "unknown", None if transactions and not bad_transactions else "missing_or_conflicting_settled_transactions", evidence_ref=_event_refs([e for e in other if e["kind"] == "credit_transaction"])),
        "api_equivalent": _metric(str(api_total) if token_events and api_complete and not token_integrity_unknown else None, "USD", "estimated" if token_events and api_complete and not token_integrity_unknown else "unknown", None if token_events and api_complete and not token_integrity_unknown else "official_rate_or_usage_missing_or_source_conflict", evidence_ref=token_evidence),
        "subscription_quota": [{"provider": k[0], "quota_id": k[1], "window": k[2], "unit": v[1][2], "used": v[1][0], "limit": v[1][1], "as_of": v[0].isoformat()} for k, v in sorted(quota.items())],
        "token_total": token_total,
    })
    feature_rows = _feature_reports(features=feature_bounds, events=token_events, rate_entries=rate_index,
                                    token_integrity_unknown=token_integrity_unknown,
                                    report_start=start_dt, report_until=until_dt)
    comparison_rows = _comparison_reports(feature_rows, token_events, rate_index, feature_bounds,
                                          token_integrity_unknown=token_integrity_unknown)
    result = {"report_version": 1, "sources": [f"source_{index + 1}" for index, _ in enumerate(sources)],
            "window": {"from": start_dt.isoformat() if start_dt else None, "until": until_dt.isoformat() if until_dt else None},
            "rate_snapshot": {"version": rate_version, "sha256": rate_digest, "entries": len(rate_entries),
                              "sources": sorted({f"https://{urlsplit(entry['source_url']).hostname}/" for entry in rate_entries}),
                              "provenance": "declared_source_not_fetched_or_independently_verified"}, "group_by": dimensions,
            "groups": group_rows, "features": feature_rows, "comparisons": comparison_rows,
            "activities": activities,
            "totals": totals, "coverage": coverage,
            "warnings": ["Input schema is MAEF normalized v1; native host log compatibility is not verified.",
                          "Credits, settled charges, API-equivalent fees, and quota are separate measures."]}
    return _anonymize_report(result)


def render_text(result):
    totals = result["totals"]
    lines = ["MAEF usage report (offline)", "Group by: " + ", ".join(result["group_by"])]
    discovery = result.get("discovery")
    if isinstance(discovery, dict):
        lines.append("Codex discovery: " +
                     f"{discovery.get('rollouts_selected', 0)} rollout(s) selected; " +
                     f"{discovery.get('unsupported_versions', 0)} unsupported version(s); " +
                     f"{discovery.get('ambiguous_rollouts', 0)} ambiguous path(s)")
    completeness = result.get("source_completeness")
    if isinstance(completeness, dict):
        lines.append(f"source_completeness: {completeness.get('status', 'unknown')}")
    for field in ("ordinary_input_tokens", "cached_input_tokens", "cache_write_input_tokens",
                  "output_tokens", "reasoning_output_tokens", "total_tokens",
                  "estimated_credits", "actual_credits", "api_equivalent"):
        item = totals.get(field)
        if item:
            value = item["value"] if item["value"] is not None else "unknown"
            lines.append(f"{field}: {value} {item['unit']} [{item['status']}]")
            if item["value"] is None and item.get("reason"):
                lines.append(f"  unknown_reason: {item['reason']}")
    subtotal = totals.get("known_subtotal", {})
    for field, item in subtotal.items():
        if item.get("value") is not None:
            detail = ("complete selected records only" if item.get("reason") == "complete_selected_records_only"
                      else item.get("reason") or "partial observed")
            lines.append(f"known_subtotal.{field}: {item['value']} {item['unit']} [partial_observed; {detail}]")
    lines.append(f"coverage: {result['coverage'].get('complete_selected_token_records', 0)}/"
                 f"{result['coverage'].get('selected_token_records', 0)} complete selected token records; "
                 f"ratio={result['coverage'].get('record_coverage_ratio')}")
    provider_credits = totals.get("provider_estimated_credits")
    if provider_credits:
        value = provider_credits["value"] if provider_credits["value"] is not None else "unknown"
        lines.append(f"provider_estimated_credits: {value} {provider_credits['unit']} [{provider_credits['status']}]")
        if provider_credits["value"] is None and provider_credits.get("reason"):
            lines.append(f"  unknown_reason: {provider_credits['reason']}")
    for group in result["groups"]:
        label = ", ".join(f"{key}={value}" for key, value in group["dimensions"].items())
        total = group["tokens"]["total_tokens"]["value"]
        lines.append(f"group ({label}): total_tokens={total if total is not None else 'unknown'}")
    for feature in result.get("features", []):
        total = feature["tokens"]["total_tokens"]["value"]
        credits = feature["estimated_credits"]["value"]
        lines.append(f"feature {feature['feature_id']}: accepted={str(feature['accepted']).lower()} "
                     f"total_tokens={total if total is not None else 'unknown'} "
                     f"estimated_credits={credits if credits is not None else 'unknown'} "
                     f"delivery_seconds={feature['delivery_seconds']['value'] if feature['delivery_seconds']['value'] is not None else 'unknown'} "
                     f"rework_events={feature['rework']['events']}")
    for comparison in result.get("comparisons", []):
        lines.append(f"comparison {comparison['comparison_id']}: {comparison['status']} "
                     f"roles={','.join(model['role'] for model in comparison['models'])}")
    repeats = result.get("activities", {}).get("exact_repeat_candidates", {})
    for kind, count in repeats.items():
        lines.append(f"activity repeat candidates ({kind}): {count} [not judged waste]")
    for quota in result["totals"].get("subscription_quota", []):
        lines.append(f"quota {quota['quota_id']} [{quota['window']}]: {quota['used']}/"
                     f"{quota['limit'] if quota['limit'] is not None else 'unknown'} {quota['unit']}")
    lines.append(f"records={result['coverage']['records_read']} deduplicated={result['coverage']['duplicates_removed']} conflicts={len(result['coverage']['conflicts'])}")
    for warning in result["warnings"]:
        lines.append("warning: " + warning)
    return "\n".join(lines)
