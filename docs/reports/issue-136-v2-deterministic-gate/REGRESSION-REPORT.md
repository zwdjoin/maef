# Progress 回归测试报告

## 精确目标测试

从 `/tmp/maef-v2-source` 运行 14 个核对过名称的专项测试，退出码 0，14/14 PASS。原始 stdout/stderr：`logs/regression-targeted.log`。

```sh
cd /tmp/maef-v2-source
PYTHONPATH=src:tests /tmp/maef-v2-a-runtime/venv/bin/python -m unittest -v \
 test_progress.ProgressTests.test_check_separates_validity_from_incomplete_execution \
 test_progress.ProgressTests.test_missing_references_and_dependency_cycle_rejected \
 test_progress.ProgressTests.test_proposed_change_and_incomplete_dependency_cannot_be_started \
 test_progress.ProgressTests.test_revision_conflict_and_init_never_overwrite \
 test_progress.ProgressTests.test_default_checks_do_not_create_files_or_database \
 test_progress.ProgressTests.test_explicit_empty_verification_inputs_is_distinct_and_usable \
 test_progress.ProgressTests.test_no_checkpoint_is_not_ready_and_recorded_command_is_not_run \
 test_progress.ProgressTests.test_invalid_snapshot_types_and_done_requirements_rejected \
 test_progress.ProgressTests.test_malformed_ledger_is_not_silently_reinitialized \
 test_progress.ProgressTests.test_task_execution_candidates_respect_authority_dependencies_and_required_tests \
 test_progress.ProgressTests.test_task_candidates_block_unknown_inputs_and_unfinished_dependency \
 test_progress.ProgressTests.test_task_candidates_block_dependency_marked_done_with_unresolved_required_test \
 test_progress.ProgressTests.test_task_candidates_block_child_when_done_dependency_authorization_is_invalid \
 test_progress.ProgressTests.test_task_query_filters_and_bounds_output_and_cli_is_read_only
```

## 整个 Progress 测试模块

```sh
cd /tmp/maef-v2-source
PYTHONPATH=src /tmp/maef-v2-a-runtime/venv/bin/python -m unittest discover -s tests -p 'test_progress.py' -v
```

结果：**153 tests, 34.558s, OK**；命令退出码 0，见 `logs/regression-full-progress.log` 和 `logs/regression-full-progress.exit`。

这是源码基线的 Progress 模块回归，不等于 MAEF 全仓测试套件或真实宿主闭环通过。本轮没有修改产品代码，因此不存在产品改动测试差异。
