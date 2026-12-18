# MAEF G7 离线验收复现

本记录只覆盖获批的 A–C 离线候选工具。所有 Session 和价格输入均为合成数据，未读取真实模型会话、项目日志或凭据。

## 可重复命令

在仓库根目录、独立 Python 环境下运行：

```sh
PYTHONPATH=src /path/to/venv/bin/python -m pytest -q tests/test_usage.py
PYTHONPATH=src /path/to/venv/bin/python -m pytest -q tests/test_progress.py \
  -k 'done_stage_is_separate_from_test_result_and_applicability or default_checks_do_not_create_files_or_database'
PYTHONPATH=src /path/to/venv/bin/python scripts/benchmark_usage.py \
  > /tmp/maef-g7-usage-benchmark.json
PYTHONPATH=src python -B -m maef usage report \
  --source tests/fixtures/usage/events.jsonl \
  --links tests/fixtures/usage/links.json \
  --rates tests/fixtures/usage/rates.json --format json
```

基准会用标准库生成 100、1,000、10,000 行 JSONL，每档运行五个隔离 Python 子进程，输出每次 CPU 秒、墙钟秒、峰值 RSS、`/proc/self/io` 的 `rchar/read_bytes`、逻辑输入字节和源 SHA-256。若要测已安装 wheel，使用该隔离 venv 的 Python 执行脚本并显式清除仓库 `PYTHONPATH`：

```sh
cd /tmp
env -u PYTHONPATH /tmp/maef-g7-wheel-venv/bin/python \
  /workspace/maef/scripts/benchmark_usage.py > /tmp/maef-g7-wheel-benchmark.json
```

`read_bytes=0` 只说明本次缓存条件下没有观察到进程物理读量，不等于冷盘开销。`rchar` 包括 Python 解释器及模块读取；逻辑源文件读取字节应与生成文件大小一致。若需 syscall 级读取次数，可在 Linux 对一个固定样本使用 `strace -f -yy -e trace=read`；不安装或配置网络哨兵，不将 CLI 测量推广为宿主全局结论。

该脚本还输出空 `maef --version` 命令基线、同一文件两遍纯二进制顺序只读基线（worker 与调用端分别用 monotonic clock 计 wall）、两输入文件正序/倒序只读统计投影，以及无关正文从 0 增长到 64 KiB 的独立样本。重复次数可用 `--repeat N` 指定。空命令基线用于解释 Python/CLI 启动开销；同文件二进制基线不调用 report；顺序比较只比较报告数值/分组/覆盖投影，不比较匿名 `source_1`/`source_2` 引用顺序。

源文件参数顺序无关性质测试：

```sh
PYTHONPATH=src /path/to/venv/bin/python -m pytest -q \
  tests/test_usage.py -k 'reversing_explicit_source_order or response_child_inclusion_conflict'
```

该断言比较同一数据源顺序互换后的聚合值和分组值；冲突响应 ID 的包含子用量标记无论顺序均必须返回未知总量。完整合成边界测试还覆盖累计窗口缺基线、授权至验收边界、费率服务范围、费用未知传播和匿名输出。

本地 CLI 零外部调用哨兵复现（只限制并观测由该 Python CLI 进程触发的模型客户端导入、Python socket 和子进程审计事件）：

```sh
sentinel="$PWD/tests/fixtures/usage/no_model_sentinel"
log=/tmp/maef-g7-no-model-sentinel.jsonl
rm -f "$log"
PYTHONPATH="$sentinel:src" MAEF_NO_MODEL_SENTINEL_LOG="$log" \
  python -B -m maef usage report --source tests/fixtures/usage/events.jsonl --format json >/tmp/maef-valid.json
test ! -e "$log"
PYTHONPATH="$sentinel:src" MAEF_NO_MODEL_SENTINEL_LOG="$log" \
  python -B -m maef usage report --source /tmp/maef-intentionally-missing.jsonl --format json
# 预期 CLI 返回 2，且哨兵日志仍不存在。
printf '{broken\n' >/tmp/maef-malformed.jsonl
PYTHONPATH="$sentinel:src" MAEF_NO_MODEL_SENTINEL_LOG="$log" \
  python -B -m maef usage report --source /tmp/maef-malformed.jsonl --format json
# 预期 CLI 返回 2，且哨兵日志仍不存在。
```

后两条需在 `set +e`/逐条捕获退出码的 shell 中执行，以验证两类错误路径。正向控制应分别在独立进程尝试 `import openai`、`socket.socket().connect(('127.0.0.1', 1))` 和 `subprocess.run(['true'])`；哨兵必须分别记录 `model_client_import`、`network_attempt`、`child_process_attempt` 并阻止操作。该结果只适用于受测本地 CLI 进程链，不证明宿主进程、其他 Agent 或整台环境没有模型/网络调用。

## 本轮复现结果

第四轮评审修复后的旧快照定向用量测试 `63 passed, 3 subtests passed`、三版本全量各 `441 passed, 77 subtests passed`（58.18/58.80/58.99 秒）为历史有效证据，不覆盖第五轮当前源码。第五轮定向用量测试 `66 passed, 3 subtests passed`；最终三 Python 全量分别为 `444 passed, 77 subtests passed`（Python 3.11.18/3.12/3.13.5：57.51/60.22/57.17 秒）。最终 wheel 的隔离安装与恢复摘要见下文。首次通过系统 Python 执行 pytest 因该解释器未安装 pytest 失败，随后使用 `/tmp` 独立 venv 重跑成功。

跟踪的本地哨兵下，合成有效输入返回 0，故意缺失输入和畸形 JSONL 均返回 2，三个路径均无哨兵事件；正向控制分别产生并阻止 `model_client_import`、`network_attempt`、`child_process_attempt`。这是本机 CLI 进程链的 Python 审计钩子证据，不能外推到宿主或其他进程。最初回退脚本直接调用临时 venv 的 `maef` 名称因未修改 PATH 而 `command not found`；改为绝对临时 venv 路径后复验通过，未做全局 PATH/安装更改。

仓内源码基准脚本五次结果：

| 行数 | 输入字节 / SHA-256 | 墙钟秒中位数（范围） | CPU 秒中位数（范围） | 峰值 RSS KiB | `read_bytes` 五次 | `rchar` 五次 |
|---:|---|---:|---:|---:|---|---|
| 100 | 51,700 / `4b0f04deff89cc9232899bd7049db6eade7b127291d17b56026ed453d4acf790` | 0.060374 (0.056435–0.074134) | 0.004148 (0.003684–0.004824) | 14,592 | 0, 0, 0, 0, 0 | 每次 51,798 |
| 1,000 | 517,000 / `592e1d6df3978ca6602222b323bc627f52a742469e0e047d0b01b11222c45614` | 0.086410 (0.082109–0.090659) | 0.034394 (0.033976–0.038095) | 16,256 | 0, 0, 0, 0, 0 | 每次 517,098 |
| 10,000 | 5,170,000 / `47e6513ead1e6d0da35703b307a33c31e4e62125b0b20c319e3d2396c989b630` | 0.503594 (0.460337–0.512077) | 0.448971 (0.408507–0.461288) | 33,184–33,424 | 0, 0, 0, 0, 0 | 每次 5,170,098 |

逻辑读取为各输入文件大小一次顺序遍历；本表 `rchar` 大于输入字节，包含统计前后仍在进程范围内的少量 Python/模块读取。该脚本的 CPU 值只包住统计调用，墙钟包含子进程启动。历史修复前 10,000 行样本仅留有 6.2–6.8 秒成功运行范围，原始逐次值、CPU、RSS 未保存；其字节数与本复现样本不同，因此不计算精确前后资源降幅。首次未设置子进程 `PYTHONPATH=src` 的运行失败另行保留，不计入历史成功范围。

前一轮候选 `maef_core-0.3.29-py3-none-any.whl` SHA-256 `881c59d603b5c94fc5e49e1be32f3897452f0bd446d9573c0bfac78dc998dff3`（第五轮修改前），从 `/tmp` 清除 `PYTHONPATH` 并在隔离 venv 内的旧版本 benchmark 结果如下；不代表当前候选源码的 wheel。

| 行数 | 墙钟秒中位数（范围） | CPU 秒中位数（范围） | 峰值 RSS KiB | `read_bytes` 五次 | `rchar` 五次 |
|---:|---:|---:|---:|---|---|
| 100 | 0.072253 (0.056598–0.079897) | 0.004911 (0.004101–0.005919) | 14,592 | 0, 0, 0, 0, 0 | 每次 51,798 |
| 1,000 | 0.107265 (0.098283–0.126986) | 0.046480 (0.038709–0.065254) | 16,128–16,256 | 0, 0, 0, 0, 0 | 每次 517,098 |
| 10,000 | 0.539302 (0.502640–0.600495) | 0.466746 (0.445137–0.491910) | 33,088–33,344 | 0, 0, 0, 0, 0 | 每次 5,170,098 |

单次统计报告按每个输入文件顺序读取一次。另有独立的二进制只读基线：同一个文件按 64 KiB 块连续顺序读两遍，不调用 report、不改文件；两次 pass 的 SHA 和字节数一致，前后大小与 mtime_ns 不变。100/1k/10k 的每遍读数分别为 51,700/517,000/5,170,000 bytes，累计逻辑读数为 103,400/1,034,000/10,340,000 bytes；`rchar` 为 103,498/1,034,098/10,340,098，`/proc/self/io read_bytes` 五次全为0（暖缓存）。Worker 内 monotonic wall 中位为 0.000143/0.000907/0.010046 秒，包含 Python 进程启动的调用端 wall 中位为 0.050808/0.071822/0.076713 秒；CPU 中位为 0.000138/0.000900/0.010035 秒，peak RSS 为14,208/14,720/19,968 KiB。此二进制基线与下一项多文件聚合测试相互独立。两文件来源反序统计的数值投影 `order_invariant=true`。带逐 Response ID activity link 的 100/1k/10k 合成样本五次 CPU 中位为 0.009452/0.079630/0.662180 秒，wall 中位为 0.092044/0.161802/0.738614 秒，匹配数准确为100/1,000/10,000；Link JSON SHA 为 `83a462ff8f30ff3fffb8f4218dc21f2912c96484d811daf9d9bd83ddefac7d17`、`d63f0e7aa8c9c73d1f3375758454007fbd5987cb0b5486192f7b538f8c28d436`、`868ee3e89874653ae62fe7d34b36a3dcdb988f6fa371505ee0823602bb8f6ced`。该微基准为合成输入；未测真实 Session 日志或其他硬件。

独立 wheel 安装、仓外 CLI、0.3.29→main 0.3.28 回退→0.3.29 切回结果及 SHA 见[实施记录 G7](../reports/MAEF_V04_IMPLEMENTATION.md#g7-a-c-离线用量统计候选工具2026-12-18)。本地 CLI 的模型、网络和子进程哨兵仅证明被测 CLI 进程链在该样本下无观察到的尝试；正向控制分别验证了模型 HTTP 哨兵、loopback 网络系统调用和子进程 syscall。它不证明 Codex 宿主或其他进程行为。

### 最终候选 wheel 复核

最终 wheel `maef_core-0.3.29-py3-none-any.whl` SHA-256 为 `32265fa60d05dea4ad4a50247ef933322d7b31bb9543cf0ac35e45c22cffff8b`；`python scripts/verify_skill_sync.py --wheel <wheel>` 通过，版本 `0.3.29`。首次尝试在新建 venv 内以 `--no-build-isolation` 构建失败，原因为该 venv 缺少 `setuptools.build_meta`；未安装构建依赖，改用当前环境已有 `setuptools 84.2.1` 构建，成功。隔离 venv 安装后从 `/tmp` 且 `env -u PYTHONPATH` 导入路径为该 venv 的 `site-packages/maef`。仓外 CLI 对同一输入分别生成 JSON 和终端文本；两者均成功，输出总计字段与分组一致（普通输入 210、缓存输入 50、输出 110、推理子集 30、总 Token 370）。

最终 wheel benchmark 命令：

```sh
cd /tmp
env -u PYTHONPATH /tmp/maef-g7-wheel-venv/bin/python \
  /workspace/maef/scripts/benchmark_usage.py --repeat 5 \
  > /tmp/maef-g7-wheel-benchmark.json
```

| 行数 | 输入字节 / SHA-256 | 墙钟秒中位数（范围） | CPU 秒中位数（范围） | 峰值 RSS KiB | `read_bytes` 五次 | `rchar` 五次 |
|---:|---|---:|---:|---:|---|---|
| 100 | 51,700 / `4b0f04deff89cc9232899bd7049db6eade7b127291d17b56026ed453d4acf790` | 0.068144 (0.061202–0.089480) | 0.004332 (0.003764–0.005054) | 14,592 | 0, 0, 0, 0, 0 | 每次 51,798 |
| 1,000 | 517,000 / `592e1d6df3978ca6602222b323bc627f52a742469e0e047d0b01b11222c45614` | 0.109284 (0.094973–0.119210) | 0.042029 (0.039040–0.048639) | 16,252–16,256 | 0, 0, 0, 0, 0 | 每次 517,098 |
| 10,000 | 5,170,000 / `47e6513ead1e6d0da35703b307a33c31e4e62125b0b20c319e3d2396c989b630` | 0.497753 (0.458699–0.511578) | 0.437543 (0.407470–0.457906) | 33,324–33,584 | 0, 0, 0, 0, 0 | 每次 5,170,098 |

同一文件二进制顺序双读基线（不调用 report）对应 SHA 与上表一致，每遍准确读取源文件字节，读前/后大小及 mtime 未变；每次 `read_bytes=0`。100/1k/10k 的逻辑双遍字节数为 103,400/1,034,000/10,340,000，`rchar` 为 103,498/1,034,098/10,340,098。Worker monotonic wall 中位为 0.000132/0.000808/0.008144 秒；包含 Python 启动的调用端 wall 中位为 0.053992/0.057886/0.056490 秒；CPU 中位为 0.000125/0.000800/0.008075 秒，峰值 RSS 为 14,080/14,592/19,968 KiB。链接规模 100/1k/10k 的 CPU 中位为 0.006060/0.059130/0.683290 秒、wall 中位为 0.063663/0.116008/0.746218 秒，五次匹配数均准确；这是合成数据测量，不代表真实 Session 或硬件负载。

使用临时 Git 项目 `/tmp/maef-g7-recovery-project`（只有 fixture README）做 wheel 版本切换：0.3.29 候选、0.3.28 基线、再切回 0.3.29。每个版本从仓外运行 `maef progress recover --project ... --summary` 均 exit 0、`RECOVERY_INFO_ONLY`；三个输出 SHA-256 相同为 `aa5fcf78a3dcccab052cd46d1f908304720046b4b8eabeb2083d28f434f6623f`。它只验证临时夹具回退兼容性，未读取或覆盖正式 progress 记录。
