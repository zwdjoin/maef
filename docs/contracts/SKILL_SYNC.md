# MAEF与维护Skill同版更新

用户于2026-11-29明确授权：将Skill能力合入main，以后MAEF更新同时更新Skill，保持原有能力。新增技能是既有框架的补充，核心CLI/任务原语/部署恢复/范围检查/参考契约/历史资产继续保留；不启用完整scheduler或自动合并。

## 单一来源与交付

Canonical Skills 分别位于 `skills/maef-native-development/`、`skills/develop-cloud-environment/` 与 `skills/maef-worktree/`，各自包含 SKILL、按需 reference、界面 metadata 和独立 `sync.json`。`pyproject.toml` 的 `data-files` 将三者分别安装到 wheel 的 `share/maef/skills/<skill-name>/`。三个 Skill 不互相覆盖，也不复制到第二套源码目录；原 Schema 和部署资源的 package-data 不变。

包升级会一起更新该安装环境内随包交付的Skill。源码工作区读取skills目录；wheel安装者可通过`python -c 'import sysconfig; print(sysconfig.get_path("data"))'`定位安装前缀，再找share/maef/skills。该位置不是宿主自动发现证明，工具不改用户全局配置或覆写其他位置已复制的Skill。外部副本需要单独审查差异并更新。

## 同步检查与更新流程

默认 `python scripts/verify_skill_sync.py` 只读对照：框架版本、`src/maef` 维护代码与资源、相关 `docs/contracts`、`pyproject.toml`、同步验证脚本、Skill 打包脚本，以及三个 Skill 除各自 `sync.json` 外的完整文件摘要集合。主清单记录三个 Skill 的源码摘要；Cloud 与 Worktree Skill 各有本地 `sync.json`，记录自身框架版本、文件摘要和复核说明。新增、删除、修改均可产生漂移；只改普通测试或报告不强迫改Skill正文。缺清单不能算通过。

1. 完成获授权框架修改，确认原有能力的兼容性与回归。
2. 复核对应Skill说明/经验/限制；有行为变化就同步改正文，无相关语义变化也需明确记录复核理由。
3. 显式执行`python scripts/verify_skill_sync.py --refresh --review-note '本次能力变化及Skill核对内容'`。
4. 同一PR提交代码、必要Skill变更和同步记录，再运行默认只读检查与受影响测试。CI禁止自动refresh。
5. 构建 wheel 后运行 `python scripts/verify_skill_sync.py --wheel /path/to/package.whl`，分别检查三个 Skill 在 wheel 中的完整文件集合与字节对应，随后执行源码目录外 wheel 功能验证。
6. 生成 Codex Plugin 与独立 Skill ZIP 时使用 `python scripts/package_skill_plugin.py --output-dir /tmp/maef-plugin-build`。Plugin onboarding 仍指向原生协作 Skill；输出目录同时生成 `develop-cloud-environment-skill.zip` 和 `maef-worktree-skill.zip`，分别独立分发。打包器从指定 Git commit 读取所有输入，校验三份同步清单和工作区未偏离，各 Skill ZIP 携带版本/来源元数据。

清单中的review-note是可审查的本地陈述，不认证身份、不证明真实语义同步，也不能自动批准契约。CI无法理解所有语义，独立评审仍需核对说明与实现。刷新摘要不能取代修复、删掉测试或接受已知不一致。

## 多宿主只读分发诊断

`python scripts/verify_skill_sync.py --distribution-audit --scan-dir PATH` 只扫描显式给出的根目录；可重复传入 `--scan-dir`，并以 `--package ZIP` 对照 Skill/Plugin ZIP。默认 JSON，可用 `--format text` 输出人类可读报告。诊断包含每个 Skill 行为文件的大小和 SHA-256、缺失/额外文件、版本/来源元数据及指定发行包的完整文件集合。`sync.json` 与 `MAEF_VERSION.json` 是元数据，避免自引用摘要；后者按字段校验而非与源码逐字节比对。两个 Skill 的安装位置、版本与文件摘要分别核验。

文件存在、注册、启用、宿主发现和实际加载是独立状态。注册快照只能证明其自身范围内记录的观察；未匹配条目不证明宿主未注册，状态仍为 `UNKNOWN`。发现和加载仅在显式提供宿主报告的路径及证据后标记；文件系统扫描本身不会证明宿主选择或加载。诊断按 Skill 分别核验文件摘要和版本来源。路径默认隐藏个人主目录；扫描只读，不进行安装或清理。

## 不变的能力与范围

不更名现有入口，不更改任务/Schema语义、不迁移数据库、不改全局Skill/项目配置或仓库保护，不删除历史实现。Skill只在原生缺口明确且获授权时建议确定性辅助工具。同步工具验证交付一致性，不能证明Agent加载、安全隔离、生产验收或用户批准。
