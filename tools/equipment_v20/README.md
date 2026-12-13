# 装备图鉴 V20

此目录保存图鉴设计样本。插件运行时仍使用已安装的 Wiki 发布包。构建预览不会改动线上渲染器、舰船或兵装模板。

## 本地预览

安装 uv、Chrome 和 Noto Sans TC 字体。使用包含 `releases/latest.json`、`releases/.objects` 和对应七条 `data/cache` 页面缓存的 AL Wiki 工作目录。在插件仓库根目录运行以下命令，输出目录需尚未创建。

```sh
uv run tools/equipment_v20/render.py --wiki /path/to/aluid_wiki_data --output /path/to/v20
```

打开输出目录的 `index.html` 切换七张装备卡，打开 `themes.html` 对照十四种底图。可直接复制完整输出目录进行离线预览。

## 文件与数据

- `render.py` 校验发布包对象，并从舰船推荐表中读取示例舰船的槽位和条件。
- `details.py` 读取七个样本的 Wiki 页面缓存，核对条目 ID 和标题。部分强化与机载槽位信息依赖这些页面，只有公开发布包时无法重建全部样本。
- `card.jinja`、`ground.jinja` 与两份 CSS 负责布局和背景。`assets/` 存放生成的海港水彩与阵营底框。游戏图标和头像在构建时从本地发布包读取。
- 主图与罗盘在左侧文字区、卡片右边缘、卡片顶边和属性栏之间居中。`render.py` 读取图标的透明通道，按可见区域定位。各类图标只需单独设置显示宽度。
- 生成的 HTML、截图和 Wiki 缓存留在输出目录或原工作目录，不随插件提交。
