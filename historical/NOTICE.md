# 历史来源与许可记录

本PR在用户明确授权下，将六个本地交付包的内容恢复到私有MAEF仓库供工程审查。未改写原作者文档、版权行、示例或批准状态。原包/成员完整摘要与别名关系在manifest.json和provenance/。

检查全部248个实体文件及六包映射：未发现独立LICENSE/NOTICE/COPYING文件、显式SPDX/版权条款，包元数据也未声明历史源代码许可证。**本PR不替历史文件补写或推定MIT许可**；原有仓库LICENSE保留，不能以此声称已核实这些历史来源的再分发授权。对外发布/再许可前应补充权利来源信息；当前无发布操作。

外部依赖只有元数据声明，没有将PyYAML/jsonschema/referencing/cryptography/pytest/setuptools等第三方安装包源码、wheel或虚拟环境纳入Git。依赖由各隔离环境安装，其安装日志与版本保留；不是将这些库重新许可或vendoring。

所有现有文件头/引用均原样保留。精确扫描范围与结果见provenance/license-audit.json；未发现明示条款不等于确认无权利限制，也不等于阻止本次已授权的私有历史恢复审查。
