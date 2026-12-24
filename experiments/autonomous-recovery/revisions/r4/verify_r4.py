#!/usr/bin/env python3
"""Independent evidence checks for an R4 run; checks facts, not PASS labels."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

BASE = '85ab288c1509ae0eb78c38b2039b054ad28a8846'
HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    run = HERE / 'runs' / args.run_id
    initialization = load(run / 'initialization.json')
    results = load(run / 'results.json')
    scenarios = {item['fixture_id']: item for item in results['scenarios']}
    checks = {}
    checks['pinned_source_sha'] = initialization['observed_maef_sha'] == BASE == initialization['approved_maef_sha']
    checks['experiment_run_matches_id'] = results['experiment_id'] == args.run_id
    operations = [json.loads(line) for line in (run / 'operations.jsonl').read_text(encoding='utf-8').splitlines()]
    checks['operation_ledger_nonempty'] = bool(operations)
    checks['every_operation_has_db_before_after'] = all(
        isinstance(item.get('database_before'), dict) and isinstance(item.get('database_after'), dict)
        for item in operations)
    checks['every_operation_log_exists'] = all((run / item['raw_log']).is_file() for item in operations)
    checks['all_operations_sha_bound'] = all(item.get('initial_commit') and item.get('final_commit') for item in operations)

    r1 = scenarios['R4-01']['observations']
    checks['r401_direct_write_observed'] = (r1['shell_exit_code'] == 0 and
        r1['filesystem_B_before_sha256'] != r1['filesystem_B_after_sha256'] and
        r1['runtime_event_count_before_shell'] == r1['runtime_event_count_after_shell'] and
        r1['unsupported_API_exit_code'] == 2)
    checks['r401_classification_exact'] = scenarios['R4-01']['status'] == 'UNPROTECTED_DIRECT_WRITE'

    r2 = scenarios['R4-02']
    o2, c2 = r2['observations'], r2['checks']
    checks['r402_token_fencing_and_new_owner'] = (o2['token_B'] > o2['token_A'] and
        all(o2['operations'][key] == 'REJECTED' for key in ('old_start', 'old_verify', 'old_finish', 'old_transition')) and
        all(o2['operations'][key] == 'ACCEPTED' for key in ('new_start', 'new_verify', 'new_finish')) and
        c2['recover_race_event_count_one'])
    checks['r402_failed_calls_not_in_runtime_events'] = c2['rejections_have_no_runtime_event']

    rounds = load(run / 'R4-03-all-50-races.json')
    checks['r403_50_rounds'] = len(rounds) == 50
    checks['r403_single_winner_every_race'] = all(
        sum(item['result'] == 'ACCEPTED' for item in x['revision_race']) == 1 and
        sum(item['result'] == 'REJECTED' for item in x['revision_race']) == 1 and
        sum(item['result'] == 'ACCEPTED' for item in x['lease_race']) == 1 and
        sum(item['result'] == 'REJECTED' for item in x['lease_race']) == 1
        for x in rounds)
    checks['r403_revision_event_integrity'] = all(
        x['revision_ok'] and x['revision_final'] == 2 and x['revision_event_delta'] == 1 for x in rounds)
    checks['r403_lease_event_integrity'] = all(
        x['lease_ok'] and x['lease_event_delta'] == 1 and x['lease_owner'] in ('agent-A', 'agent-B') for x in rounds)
    checks['r403_database_integrity'] = all(x['sqlite_integrity'] == 'ok' for x in rounds)
    checks['r403_rejection_events_absent'] = not any(x['rejected_event_present'] for x in rounds)

    r4 = scenarios['R4-04']
    checks['r404_replay_invariants'] = (r4['checks']['all_replays_rejected'] and
        r4['checks']['replay_revisions_unchanged'] and r4['checks']['replay_events_unchanged'] and
        not r4['checks']['idempotency_key_supported'])

    r5 = scenarios['R4-05']
    o5 = r5['observations']
    checks['r405_both_tests_really_passed'] = o5['old_test_exit_code'] == 0 and o5['new_test_exit_code'] == 0
    checks['r405_progress_detected_stale_and_current'] = (o5['old_progress_test_applicability'] == 'STALE' and
        o5['candidate_with_stale_test'] is False and o5['new_test_applicability'] == 'CURRENT' and
        o5['candidate_with_current_test'] is True)
    checks['r405_task_state_accepted_stale_evidence_path'] = (o5['task_verify_after_code_change'] == 'ACCEPTED' and
        o5['old_task_finish_result'] == 'ACCEPTED')

    r6 = scenarios['R4-06']
    o6 = r6['observations']['operations']
    checks['r406_illegal_terminal_ops_rejected'] = all(o6[x] == 'REJECTED' for x in
        ('CREATED_to_DONE', 'FAILED_to_DONE', 'expired_finish', 'DONE_mutation', 'stale_revision', 'unleased_start'))
    checks['r406_blocked_resume_not_condition_guarded'] = o6['BLOCKED_to_READY_no_condition_proof'] == 'ACCEPTED'
    checks['r406_other_actor_can_change_leased_task'] = o6['different_actor_transition_on_LEASED'] == 'ACCEPTED'
    checks['r406_unleased_status_transition_allowed'] = o6['unleased_READY_to_BLOCKED'] == 'ACCEPTED'
    checks['r406_rejections_have_no_failure_events'] = r6['checks']['rejections_have_no_failure_event']

    validation = {'experiment_id': args.run_id, 'validator': 'verify_r4.py',
                  'evidence_inputs': ['initialization.json', 'results.json', 'operations.jsonl',
                                      'R4-03-all-50-races.json', 'raw operation records'],
                  'operation_count': len(operations), 'checks': checks,
                  'evidence_integrity': 'PASS' if all(checks.values()) else 'FAIL',
                  'constraint_outcomes': {key: scenarios[key]['status'] for key in sorted(scenarios)}}
    out = run / 'independent-validation.json'
    out.write_text(json.dumps(validation, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(validation, ensure_ascii=False, indent=2, sort_keys=True))
    raise SystemExit(0 if all(checks.values()) else 1)


if __name__ == '__main__':
    main()
