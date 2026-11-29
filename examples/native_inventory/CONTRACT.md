# 原生多Agent验证：本地库存管理小系统

本轮用户授权真实小系统开发与技能改进，主Agent选择此有界示范范围。接口为本验证任务内部约定，不批准MAEF/UIM公共契约。仅标准库Python3.11+，不改MAEF运行核心，不部署公网，不迁移既有数据库。

## 用户可用行为及验收

用CLI或本机HTTP API创建商品、查看列表、调整库存；数据文件持久化，重启仍可读取。库存不得负数，重复SKU拒绝，并发调整不丢更新。不同数据文件互不影响。无登录/价格/多机/公网服务承诺。

## 固定接口（实现前建立）

包路径examples/native_inventory/inventory；运行PYTHONPATH=examples/native_inventory python -m inventory --data /tmp/inventory.json <command>。

- shared.py（主Agent）：InventoryError(code,message,status)，属性code/message/status。继承Exception。to_dict()返回{"error":{"code":code,"message":message}}。
- store.py（storage Agent）：InventoryStore(path)，list_items()->list[dict]，create_item(sku,name,quantity)->dict，adjust_stock(sku,delta)->dict。商品字段恰为sku/name/quantity，按sku排序。错误统一InventoryError，不向调用者泄漏I/O异常正文。缺数据文件为空库，操作使用父目录inode合作flock（同目录不同文件保守串行，不创建可与数据路径碰撞的锁文件）、更新原子替换；同数据文件跨Store/进程并发无丢更新。持久格式内部可选，文件损坏不得静默重建。失败不改变原数据。使用者自行选择本地文件，不作为敌对文件系统安全边界。
- SKU为ASCII [A-Za-z0-9_-]{1,40}；name为str，trim后1～120字符；quantity为int且非bool，0～1000000000；delta为int且非bool、非0，调整后数量同范围。name需能严格UTF-8编码；无法解析的循环符号链接等无效数据路径统一INVALID_INPUT/400，读写已选存储的I/O错误或损坏数据为STORAGE_ERROR/500。错误INVALID_INPUT/400，NOT_FOUND/404，DUPLICATE_SKU/409，INSUFFICIENT_STOCK/409，STORAGE_ERROR/500；超上限INVALID_INPUT/400。
- cli.py及__main__.py（transport Agent）：--data必填；list；add SKU --name NAME --quantity INT；adjust SKU --delta INT；serve --port PORT（默认8000）。JSON输出stdout：列表{"items":[...]}、创建/调整{"item":{...}}；错误JSON stderr，业务错误exit2，解析错误沿用argparse exit2。无日志混入JSON。
- server.py（transport Agent）：make_server(path,host='127.0.0.1',port=0)返回ThreadingHTTPServer供CLI或测试使用；只允许loopback绑定。GET /items ->200 {items:[]}；POST /items body {sku,name,quantity}->201 {item:{}}；POST /items/{sku}/adjust body {delta}->200 {item:{}}。统一错误JSON及上述HTTP状态。拒绝未知字段、非object/畸形JSON、未知路径、超过64KiB body；响应Content-Type application/json; charset=utf-8及Content-Length。无需CORS/浏览器页面。

## 原生分工及共享路径

主Agent维护此契约、shared.py、包__init__.py、顶层状态、证据和技能。storage Agent独占store.py；transport Agent独占cli.py、server.py、__main__.py及示范README；test Agent独占tests/。共享worktree但路径不重叠，禁止Agent自行git add/commit，主Agent稳定集成后提交。契约疑点先消息协调，不私自更改其他Agent文件。

所有Agent先核对实际cwd、分支、HEAD，读取维护Skill及此契约，并返回实际命令/退出码/发现。测试Agent可先独立写用例，完整执行等待实现。原生Agent协作并非权限沙盒或不同凭据证明。

## 验证命令及交付边界

PYTHONPATH=examples/native_inventory python -m unittest discover -s examples/native_inventory/tests -v。
维护层全量使用具备contracts依赖的既有Python环境。HTTP验证使用真实loopback临时端口，CLI跨进程验证持久化；数据仅在临时目录。本轮不启动后台常驻服务、不安装全局Skill，不合并/发布。独立Reviewer基于准确实现SHA只读审查，修复后复验。证据绑定实现SHA；文档提交不自引用SHA。
