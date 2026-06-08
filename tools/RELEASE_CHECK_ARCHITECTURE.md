# tools 发布检查说明

`tools/` 存放发布前本地检查脚本，不参与插件运行时命令注册，也不应该被业务模块导入。

## 文件职责

- `check_release_files.py`：发布文件卫生检查。它通过 `git ls-files` 检查是否误提交运行缓存、日志、生成态预览文件，并扫描运行时代码的第三方导入是否已经写入 `pyproject.toml`。
- `RELEASE_CHECK_ARCHITECTURE.md`：本文件，说明工具目录边界和维护方式。

## 检查覆盖

- P0-1 依赖声明：扫描运行时代码里的直接第三方 import，确认 `pyproject.toml` 中存在对应依赖。
- P0-2 运行时路径：阻止 `data/`、公告 cache、井号榜 cache、运行配置和日志进入版本库。
- P0-5 发布产物：阻止生成态预览 HTML/PNG/JSON 进入版本库，并确认开发预览脚本不会被 `package-data` 打包。

## 运行方式

```bash
python tools/check_release_files.py
```

脚本只使用 Python 标准库。后续新增运行时缓存目录、生成态文件或运行时依赖时，应同步更新 `FORBIDDEN_TRACKED_GLOBS`、`IMPORT_TO_DEPENDENCY` 或 `SOURCE_ONLY_FILES`。
