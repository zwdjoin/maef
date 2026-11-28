# HIST-002 全量对账证据

来源目录 `/Users/zwd/work/project/attach`；比较快照 `3a7662abf17d6060a03a0462a18547914040c31c`。全部历史包只读；本轮不导入/运行其中代码，不将其AGENTS/Skill当当前工作指令。

- packages.json：6包绝对路径、完整SHA256、ZIP CRC、成员/目录项/大小与分类。
- members.json：389原成员的完整字节读取和UTF8、SHA256/CRC/出处/当前精确匹配/符号/能力归属，含临时审阅路径；源身份为archive哈希+member+member哈希，不依赖临时文件。
- package-relations.json：15对包的同路径同字节/不同字节/独有路径和严格包含结论。
- duplicate-content.json：完整内容重复组，保留所有原路径，不自动删除重复。
- semantic-index.json、structure-summary.json：对全部成员的解析/文本读取、源码与测试函数、Schema键/头部索引；测试函数计数不是测试通过数。
- prior-directory-comparison.json：A01与旧Downloads141件相同+2件未有；Native29件相同；无新运行结果推断。
- disposition.json：原件纳入与能力重叠两个层次的分类；主报告定义限定缺失和待验证。
- checks.json：本轮实际全量/关系/引用/源不变/核心批准不变检查结果。
- commands.json：实际主要命令退出码及两次常规错误/修正经过；未隐藏失败，不把静态读取当运行测试。

复现读取/对账（不会执行历史程序）依次运行：

```bash
.venv/bin/python quality/reports/HIST-002/inventory.py
/private/tmp/maef-hist-001/venv/bin/python quality/reports/HIST-002/structure_review.py
/private/tmp/maef-hist-001/venv/bin/python quality/reports/HIST-002/build_matrix.py
/private/tmp/maef-hist-001/venv/bin/python quality/reports/HIST-002/verify.py
```

需要Python3.11和现有隔离环境的PyYAML；若缺失先恢复隔离依赖，不改历史原件。inventory会创建新的临时审阅目录，随后步骤重建记录；重跑结果仍须核对实际源文件集合是否改变。不要只重跑inventory后把尚未重建的能力归属当作完整结果。

本轮没有历史包单测、安装兼容、真实GitHub API、角色加载、源代码纳入或UIM运行结果。原49/26是HIST-001同源证据，其范围不自动扩展到v3.2/v3.3/policy新资产。下一优先按恢复计划保全原件及原测试，再基线验证/适配/修复。
