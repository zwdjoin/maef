# 本地库存管理

Python 3.11+ 标准库小系统，提供持久化商品清单、库存增减、CLI 和本机 HTTP API。
此示例用于 MAEF 原生多 Agent 协作验证，不提供鉴权、多机一致性或公网生产部署能力。

从 MAEF 仓库根目录运行：

```sh
export PYTHONPATH="$PWD/examples/native_inventory"
python3 -m inventory --data /tmp/my-inventory.json add BOOK --name '笔记本' --quantity 10
python3 -m inventory --data /tmp/my-inventory.json adjust BOOK --delta -2
python3 -m inventory --data /tmp/my-inventory.json list
python3 -m inventory --data /tmp/my-inventory.json serve --port 8000
```

退出服务用 Ctrl+C。数据路径由用户选择；重启 CLI/服务仍读取该文件。首次使用请选一个不存在的专用文件，勿指向其他应用的数据。
SKU 允许1～40位ASCII字母、数字、下划线和短横线；库存范围0～1000000000。扣减后不能负数。
业务错误以JSON写stderr并退出2，正常结果写stdout；serve的本机地址提示写stderr。

HTTP 服务只绑定 loopback。可在另一个终端调用：

```sh
curl -s http://127.0.0.1:8000/items
curl -s -H 'Content-Type: application/json' -d '{"sku":"PEN","name":"钢笔","quantity":3}' http://127.0.0.1:8000/items
curl -s -H 'Content-Type: application/json' -d '{"delta":-1}' http://127.0.0.1:8000/items/PEN/adjust
```

创建成功201，查询/调整200；非法输入400、未知商品或接口404、重复SKU或库存不足409、存储错误500。
正文仅接受约定字段和JSON object，最大64KiB。损坏的存储文件会报错，不会自动重建覆盖。

测试：

```sh
PYTHONPATH=examples/native_inventory python3 -m unittest discover -s examples/native_inventory/tests -v
```
