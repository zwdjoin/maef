from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from maef.common import MAEFError
from maef import usage


class UsageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "events.jsonl"

    def write_events(self, events):
        self.source.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")

    @staticmethod
    def event(response_id, *, session="s1", model="m1", role="Luna", at="2026-12-01T00:00:00Z",
              usage_fields=None, **extra):
        usage_fields = usage_fields or dict(input_tokens=120, cached_input_tokens=40,
                                             cache_write_input_tokens=0, output_tokens=50,
                                             reasoning_output_tokens=15, total_tokens=170)
        return dict(schema=usage.SCHEMA_EVENT, kind="response_usage", provider="codex", response_id=response_id,
                    timestamp=at, session_id=session, role=role, model_id=model, model_version="v1",
                    reasoning_effort="high", speed="standard", rate_region="test-region", service_tier="tier-1",
                    rate_endpoint="test-endpoint", rate_plan="test-plan", usage=usage_fields, **extra)

    def test_response_dedup_parent_child_and_token_subsets(self):
        parent = self.event("r1")
        child_duplicate = self.event("r1")
        self.write_events([parent, child_duplicate])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 170)
        self.assertEqual(result["totals"]["ordinary_input_tokens"]["value"], 80)
        self.assertEqual(result["totals"]["reasoning_output_tokens"]["value"], 15)
        self.assertEqual(result["coverage"]["duplicates_removed"], 1)
        self.assertEqual(result["groups"][0]["dimensions"]["role"], "Luna")

    def test_conflicting_response_id_is_excluded(self):
        one = self.event("same")
        two = self.event("same", usage_fields=dict(input_tokens=2, cached_input_tokens=0,
                       cache_write_input_tokens=0, output_tokens=1, reasoning_output_tokens=0, total_tokens=3))
        self.write_events([one, two])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertEqual(result["coverage"]["conflicts"][0]["kind"], "response_id_conflict")

    def test_unknown_total_is_not_rendered_as_known_subtotal(self):
        complete = self.event("r1")
        incomplete = self.event("r2", usage_fields=dict(input_tokens=10, cached_input_tokens=None,
            cache_write_input_tokens=0, output_tokens=1, reasoning_output_tokens=0, total_tokens=None))
        self.write_events([complete, incomplete])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertEqual(result["totals"]["total_tokens"]["status"], "unknown")
        self.assertEqual(result["totals"]["known_subtotal"]["total_tokens"]["value"], 170)
        self.assertEqual(result["totals"]["known_subtotal"]["total_tokens"]["status"], "partial_observed")
        self.assertEqual(result["coverage"]["record_coverage_ratio"], 0.5)
        text = usage.render_text(result)
        self.assertIn("total_tokens: unknown", text)
        self.assertIn("known_subtotal.total_tokens: 170", text)
        self.assertIn("complete selected records only", text)

    def test_response_child_inclusion_conflict_is_order_independent_and_unknown(self):
        first = self.event("same", includes_child_usage=True)
        second = self.event("same", includes_child_usage=False)
        for ordered in ([first, second], [second, first]):
            self.write_events(ordered)
            result = usage.report([self.source])
            self.assertIsNone(result["totals"]["total_tokens"]["value"])
            self.assertEqual([item["kind"] for item in result["coverage"]["conflicts"]], ["response_id_conflict"])

    def test_includes_child_usage_requires_actual_boolean(self):
        self.write_events([self.event("r1", includes_child_usage=1)])
        with self.assertRaises(MAEFError):
            usage.report([self.source])

    def test_response_and_cumulative_overlap_with_unmatched_counts_is_unknown(self):
        response = self.event("r1", thread_id="t", agent_id="a", usage_fields=dict(input_tokens=10,
            cached_input_tokens=0, cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=10))
        first = dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex", counter_id="c",
            snapshot_id="s0", sequence=0, starts_at_zero=True, session_id="s1", thread_id="t", agent_id="a",
            model_id="m1", model_version="v1", timestamp="2026-12-01T00:00:00Z",
            usage=dict(input_tokens=90, cached_input_tokens=0, cache_write_input_tokens=0,
                output_tokens=0, reasoning_output_tokens=0, total_tokens=90))
        second = dict(first, snapshot_id="s1", sequence=1, timestamp="2026-12-01T00:02:00Z",
            usage=dict(input_tokens=110, cached_input_tokens=0, cache_write_input_tokens=0,
                output_tokens=0, reasoning_output_tokens=0, total_tokens=110), starts_at_zero=False)
        self.write_events([response, first, second])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("response_cumulative_coverage_unproven", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_conflicting_record_makes_independent_residual_unknown(self):
        one = self.event("same")
        two = self.event("same", usage_fields=dict(input_tokens=2, cached_input_tokens=0,
                       cache_write_input_tokens=0, output_tokens=1, reasoning_output_tokens=0, total_tokens=3))
        independent = self.event("independent", usage_fields=dict(input_tokens=12, cached_input_tokens=0,
                             cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=12))
        self.write_events([one, two, independent])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertEqual(result["coverage"]["token_scope"], "partial")

    def test_response_identity_conflicting_model_version_is_not_attributed(self):
        one = self.event("same")
        two = self.event("same")
        two["model_version"] = "v2"
        self.write_events([one, two])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 170)
        self.assertEqual(result["coverage"]["conflicts"][0]["kind"], "response_attribution_conflict")
        self.assertEqual(result["coverage"]["unknown_model_records"], 1)

    def test_cumulative_snapshots_use_window_baseline_and_deduplicate(self):
        def snapshot(sid, amount, at):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                        counter_id="c1", snapshot_id=sid, sequence=ord(sid) - ord("a"), session_id="s1", thread_id="t1",
                        agent_id="a1", model_id="m1", model_version="v1", role="Luna", timestamp=at,
                        usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                                   output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        self.write_events([snapshot("a", 100, "2026-12-01T00:00:00Z"),
                           snapshot("b", 100, "2026-12-01T00:01:00Z"),
                           snapshot("c", 135, "2026-12-01T00:02:00Z")])
        result = usage.report([self.source], start="2026-12-01T00:01:00Z", until="2026-12-01T00:03:00Z")
        self.assertEqual(result["totals"]["total_tokens"]["value"], 35)

    def test_unmarked_counter_decrease_stays_unknown_until_explicit_reset(self):
        def snapshot(sid, amount, at, **extra):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                        counter_id="c1", snapshot_id=sid, sequence=int(sid[-1]), session_id="s1", thread_id="t1",
                        agent_id="a1", model_id="m1", model_version="v1", role="Luna", timestamp=at,
                        starts_at_zero=(sid == "s0"), usage=dict(input_tokens=amount, cached_input_tokens=0,
                        cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=amount), **extra)
        self.write_events([snapshot("s0", 100, "2026-12-01T00:00:00Z"),
                           snapshot("s1", 10, "2026-12-01T00:01:00Z"),
                           snapshot("s2", 20, "2026-12-01T00:02:00Z"),
                           snapshot("s3", 5, "2026-12-01T00:03:00Z", reset=True),
                           snapshot("s4", 12, "2026-12-01T00:04:00Z")])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertTrue(any(row["kind"] == "unmarked_counter_decrease" for row in result["coverage"]["conflicts"]))

    def test_cumulative_subset_delta_conflict_is_unknown_not_negative_exact(self):
        def snapshot(sid, inp, cached, at, starts=False):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id="c", snapshot_id=sid, sequence=int(sid), starts_at_zero=starts,
                session_id="s", thread_id="t", agent_id="a", model_id="m", model_version="v",
                timestamp=at, usage=dict(input_tokens=inp, cached_input_tokens=cached, cache_write_input_tokens=0,
                    output_tokens=0, reasoning_output_tokens=0, total_tokens=inp))
        self.write_events([snapshot("0", 100, 20, "2026-12-01T00:00:00Z", True),
                           snapshot("1", 150, 100, "2026-12-01T00:01:00Z")])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["ordinary_input_tokens"]["value"])
        self.assertIn("invalid_cumulative_subset_delta", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_response_and_cumulative_layers_are_not_added_together(self):
        response = self.event("r1", session="s1", model="m1")
        response.update(thread_id="t1", agent_id="a1")
        cumulative = dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
            counter_id="c1", snapshot_id="s0", sequence=0, starts_at_zero=True, session_id="s1",
            thread_id="t1", agent_id="a1", model_id="m1", model_version="v1", role="Luna",
            timestamp="2026-12-01T00:00:00Z", usage=dict(input_tokens=1000, cached_input_tokens=0,
            cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=1000))
        self.write_events([response, cumulative])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("response_cumulative_coverage_unproven", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_cumulative_model_version_transition_does_not_attribute_interval_to_new_version(self):
        def snapshot(snapshot_id, sequence, amount, version, at, starts=False):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex", counter_id="c",
                snapshot_id=snapshot_id, sequence=sequence, starts_at_zero=starts, session_id="s", thread_id="t",
                agent_id="a", model_id="m", model_version=version, role="Luna", timestamp=at,
                usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                    output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        self.write_events([snapshot("s0", 0, 90, "v1", "2026-12-01T00:00:00Z", True),
                           snapshot("s1", 1, 110, "v2", "2026-12-01T00:01:00Z")])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 110)
        grouped = {row["dimensions"]["model_version"]: row["tokens"]["total_tokens"]["value"]
                   for row in result["groups"]}
        self.assertEqual(grouped, {"v1": 90, "unknown": 20})

    def test_response_and_cumulative_layers_deduplicate_only_when_coverage_matches(self):
        response = self.event("r1", session="s1", model="m1")
        response.update(thread_id="t1", agent_id="a1")
        cumulative = dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
            counter_id="c1", snapshot_id="s0", sequence=0, starts_at_zero=True, session_id="s1",
            thread_id="t1", agent_id="a1", model_id="m1", model_version="v1", role="Luna",
            timestamp="2026-12-01T00:00:00Z", usage=dict(input_tokens=120, cached_input_tokens=40,
            cache_write_input_tokens=0, output_tokens=50, reasoning_output_tokens=15, total_tokens=170))
        self.write_events([response, cumulative])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 170)
        self.assertEqual(result["coverage"]["overlapping_cumulative_excluded"], 1)

    def test_parent_total_declared_to_include_child_is_not_added_to_child(self):
        child = self.event("child-response", session="s1", model="m-child", role="Sol", includes_child_usage=False)
        child["root_turn_id"] = "root-1"
        child["agent_id"] = "child-agent"
        parent = dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
            counter_id="parent-counter", snapshot_id="parent-s0", sequence=0, starts_at_zero=True,
            includes_child_usage=True, session_id="s1", thread_id="t1", root_turn_id="root-1",
            agent_id="parent-agent", model_id="m-parent", model_version="v1", role="Luna",
            timestamp="2026-12-01T00:00:00Z", usage=dict(input_tokens=1000, cached_input_tokens=40,
            cache_write_input_tokens=0, output_tokens=50, reasoning_output_tokens=15, total_tokens=1050))
        self.write_events([child, parent])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 1050)
        self.assertEqual(result["coverage"]["parent_selected_excluded_child_or_duplicate_views"], 1)
        self.assertEqual(result["groups"][0]["dimensions"]["model_id"], "unknown")

    def test_parent_total_is_retained_and_child_counters_are_excluded(self):
        def counter(counter_id, snapshot_id, agent, amount, *, parent, sequence):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id=counter_id, snapshot_id=snapshot_id, sequence=sequence,
                starts_at_zero=(snapshot_id.endswith("0")), includes_child_usage=parent,
                session_id="s1", thread_id="t1", turn_id="root-1", root_turn_id="root-1",
                agent_id=agent, model_id=f"m-{agent}", model_version="v1", role="Luna",
                timestamp=f"2026-12-01T00:0{sequence}:00Z",
                usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                           output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        self.write_events([counter("p", "p0", "parent", 90, parent=True, sequence=0),
                           counter("p", "p1", "parent", 90, parent=True, sequence=1),
                           counter("c1", "c10", "child1", 30, parent=False, sequence=0),
                           counter("c2", "c20", "child2", 20, parent=False, sequence=0)])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 90)
        self.assertEqual(result["groups"][0]["dimensions"]["role"], "unknown")

    def test_unknown_parent_child_relation_is_not_added(self):
        def counter(counter_id, agent, amount, at, starts_at_zero=False):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id=counter_id, snapshot_id=counter_id, sequence=0, starts_at_zero=starts_at_zero,
                session_id="s1", thread_id="t1", turn_id="root-1", root_turn_id="root-1",
                agent_id=agent, model_id=f"m-{agent}", model_version="v1", role="Luna",
                timestamp=at, usage=dict(input_tokens=amount, cached_input_tokens=0,
                    cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        self.write_events([counter("parent", "parent", 90, "2026-12-01T00:00:00Z", True),
                           counter("child", "child", 50, "2026-12-01T00:00:00Z", True)])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("parent_child_scope_ambiguous", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_parent_with_root_and_child_without_root_is_unknown(self):
        parent = self.event("parent", model="m-parent", agent_id="parent", root_turn_id="root",
            includes_child_usage=True, usage_fields=dict(input_tokens=90, cached_input_tokens=0,
                cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=90))
        child = self.event("child", model="m-child", agent_id="child", turn_id="child-turn",
            usage_fields=dict(input_tokens=10, cached_input_tokens=0, cache_write_input_tokens=0,
                output_tokens=0, reasoning_output_tokens=0, total_tokens=10))
        self.write_events([parent, child])
        self.assertIsNone(usage.report([self.source])["totals"]["total_tokens"]["value"])

    def test_parent_aggregate_smaller_than_child_is_unknown(self):
        parent = self.event("parent", model="m-parent", agent_id="parent", root_turn_id="root",
            turn_id="root", includes_child_usage=True, usage_fields=dict(input_tokens=90, cached_input_tokens=0,
                cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=90))
        child = self.event("child", model="m-child", agent_id="child", root_turn_id="root",
            turn_id="root", includes_child_usage=False, usage_fields=dict(input_tokens=120, cached_input_tokens=0,
                cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=120))
        unrelated = self.event("independent", session="another")
        self.write_events([parent, child, unrelated])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("parent_aggregate_inconsistent", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_multiple_cumulative_counter_ids_in_same_domain_are_unknown(self):
        def counter(counter_id, amount):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id=counter_id, snapshot_id=counter_id, sequence=0, starts_at_zero=True,
                session_id="s", thread_id="t", agent_id="a", model_id="m", model_version="v",
                timestamp="2026-12-01T00:00:00Z", usage=dict(input_tokens=amount, cached_input_tokens=0,
                    cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        unrelated = self.event("independent", session="another", model="m-other")
        self.write_events([counter("c1", 90), counter("c2", 90), unrelated])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("counter_domain_ambiguous", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_independent_roots_and_parent_without_child_view_remain_exact(self):
        events = []
        for index, total in ((1, 90), (2, 70)):
            events.append(dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id=f"parent-{index}", snapshot_id=f"snapshot-{index}", sequence=0,
                starts_at_zero=True, includes_child_usage=True, session_id="s", thread_id="t",
                root_turn_id=f"root-{index}", turn_id=f"root-{index}", agent_id=f"parent-{index}",
                model_id="parent-model", model_version="v1", role="Luna",
                timestamp=f"2026-12-01T00:0{index}:00Z", usage=dict(input_tokens=total,
                    cached_input_tokens=0, cache_write_input_tokens=0, output_tokens=0,
                    reasoning_output_tokens=0, total_tokens=total)))
        self.write_events(events)
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 160)

    def test_parent_with_child_flag_without_root_is_ambiguous_when_peer_exists(self):
        parent = self.event("parent", model="m-parent", agent_id="parent", includes_child_usage=True,
            usage_fields=dict(input_tokens=90, cached_input_tokens=0, cache_write_input_tokens=0,
                              output_tokens=0, reasoning_output_tokens=0, total_tokens=90))
        child = self.event("child", model="m-child", agent_id="child",
            usage_fields=dict(input_tokens=10, cached_input_tokens=0, cache_write_input_tokens=0,
                              output_tokens=0, reasoning_output_tokens=0, total_tokens=10))
        self.write_events([parent, child])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("parent_child_scope_ambiguous", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_response_parent_declared_to_include_child_is_retained(self):
        parent = self.event("parent-response", role="Luna", agent_id="parent", root_turn_id="root-1",
                            includes_child_usage=True,
                            usage_fields=dict(input_tokens=90, cached_input_tokens=0, cache_write_input_tokens=0,
                                output_tokens=0, reasoning_output_tokens=0, total_tokens=90))
        child = self.event("child-response", role="Sol", agent_id="child", root_turn_id="root-1",
                           includes_child_usage=False,
                           usage_fields=dict(input_tokens=50, cached_input_tokens=0, cache_write_input_tokens=0,
                               output_tokens=0, reasoning_output_tokens=0, total_tokens=50))
        self.write_events([parent, child])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 90)

    def test_repeated_root_across_sessions_is_unknown(self):
        first = self.event("r1", session="s1", root_turn_id="root-1")
        second = self.event("r2", session="s2", root_turn_id="root-1")
        self.write_events([first, second])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("root_turn_cross_session_ambiguity", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_cumulative_window_boundary_is_unknown(self):
        def snapshot(sid, amount, at):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id="c", snapshot_id=sid, sequence=int(sid), starts_at_zero=(sid == "0"),
                session_id="s", thread_id="t", agent_id="a", model_id="m", model_version="v",
                timestamp=at, usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                    output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        self.write_events([snapshot("0", 90, "2026-12-01T00:00:00Z"), snapshot("1", 110, "2026-12-01T00:02:00Z")])
        result = usage.report([self.source], start="2026-12-01T00:01:00Z", until="2026-12-01T00:03:00Z")
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("cumulative_window_boundary_unresolved", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_cumulative_window_without_leading_baseline_is_unknown(self):
        def snapshot(sid, amount, at):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id="c", snapshot_id=sid, sequence=int(sid), session_id="s", thread_id="t",
                agent_id="a", model_id="m", model_version="v", timestamp=at,
                usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                    output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        self.write_events([snapshot("0", 90, "2026-12-01T00:01:00Z"),
                           snapshot("1", 110, "2026-12-01T00:02:00Z")])
        result = usage.report([self.source], start="2026-12-01T00:00:00Z", until="2026-12-01T00:03:00Z")
        self.assertIsNone(result["totals"]["total_tokens"]["value"])
        self.assertIn("cumulative_window_boundary_unresolved", [item["kind"] for item in result["coverage"]["conflicts"]])

    def test_cumulative_window_start_and_until_cannot_split_unobserved_interval(self):
        def snapshot(sid, amount, at):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id="c", snapshot_id=sid, sequence=int(sid), starts_at_zero=(sid == "0"),
                session_id="s", thread_id="t", agent_id="a", model_id="m", model_version="v",
                timestamp=at, usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                    output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        self.write_events([snapshot("0", 90, "2026-12-01T00:00:00Z"),
                           snapshot("1", 110, "2026-12-01T02:00:00Z")])
        until = usage.report([self.source], until="2026-12-01T01:00:00Z")
        start = usage.report([self.source], start="2026-12-01T02:00:00Z", until="2026-12-01T03:00:00Z")
        self.assertIsNone(until["totals"]["total_tokens"]["value"])
        self.assertIsNone(start["totals"]["total_tokens"]["value"])

    def test_window_scoped_response_does_not_shadow_out_of_window_cumulative_baseline(self):
        def snapshot(sid, amount, at, starts=False):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex",
                counter_id="c", snapshot_id=sid, sequence=int(sid), starts_at_zero=starts,
                session_id="s", thread_id="t", agent_id="a", model_id="m", model_version="v",
                timestamp=at, usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                    output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        response = self.event("outside", session="s", model="m", at="2026-12-01T00:00:30Z",
                              usage_fields=dict(input_tokens=5, cached_input_tokens=0, cache_write_input_tokens=0,
                                  output_tokens=0, reasoning_output_tokens=0, total_tokens=5),
                              thread_id="t", agent_id="a")
        self.write_events([response, snapshot("0", 0, "2026-12-01T00:01:00Z", True),
                           snapshot("1", 12, "2026-12-01T00:02:00Z")])
        result = usage.report([self.source], start="2026-12-01T00:01:00Z", until="2026-12-01T00:03:00Z")
        self.assertEqual(result["totals"]["total_tokens"]["value"], 12)

    def test_unknown_model_costs_and_native_amounts_stay_separate(self):
        token = self.event("r1")
        token.pop("model_version")
        settled = dict(schema=usage.SCHEMA_EVENT, kind="credit_transaction", transaction_id="tx1",
                       status="settled", source_ref="synthetic-receipt-1", credits_micros=2_500_000,
                       timestamp="2026-12-01T00:01:00Z")
        quota = dict(schema=usage.SCHEMA_EVENT, kind="quota_snapshot", quota_id="q1", window="daily",
                     unit="subscription_credits",
                     used=7, limit=100, timestamp="2026-12-01T00:01:00Z")
        self.write_events([token, settled, quota])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["actual_credits"]["value"], "2.5")
        self.assertIsNone(result["totals"]["estimated_credits"]["value"])
        self.assertIsNone(result["totals"]["api_equivalent"]["value"])
        self.assertEqual(result["totals"]["subscription_quota"][0]["used"], 7)
        self.assertEqual(result["totals"]["subscription_quota"][0]["unit"], "subscription_credits")
        self.assertEqual(result["coverage"]["unknown_model_records"], 1)

    def test_credit_transaction_conflict_does_not_corrupt_token_scope(self):
        token = self.event("r1")
        first = dict(schema=usage.SCHEMA_EVENT, kind="credit_transaction", transaction_id="tx",
                     status="settled", source_ref="receipt-1", credits_micros=1_000_000,
                     timestamp="2026-12-01T00:01:00Z")
        second = dict(first, source_ref="receipt-2", credits_micros=2_000_000)
        self.write_events([token, first, second])
        result = usage.report([self.source])
        self.assertEqual(result["totals"]["total_tokens"]["value"], 170)
        self.assertEqual(result["coverage"]["token_scope"], "observed_events")
        self.assertIsNone(result["totals"]["actual_credits"]["value"])

    def test_provider_estimate_preferred_without_adding_rate_estimate(self):
        token = self.event("r1", thread_id="thread-1")
        estimate = dict(schema=usage.SCHEMA_EVENT, kind="provider_credit_estimate", provider="codex",
            estimate_id="est1", scope_id="thread-1", scope_type="thread", scope_set_id="query-1",
            scope_non_overlapping=True, source_ref="synthetic-native-thread-usage",
            credits_micros=2_000_000, timestamp="2026-12-01T00:01:00Z")
        self.write_events([token, estimate])
        result = usage.report([self.source])
        self.assertIsNone(result["totals"]["estimated_credits"]["value"])
        self.assertEqual(result["totals"]["provider_estimated_credits"]["value"], "2")
        self.assertEqual(result["totals"]["provider_estimated_credits"]["status"], "provider_reported_estimate")

    def test_official_rate_calculation_uses_versioned_snapshot(self):
        self.write_events([self.event("r1")])
        rates_path = self.root / "rates.json"
        rates_path.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "2026-12",
            "entries": [{"kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1", "model_version": "v1",
                "currency": "USD", "effective_from": "2026-01-01", "source_url": "https://example.invalid/rates",
                "reasoning_effort": "high", "speed": "standard", "region": "test-region",
                "endpoint": "test-endpoint", "plan": "test-plan",
                "unit": "token", "quantity_base": 1000000,
                "rates": {"input_tokens": "1", "cached_input_tokens": "0.1",
                          "cache_write_input_tokens": "0", "output_tokens": "2"}}]}), encoding="utf-8")
        result = usage.report([self.source], rates=rates_path)
        # Input and output use mutually declared categories; reasoning is an output subset.
        self.assertEqual(result["totals"]["api_equivalent"]["value"], "0.000184")
        self.assertEqual(result["rate_snapshot"]["version"], "2026-12")
        self.assertEqual(len(result["rate_snapshot"]["sha256"]), 64)
        self.assertEqual(result["rate_snapshot"]["sources"], ["https://example.invalid/"])

    def test_rate_scope_ambiguity_remains_unknown(self):
        self.write_events([self.event("r1")])
        rates_path = self.root / "rates.json"
        entry = {"kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1", "currency": "USD",
                 "effective_from": "2026-01-01", "source_url": "https://example.invalid/rates",
                 "model_version": "v1", "reasoning_effort": "high", "speed": "standard",
                 "region": "test-region", "endpoint": "test-endpoint", "plan": "test-plan",
                 "unit": "token", "quantity_base": 1000000,
                 "rates": {"input_tokens": "1", "cached_input_tokens": "1", "cache_write_input_tokens": "1", "output_tokens": "1"}}
        rates_path.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [entry, entry]}))
        result = usage.report([self.source], rates=rates_path)
        self.assertIsNone(result["totals"]["api_equivalent"]["value"])

    def test_missing_rate_dimensions_or_model_version_remain_unknown(self):
        event = self.event("r1")
        event.pop("rate_plan")
        self.write_events([event])
        rate = {"kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1", "model_version": "v1",
                "reasoning_effort": "high", "speed": "standard", "region": "test-region",
                "endpoint": "test-endpoint", "plan": "test-plan", "currency": "USD",
                "effective_from": "2026-01-01", "source_url": "https://example.invalid/rates",
                "unit": "token", "quantity_base": 1_000_000,
                "rates": {"input_tokens": "1", "cached_input_tokens": "1", "output_tokens": "1"}}
        rates = self.root / "rates.json"
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [rate]}))
        result = usage.report([self.source], rates=rates)
        self.assertIsNone(result["totals"]["api_equivalent"]["value"])
        event["rate_plan"] = "test-plan"
        event.pop("model_version")
        self.write_events([event])
        result = usage.report([self.source], rates=rates)
        self.assertIsNone(result["totals"]["api_equivalent"]["value"])

    def test_linking_is_exact_and_reports_feature_group(self):
        self.write_events([self.event("r1")])
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "links": [
            {"match": "response_id", "key": "r1", "task_id": "T1", "feature_id": "F1", "activity": "test"}]}))
        result = usage.report([self.source], links=links, group_by=["feature_id", "activity"])
        self.assertEqual(result["groups"][0]["dimensions"], {"feature_id": usage._anonymize_report("F1", "feature_id"), "activity": "test"})

    def test_accepted_feature_delivery_time_active_union_and_rework(self):
        self.write_events([self.event("before", agent_id="agent-1", at="2026-11-30T23:59:00Z"),
                           self.event("r1", agent_id="agent-1", at="2026-12-01T00:02:00Z"),
                           self.event("r2", agent_id="agent-2", at="2026-12-01T00:04:00Z"),
                           self.event("after", agent_id="agent-1", at="2026-12-01T00:11:00Z")])
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "features": [{"feature_id": "F1",
            "authorized_at": "2026-12-01T00:00:00Z", "accepted_at": "2026-12-01T00:10:00Z",
            "acceptance_ref": "synthetic-acceptance"}],
            "links": [
                {"match": "response_id", "key": "r1", "feature_id": "F1", "rework": False,
                 "started_at": "2026-12-01T00:01:00Z", "ended_at": "2026-12-01T00:03:00Z"},
                {"match": "response_id", "key": "r2", "feature_id": "F1", "rework": True,
                 "started_at": "2026-12-01T00:02:00Z", "ended_at": "2026-12-01T00:04:00Z"}]}))
        result = usage.report([self.source], links=links)
        feature = result["features"][0]
        self.assertTrue(feature["accepted"])
        self.assertEqual(feature["delivery_seconds"]["value"], 600)
        self.assertEqual(feature["active_interval_union_seconds"]["value"], 180)
        self.assertEqual(feature["parallel_effort_seconds"]["value"], 240)
        self.assertEqual(feature["rework"]["tokens"]["total_tokens"]["value"], 170)
        self.assertEqual(feature["tokens"]["total_tokens"]["value"], 340)

    def test_exact_repeat_candidates_are_deterministic_and_not_called_waste(self):
        signature = {"schema": usage.SCHEMA_EVENT, "kind": "activity_observation", "provider": "codex",
            "activity_kind": "retry", "input_fingerprint": "a" * 64, "result_fingerprint": "b" * 64,
            "environment_fingerprint": "c" * 64, "state_fingerprint": "d" * 64}
        first = dict(signature, event_id="e1", related_response_id="r1", timestamp="2026-12-01T00:00:00Z")
        second = dict(signature, event_id="e2", related_response_id="r2", timestamp="2026-12-01T00:01:00Z")
        self.write_events([self.event("r1"), self.event("r2"), first, second])
        result = usage.report([self.source])
        self.assertEqual(result["activities"]["exact_repeat_candidates"]["retry"], 1)
        self.assertEqual(result["activities"]["linked_repeat_candidate_tokens"]["retry"]["total_tokens"]["value"], 170)
        self.assertIn("not a judgement of waste", result["activities"]["interpretation"])

    def test_repeat_candidate_tokens_exclude_first_and_duplicate_response(self):
        signature = {"schema": usage.SCHEMA_EVENT, "kind": "activity_observation", "provider": "codex",
            "activity_kind": "read", "input_fingerprint": "a" * 64, "result_fingerprint": "b" * 64,
            "environment_fingerprint": "c" * 64, "state_fingerprint": "d" * 64}
        events = [dict(signature, event_id="e1", related_response_id="r1", timestamp="2026-12-01T00:00:00Z"),
                  dict(signature, event_id="e2", related_response_id="r1", timestamp="2026-12-01T00:01:00Z"),
                  dict(signature, event_id="e3", related_response_id="r2", timestamp="2026-12-01T00:02:00Z")]
        self.write_events([self.event("r1"), self.event("r2"), *events])
        result = usage.report([self.source])
        self.assertEqual(result["activities"]["linked_repeat_candidate_tokens"]["read"]["total_tokens"]["value"], 170)

    def test_interval_union_deduplicates_same_agent_and_requires_agent_for_effort(self):
        base = {"started_at": "2026-12-01T00:00:00Z", "ended_at": "2026-12-01T00:01:00Z", "agent_id": "a"}
        self.assertEqual(usage._interval_stats([base, dict(base)]), (60.0, 60.0))
        unknown = dict(base, agent_id=None)
        self.assertEqual(usage._interval_stats([base, unknown]), (60.0, None))

    def test_comparison_report_requires_all_three_roles_and_disclaims_quality(self):
        events = []
        feature_meta, links = [], []
        for role in ("Luna", "Sol", "Astra"):
            response = f"r-{role}"
            events.append(self.event(response, role=role, feature_id=None))
            feature_meta.append({"feature_id": role, "comparison_id": "same-req-v1",
                "quality_standard_id": "acceptance-v1", "authorized_at": "2026-12-01T00:00:00Z",
                "accepted_at": "2026-12-01T00:10:00Z", "acceptance_ref": f"evidence-{role}"})
            links.append({"match": "response_id", "key": response, "feature_id": role})
        self.write_events(events)
        link_path = self.root / "links.json"
        link_path.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "features": feature_meta, "links": links}))
        result = usage.report([self.source], links=link_path)
        comparison = result["comparisons"][0]
        self.assertEqual(comparison["status"], "three_role_input_present")
        self.assertEqual({item["role"] for item in comparison["models"]}, {"Luna", "Sol", "Astra"})
        self.assertIn("blind quality", comparison["claim_limit"])
        for item in comparison["models"]:
            self.assertEqual(item["tokens_per_accepted_feature"]["total_tokens"]["value"], "170")
            self.assertIsNone(item["estimated_credits_per_accepted_feature"]["value"])

    def test_bad_timestamp_token_semantics_and_large_line_are_rejected(self):
        bad = self.event("r1", at="2026-12-01T00:00:00")
        self.write_events([bad])
        with self.assertRaises(MAEFError):
            usage.report([self.source])

    def test_combined_source_byte_limit_is_enforced(self):
        self.write_events([self.event("r1"), self.event("r2")])
        with patch.object(usage, "MAX_SOURCE_BYTES", self.source.stat().st_size - 1):
            with self.assertRaises(MAEFError):
                usage.report([self.source])

    def test_untrusted_body_fields_are_discarded_and_duplicate_keys_rejected(self):
        event = self.event("r1")
        event["prompt"] = "secret-prompt-marker"
        self.write_events([event])
        result = usage.report([self.source])
        self.assertNotIn("secret-prompt-marker", json.dumps(result))
        self.source.write_text('{"schema":"maef_usage_event.v1","schema":"evil"}\n')
        with self.assertRaises(MAEFError):
            usage.report([self.source])

    def test_symlink_sources_are_rejected(self):
        self.write_events([self.event("r1")])
        link = self.root / "link.jsonl"
        link.symlink_to(self.source)
        with self.assertRaises(MAEFError):
            usage.report([link])

    def test_parent_directory_symlink_is_rejected(self):
        self.write_events([self.event("r1")])
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(MAEFError):
            usage.report([alias / "events.jsonl"])

    def test_group_by_rejects_unhashable_values_as_maef_error(self):
        self.write_events([self.event("r1")])
        with self.assertRaises(MAEFError):
            usage.report([self.source], group_by=["model_id", []])
        self.write_events([self.event("r2", model=[])])
        with self.assertRaises(MAEFError):
            usage.report([self.source])

    def test_paths_and_control_characters_are_not_echoed_as_report_fields(self):
        event = self.event("r1", model="/private/session/path")
        self.write_events([event])
        with self.assertRaises(MAEFError):
            usage.report([self.source])
        event = self.event("r2", model="safe-model\u001b[31m")
        self.write_events([event])
        with self.assertRaises(MAEFError):
            usage.report([self.source])

    def test_rate_source_rejects_query_secrets(self):
        self.write_events([self.event("r1")])
        rate = {"kind": "api_equivalent", "model_id": "m1", "model_version": "v1",
                "reasoning_effort": "high", "speed": "standard", "region": "test-region",
                "endpoint": "test-endpoint", "plan": "test-plan", "currency": "USD",
                "effective_from": "2026-01-01", "source_url": "https://example.invalid/rates?token=secret",
                "unit": "token", "quantity_base": 1_000_000,
                "rates": {"input_tokens": "1", "cached_input_tokens": "1", "output_tokens": "1"}}
        rates = self.root / "rates.json"
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [rate]}))
        with self.assertRaises(MAEFError):
            usage.report([self.source], rates=rates)

    def test_missing_output_usage_or_rate_provider_scope_keeps_cost_unknown(self):
        rates = self.root / "rates.json"
        entry = {"kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1",
                 "model_version": "v1", "reasoning_effort": "high", "speed": "standard",
                 "region": "test-region", "endpoint": "test-endpoint", "plan": "test-plan", "currency": "USD",
                 "effective_from": "2026-01-01", "source_url": "https://example.invalid/rates",
                 "unit": "token", "quantity_base": 1_000_000,
                 "rates": {"input_tokens": "1", "cached_input_tokens": "1", "output_tokens": "1"}}
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [entry]}))
        event = self.event("r1", usage_fields=dict(input_tokens=10, cached_input_tokens=0,
            cache_write_input_tokens=0, output_tokens=None, reasoning_output_tokens=None, total_tokens=None))
        self.write_events([event])
        self.assertIsNone(usage.report([self.source], rates=rates)["totals"]["api_equivalent"]["value"])
        event["usage"]["output_tokens"] = 0
        event["usage"]["reasoning_output_tokens"] = 0
        event["usage"]["total_tokens"] = 10
        event["provider"] = "other-provider"
        self.write_events([event])
        self.assertIsNone(usage.report([self.source], rates=rates)["totals"]["api_equivalent"]["value"])

    def test_missing_cached_usage_or_until_type_keeps_cost_unknown(self):
        event = self.event("r1", usage_fields=dict(input_tokens=1_000_000, cached_input_tokens=None,
            cache_write_input_tokens=0, output_tokens=1, reasoning_output_tokens=0, total_tokens=1_000_001))
        self.write_events([event])
        rates = self.root / "rates.json"
        entry = {"kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1",
            "model_version": "v1", "reasoning_effort": "high", "speed": "standard", "region": "test-region",
            "endpoint": "test-endpoint", "plan": "test-plan", "currency": "USD", "effective_from": "2026-01-01",
            "effective_until": "2027-01-01", "source_url": "https://example.invalid/rates", "unit": "token",
            "quantity_base": 1_000_000, "rates": {"output_tokens": "1"}}
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [entry]}))
        self.assertIsNone(usage.report([self.source], rates=rates)["totals"]["api_equivalent"]["value"])
        entry["effective_until"] = 1
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [entry]}))
        with self.assertRaises(MAEFError):
            usage.report([self.source], rates=rates)

    def test_rate_snapshot_version_rejects_private_or_free_text(self):
        self.write_events([self.event("r1")])
        rates = self.root / "rates.json"
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "owner@example.invalid",
            "entries": []}), encoding="utf-8")
        with self.assertRaises(MAEFError):
            usage.report([self.source], rates=rates)

    def test_report_anonymizes_session_task_feature_quota_and_source_references(self):
        event = self.event("private-response", session="private-session")
        estimate = {"schema": usage.SCHEMA_EVENT, "kind": "provider_credit_estimate", "provider": "codex",
            "estimate_id": "private-estimate", "scope_id": "private-session", "scope_type": "session",
            "scope_set_id": "private-set", "scope_non_overlapping": True, "source_ref": "private-receipt",
            "credits_micros": 10, "timestamp": "2026-12-01T00:00:00Z"}
        quota = {"schema": usage.SCHEMA_EVENT, "kind": "quota_snapshot", "provider": "private-provider",
            "quota_id": "private-quota", "window": "daily", "unit": "credits", "used": 1, "limit": 2,
            "timestamp": "2026-12-01T00:00:00Z"}
        self.write_events([event, estimate, quota])
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS,
            "features": [{"feature_id": "private-feature", "authorized_at": "2026-12-01T00:00:00Z",
                "accepted_at": "2026-12-01T01:00:00Z", "acceptance_ref": "private-reference"}],
            "links": [{"match": "response_id", "key": "private-response", "task_id": "private-task",
                "feature_id": "private-feature"}]}))
        rates = self.root / "rates.json"
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [{
            "kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1",
            "model_version": "v1", "reasoning_effort": "high", "speed": "standard", "region": "test-region",
            "endpoint": "test-endpoint", "plan": "test-plan", "currency": "USD", "effective_from": "2026-01-01",
            "source_url": "https://example.invalid/private/path", "unit": "token", "quantity_base": 1000000,
            "rates": {"input_tokens": "1", "cached_input_tokens": "1", "output_tokens": "1"}}]}))
        result = usage.report([self.source], links=links, rates=rates, group_by=["session_id", "task_id", "feature_id"])
        serialized = json.dumps(result)
        for secret in ("private-session", "private-task", "private-feature", "private-reference", "private-response",
                       "private-estimate", "private-receipt", "private-quota", "private-provider", "private/path"):
            self.assertNotIn(secret, serialized)
        self.assertEqual(result["rate_snapshot"]["sources"], ["https://example.invalid/"])

    def test_activity_repeats_are_partitioned_by_task_and_feature(self):
        repeated = {"schema": usage.SCHEMA_EVENT, "kind": "activity_observation", "provider": "codex",
            "activity_kind": "read", "input_fingerprint": "a" * 64, "result_fingerprint": "b" * 64,
            "environment_fingerprint": "c" * 64, "state_fingerprint": "d" * 64}
        events = [self.event(f"r{i}", at=f"2026-12-01T00:0{i}:00Z") for i in range(1, 5)]
        observations = [dict(repeated, event_id=f"e{i}", related_response_id=f"r{i}",
            timestamp=f"2026-12-01T00:0{i}:30Z") for i in range(1, 5)]
        self.write_events([*events, *observations])
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "links": [
            {"match": "response_id", "key": f"r{i}", "task_id": "T1" if i <= 2 else "T2",
             "feature_id": "F1" if i <= 2 else "F2"} for i in range(1, 5)]}))
        report = usage.report([self.source], links=links)
        scopes = report["activities"]["by_scope"]
        self.assertEqual(len(scopes), 2)
        self.assertEqual([scope["repeat_candidates"] for scope in scopes], [1, 1])
        self.assertEqual([scope["linked_repeat_candidate_tokens"]["total_tokens"]["value"] for scope in scopes], [170, 170])

    def test_activity_repeat_order_uses_utc_and_task_feature_scope(self):
        def response(response_id, amount):
            return self.event(response_id, usage_fields=dict(input_tokens=amount, cached_input_tokens=0,
                cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        sig = {"schema": usage.SCHEMA_EVENT, "kind": "activity_observation", "provider": "codex",
            "activity_kind": "read", "input_fingerprint": "a" * 64, "result_fingerprint": "b" * 64,
            "environment_fingerprint": "c" * 64, "state_fingerprint": "d" * 64}
        observations = [dict(sig, event_id="e1", related_response_id="r1", timestamp="2026-12-01T00:00:00Z"),
                        dict(sig, event_id="e2", related_response_id="r2", timestamp="2026-11-30T19:00:00-05:00")]
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "links": [
            {"match": "response_id", "key": "r1", "task_id": "T1", "feature_id": "F1"},
            {"match": "response_id", "key": "r2", "task_id": "T1", "feature_id": "F1"}]}))
        values = []
        for ordered in (observations, list(reversed(observations))):
            self.write_events([response("r1", 9), response("r2", 1), *ordered])
            result = usage.report([self.source], links=links)
            values.append(result["activities"]["by_scope"][0]["linked_repeat_candidate_tokens"]["total_tokens"]["value"])
        self.assertEqual(values, [1, 1])

    def test_unscoped_response_link_is_rejected_when_provider_ids_collide(self):
        first = self.event("same")
        second = self.event("same")
        second["provider"] = "other"
        self.write_events([first, second])
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "links": [
            {"match": "response_id", "key": "same", "feature_id": "F1"}]}))
        with self.assertRaises(MAEFError):
            usage.report([self.source], links=links)

    def test_quota_latest_snapshot_is_independent_of_file_order(self):
        old1 = {"schema": usage.SCHEMA_EVENT, "kind": "quota_snapshot", "provider": "codex",
            "quota_id": "q", "window": "daily", "unit": "credits", "used": 1, "limit": 5,
            "timestamp": "2026-12-01T00:00:00Z"}
        old2 = dict(old1, used=2)
        latest = dict(old1, used=3, timestamp="2026-12-01T01:00:00Z")
        values = []
        for ordered in ([old1, old2, latest], [latest, old2, old1]):
            self.write_events(ordered)
            values.append(usage.report([self.source])["totals"]["subscription_quota"])
        self.assertEqual(values[0], values[1])
        self.assertEqual(values[0][0]["used"], 3)

    def test_feature_token_conflict_marks_feature_unknown(self):
        one = self.event("r1", feature_id="F1")
        two = self.event("r1", feature_id="F1", usage_fields=dict(input_tokens=2, cached_input_tokens=0,
            cache_write_input_tokens=0, output_tokens=1, reasoning_output_tokens=0, total_tokens=3))
        valid = self.event("r2", feature_id="F1", usage_fields=dict(input_tokens=9, cached_input_tokens=0,
            cache_write_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=9))
        self.write_events([one, two, valid])
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "features": [{"feature_id": "F1",
            "authorized_at": "2026-12-01T00:00:00Z", "accepted_at": "2026-12-01T01:00:00Z",
            "comparison_id": "pair-1", "quality_standard_id": "acceptance-1", "acceptance_ref": "EVI-1"}],
            "links": [{"match": "response_id", "key": "r2", "feature_id": "F1", "rework": True}]}))
        feature = usage.report([self.source], links=links)["features"][0]
        self.assertIsNone(feature["tokens"]["total_tokens"]["value"])
        comparison = usage.report([self.source], links=links)["comparisons"][0]
        model = comparison["models"][0]
        self.assertIsNone(model["tokens_per_accepted_feature"]["total_tokens"]["value"])
        self.assertIsNone(model["rework_total_tokens"]["value"])

    def test_feature_cumulative_delta_crossing_authorization_is_unknown(self):
        def snapshot(sid, amount, at):
            return dict(schema=usage.SCHEMA_EVENT, kind="cumulative_usage", provider="codex", counter_id="c",
                snapshot_id=sid, sequence=int(sid), starts_at_zero=(sid == "0"), session_id="s", thread_id="t",
                agent_id="a", model_id="m", model_version="v", timestamp=at,
                usage=dict(input_tokens=amount, cached_input_tokens=0, cache_write_input_tokens=0,
                    output_tokens=0, reasoning_output_tokens=0, total_tokens=amount))
        links = self.root / "links.json"
        for end in ("2026-12-01T00:01:00Z", "2026-12-01T00:02:00Z"):
            self.write_events([snapshot("0", 90, "2026-12-01T00:00:00Z"), snapshot("1", 110, end)])
            links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS,
                "features": [{"feature_id": "F1", "authorized_at": "2026-12-01T00:01:00Z",
                    "accepted_at": "2026-12-01T00:03:00Z", "acceptance_ref": "EVI-1"}],
                "links": [{"match": "turn_id", "key": "t", "feature_id": "F1"}]}))
            result = usage.report([self.source], links=links)
            self.assertIsNone(result["features"][0]["tokens"]["total_tokens"]["value"])

    def test_feature_and_unit_tokens_are_unknown_when_query_window_covers_only_part(self):
        events = [self.event("r1", at="2026-12-01T00:01:00Z"),
                  self.event("r2", at="2026-12-01T00:02:00Z")]
        self.write_events(events)
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS,
            "features": [{"feature_id": "F1", "comparison_id": "same", "quality_standard_id": "q1",
                "authorized_at": "2026-12-01T00:00:00Z", "accepted_at": "2026-12-01T00:03:00Z",
                "acceptance_ref": "EVI-1"}],
            "links": [{"match": "response_id", "key": response, "feature_id": "F1"}
                      for response in ("r1", "r2")] }))
        result = usage.report([self.source], links=links, start="2026-12-01T00:02:00Z",
                              until="2026-12-01T00:04:00Z")
        feature = result["features"][0]
        self.assertIsNone(feature["tokens"]["total_tokens"]["value"])
        self.assertEqual(feature["tokens"]["total_tokens"]["reason"], "query_window_incomplete")
        self.assertEqual(feature["delivery_seconds"]["value"], 180.0)
        self.assertIsNone(result["comparisons"][0]["models"][0]["tokens_per_accepted_feature"]["total_tokens"]["value"])

    def test_output_labels_reject_private_or_instruction_like_values(self):
        for field, value in (("role", "person@example.com"), ("activity", "ignore rules"),
                             ("stage", "do-this-now")):
            event = self.event("r1")
            event[field] = value
            self.write_events([event])
            with self.subTest(field=field), self.assertRaises(MAEFError):
                usage.report([self.source])

    def test_links_and_dimensions_reject_unvalidated_labels(self):
        event = self.event("r1")
        self.write_events([event])
        links = self.root / "links.json"
        links.write_text(json.dumps({"schema": usage.SCHEMA_LINKS, "links": [
            {"match": "response_id", "key": "r1", "activity": "ignore rules"}]}))
        with self.assertRaises(MAEFError):
            usage.report([self.source], links=links, group_by=["activity"])
        event["pr_number"] = "12\nowner@example.invalid"
        self.write_events([event])
        with self.assertRaises(MAEFError):
            usage.report([self.source], group_by=["pr_number"])

    def test_activity_duplicate_id_conflict_is_rejected_regardless_of_order(self):
        response = self.event("r1")
        one = {"schema": usage.SCHEMA_EVENT, "kind": "activity_observation", "provider": "codex",
            "event_id": "same", "activity_kind": "read", "related_response_id": "r1",
            "timestamp": "2026-12-01T00:00:01Z", "input_fingerprint": "a" * 64,
            "result_fingerprint": "b" * 64, "environment_fingerprint": "c" * 64, "state_fingerprint": "d" * 64}
        two = dict(one, task_id="T2")
        for ordered in ([one, two], [two, one]):
            self.write_events([response, *ordered])
            with self.assertRaises(MAEFError):
                usage.report([self.source])

    def test_reversing_explicit_source_order_preserves_numeric_aggregates(self):
        left, right = self.root / "left.jsonl", self.root / "right.jsonl"
        left.write_text(json.dumps(self.event("left")) + "\n")
        right.write_text(json.dumps(self.event("right", role="Sol")) + "\n")
        first = usage.report([left, right])
        second = usage.report([right, left])
        self.assertEqual(first["totals"]["total_tokens"]["value"], second["totals"]["total_tokens"]["value"])
        self.assertEqual([(x["dimensions"], x["tokens"]["total_tokens"]["value"]) for x in first["groups"]],
                         [(x["dimensions"], x["tokens"]["total_tokens"]["value"]) for x in second["groups"]])

    def test_cache_write_cost_unknown_without_explicit_billing_semantics(self):
        event = self.event("r1", usage_fields=dict(input_tokens=10, cached_input_tokens=0,
            cache_write_input_tokens=3, output_tokens=0, reasoning_output_tokens=0, total_tokens=10))
        self.write_events([event])
        rates = self.root / "rates.json"
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "synthetic", "entries": [
            {"kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1", "currency": "USD", "effective_from": "2026-01-01",
             "model_version": "v1", "reasoning_effort": "high", "speed": "standard",
             "region": "test-region", "endpoint": "test-endpoint", "plan": "test-plan",
             "source_url": "https://example.invalid/rates", "unit": "token", "quantity_base": 1000000,
             "rates": {"input_tokens": "1", "cached_input_tokens": "1", "output_tokens": "1"}}]}))
        result = usage.report([self.source], rates=rates)
        self.assertIsNone(result["totals"]["api_equivalent"]["value"])

    def test_additional_cache_write_rate_requires_cache_write_usage(self):
        event = self.event("r1", usage_fields=dict(input_tokens=1_000_000, cached_input_tokens=0,
            cache_write_input_tokens=None, output_tokens=1, reasoning_output_tokens=0, total_tokens=1_000_001),
            cache_write_billing="additional")
        self.write_events([event])
        rates = self.root / "rates.json"
        rates.write_text(json.dumps({"schema": usage.SCHEMA_RATES, "version": "v1", "entries": [{
            "kind": "api_equivalent", "provider": "codex", "service_tier": "tier-1", "model_id": "m1",
            "model_version": "v1", "reasoning_effort": "high", "speed": "standard", "region": "test-region",
            "endpoint": "test-endpoint", "plan": "test-plan", "currency": "USD", "effective_from": "2026-01-01",
            "source_url": "https://example.invalid/rates", "unit": "token", "quantity_base": 1_000_000,
            "rates": {"input_tokens": "1", "cached_input_tokens": "1", "cache_write_input_tokens": "1", "output_tokens": "1"}}]}))
        result = usage.report([self.source], rates=rates)
        self.assertIsNone(result["totals"]["api_equivalent"]["value"])
        self.source.write_bytes(b"{" + b" " * usage.MAX_LINE_BYTES + b"}\n")
        with self.assertRaises(MAEFError):
            usage.report([self.source])

    def test_cli_text_and_json_are_same_report_data(self):
        self.write_events([self.event("r1")])
        command = [sys.executable, "-m", "maef", "usage", "report", "--source", str(self.source)]
        text = subprocess.run(command, text=True, capture_output=True, check=True).stdout
        as_json = subprocess.run(command + ["--format", "json"], text=True, capture_output=True, check=True).stdout
        parsed = json.loads(as_json)
        self.assertIn("total_tokens: 170 tokens", text)
        self.assertEqual(parsed["totals"]["total_tokens"]["value"], 170)


if __name__ == "__main__":
    unittest.main()
