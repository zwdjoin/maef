# V2-A 环境与来源核验

- MAEF 仓库：`/workspace/maef`。
- 分支：`test/issue-136-v1-host-validation`。
- 方案提交基线：`42592b571a14b8a32869db1cc982d0d830dc2d71`。
- 源码验证基线：`756d72cb667af8b8c357be159cb9547ddbd0392e`。
- 临时源码 worktree：`/tmp/maef-v2-source`，`git rev-parse HEAD` 为上述源码 SHA；使用 detached worktree；未改动源码。
- Runtime：Python 3.12（venv 内解释器）；`maef-core 0.5.7`；`maef --version` 输出 `maef 0.5.7`。
- 安装命令：`python3 -m venv /tmp/maef-v2-a-runtime/venv`；`/tmp/maef-v2-a-runtime/venv/bin/python -m pip install --no-deps /tmp/maef-v2-source`。
- 安装核验：`maef.__file__` 在 venv 的 `site-packages/maef/`；`maef_core-0.5.7.dist-info/direct_url.json` 为 `{"dir_info": {}, "url": "file:///tmp/maef-v2-source"}`。wheel SHA-256：`dd9089f8af4b22e5414aaf1e9d607483cb03802ab76074c7412b67f817bc859e`（构建输出）。
- 验证 fixture 根目录：`/tmp/maef-v2-a-runtime/projects/`；归档 fixture 定义、原始日志与 manifests 位于本目录下 `fixtures/`、`logs/`。
- 实际一次性 fixture 驱动程序已保存为 `logs/v2-a-fixture-driver.py`；运行命令为 `/tmp/maef-v2-a-runtime/venv/bin/python /tmp/maef-v2-a-runtime/run_experiments.py`。脚本只创建/替换 `/tmp/maef-v2-a-runtime/projects/<Fixture-ID>` 并调用隔离 venv 的 MAEF CLI，不访问消费项目。
- 网络没有用于运行 fixture；CLI 查询均为本地操作。
- 未使用真实产品任务、消费项目、正式授权或产品仓库工作树。

可复核命令：

```sh
git -C /tmp/maef-v2-source rev-parse HEAD
git -C /tmp/maef-v2-source status --short
/tmp/maef-v2-a-runtime/venv/bin/maef --version
/tmp/maef-v2-a-runtime/venv/bin/python -m pip show maef-core
/tmp/maef-v2-a-runtime/venv/bin/python -c 'import maef; print(maef.__file__)'
cat /tmp/maef-v2-a-runtime/venv/lib/python3.12/maef_core-0.5.7.dist-info/direct_url.json
```
