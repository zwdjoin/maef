# 独立审查与修复处置

原生Reviewer：/root/inventory_review，未参与实现。实际通过git archive读取准确提交到独立临时目录，只读审查并真实执行测试。原生实例区分不代表不同凭据/权限隔离。

## 原实现81d406fa81af15338e5472aa1c5f502c367964ff

10项unittest通过（独立快照），但仍发现：

|ID|来源与级别|位置（原SHA）|复现|修复处置|
|---|---|---|---|---|
|NI-01|主Agent，P2|store.py:36～39|create_item('SKU','\ud800',1)抛UnicodeEncodeError而非InventoryError；损坏文件相同name未拒绝|严格UTF-8输入验证，非法输入400，持久损坏500；补三层回归|
|NI-02|独立Reviewer，P2|store.py:57、64|创建stock.json后stock.json.lock被预先占为空锁文件；作为第二库存报STORAGE_ERROR，破坏独立文件语义|改父目录inode合作flock，无锁文件命名碰撞；同目录串行的取舍写入契约/README|
|NI-03|独立Reviewer，P2|store.py:56～59、cli.py:42|Python3.11 Path.resolve自指链接抛RuntimeError；真实CLI exit1并输出Traceback|路径解析边界归一INVALID_INPUT/400，CLI回归精确错误与退出2|

NI-02原复现输出：InventoryError STORAGE_ERROR Inventory storage is corrupt；读取stock.json.lock为b''。NI-03原CLI输出首行Traceback、末行RuntimeError: Symlink loop，exit1。原报告源为Reviewer实际返回，复审者不改工作树。

独立测试真实发现NI-01的13项运行含1 failure、1 error，原输出surrogate-first.*保留。目录锁回归编写时修复已落盘，没有伪称记录了先失败。自指链接初次测试误期望500，但实现按主Agent约定已返回400；lock-first.*保留。契约明确输入路径错误400与持久损坏500后，测试改成精确400，不放宽错误断言。

## 修复8eb58ac8dae2232b4b33c678b779402e4992c1f3

Reviewer再次git archive到/private/tmp/inventory-review-8eb58ac后执行：

```sh
PYTHONPATH=/private/tmp/inventory-review-8eb58ac/examples/native_inventory \
PYTHONDONTWRITEBYTECODE=1 /private/tmp/maef-contracts-py311/bin/python \
-m unittest discover -s /private/tmp/inventory-review-8eb58ac/examples/native_inventory/tests -v
```

实际15 tests，3.132秒，OK，exit0。NI-01～03均关闭；修复差异未发现新增阻断问题。主Agent在准确修复提交另行集成复验15项通过，证据final-verification.json。

限制：macOS/Python3.11，Linux以独立CI为准；网络文件系统、Windows、断电、敌对文件系统及独立凭据/权限隔离均未证明。未将普通本地文件锁称为MAEF调度器或分布式锁。

## Python3.13远端回归增量

首轮head3a66287的远端Ubuntu/Python3.13在循环链接测试失败，3.11/3.12及全部contracts矩阵通过，原始失败证据ci-python313-first-failure.*保留。原因是默认非严格Path.resolve在3.13延迟错误，原修复只转换抛出的RuntimeError不足。修复实现6f6b339f9a89d2ae98332cd3b9e91cb5d180e4d9先严格解析，仅普通FileNotFound回退，测试断言不变；本机3.11重新15项通过，原8eb58ac证据另存。本机没有3.13，当前远端矩阵结果需按PR最新head核对，不把旧head失败抹去。

独立Reviewer已对6f6b339再次git archive复审：15项测试3.422秒、exit0，普通新文件创建及循环链接400另外通过，未发现新增阻断问题。实际本机版本3.11.17，3.13仍须按最新CI判断。
