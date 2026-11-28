# 补丁层

本批未应用任何历史代码修复。originals下文件保持原始摘要。

若后续必须修正历史实现：在此保留独立.patch及元数据（源包/member/hash、原因、适用版本、前后测试命令/结果），仅对新的临时副本应用补丁；不可直接改originals、删除失败测试或将修正版摘要冒充原件。

本轮验证设施自身的main基线checkout修正发生在tools/history/validate.py，不是历史代码补丁；首次失败及重试输出均保留在quality/reports/hist-002-batch1/。
