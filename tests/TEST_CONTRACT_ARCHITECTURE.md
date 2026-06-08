# tests 契约测试说明

`tests/` 存放插件侧离线契约测试。这里不引入上游 `aluid_wiki_data` 采集清洗逻辑，只用最小 release fixture 验证插件能否正确消费云端发布产物。

## 文件职责

- `test_wiki_release_contract.py`：覆盖 `utils/wiki_sync.py`、`utils/wiki_data.py`、`utils/wiki_render.py` 的最小 release 契约。
- `fixtures/wiki_release/package/`：一个 release-shaped 数据包目录，用于测试时临时打成 `wiki_data.zip`。
- `TEST_CONTRACT_ARCHITECTURE.md`：本文件，说明测试边界和读取顺序。

## fixture 结构

- `manifest.json`：数据包自身 manifest，schema major 使用 2。
- `ships.json`、`equipments.json`、`augments.json`、`stages.json`：四类索引，每类 1 条记录。
- `aliases.json`：同时覆盖嵌套 alias 和扁平 alias。
- `ships/`、`equipments/`、`augments/`、`stages/`：detail JSON。
- `renderer/preview_renderer.py`：最小共享 renderer，返回可断言的 HTML 字符串。
- `assets/`：本地资源路径 fixture，用于验证 asset URL 解析。

## 运行方式

```bash
python -m unittest discover -s tests
```

测试目标是固定插件侧消费契约：URL 解析、sha256 校验、安全解压、detail path 越界拦截、renderer 加载和本地模板快照回退。
