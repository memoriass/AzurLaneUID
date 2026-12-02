# aluid_help 帮助模块架构说明

`aluid_help/` 负责插件帮助图生成和 gsuid-core 帮助系统注册。它是展示型模块，不参与 Wiki 数据包同步和业务数据查询。

## 命令入口

- 服务名：`SV("AL帮助")`
- 命令：`al帮助`、`al幫助`；两种写法共用同一张帮助图。
- 入口文件：`__init__.py`

入口函数 `send_help_img()` 调用 `get_help()` 生成帮助图并发送。模块还通过 `register_help("AzurLaneUID", "al帮助", Image.open(ICON))` 注册到 gsuid-core 帮助系统。

## 文件职责

- `__init__.py`：命令注册、帮助系统注册。
- `get_help.py`：帮助图生成逻辑和图标路径常量。
- `help.json`：帮助内容数据源，通常包含命令名、说明、参数示例等。
- `port_art/`：手册封面、拉菲头像、分类道具和指令插画。插件根目录的 `ICON.png` 和包内的 `avatar.png` 使用同一张头像，分别供插件目录和已安装的 Python 包读取。
- `get_help.py` 按分类名称选取道具。分类与第一列共用图标中线和文字起点。排版使用 GsCore 自带的 MiSans 字体，章节高度随指令行数变化。
- `port_art/commands/`：每个指令的 PNG 图标。文件名与帮助条目的 `name` 相同。卡片显示的命令来自 `eg`，渲染器会添加 `al` 前缀。
- `HELP_MODULE_ARCHITECTURE.md`：本文件。

## 关联模块

- `gsuid_core.help.utils.register_help`：将插件帮助接入核心帮助列表。
- `gsuid_core.utils.image` 相关能力：帮助图生成时可能间接使用。
- 顶层插件前缀：帮助命令受 `AzurLaneUID/__init__.py` 注册的前缀影响。

## 常见维护入口

- 新增命令后帮助未更新：先改 `help.json`，再确认 `get_help.py` 是否按字段渲染。
- 帮助图图标缺失：看 `get_help.py` 的 `ICON` 路径。
- 帮助注册失败：看 `__init__.py` 中 `register_help()` 参数。

## 模型读取顺序

1. `HELP_MODULE_ARCHITECTURE.md`。
2. `help.json`。
3. `get_help.py`。
4. `__init__.py`。

## 维护边界

- 帮助模块只描述命令，不承载业务逻辑。
- 新命令的真实行为仍以对应业务模块文档和入口为准。
- 更新帮助内容时同步检查命令是否已经实际注册，避免文档超前于功能。

<details>
<summary>角色参考与 ImageGen 绘图提示词</summary>

角色外观参考本地 Wiki 资源包 `resource/ship_card` 的原皮立绘和 `resource/ship_icon` 的头像。标枪、拉菲出现在横幅中。两张九宫格按从左到右、从上到下的顺序切分。帮助入口使用单独绘制的蛮啾。

**九宫格共用提示词**

One professional Azur Lane chibi emote sprite atlas, a SQUARE canvas with 3 columns x 3 rows of EXACTLY NINE disconnected individual die-cut emotes. Equal invisible square cells; each character + hand-held prop is centered in its own cell, fully contained with 10% empty margin on all four sides, no crossed cell boundaries. True transparent background in every gutter and around figures. No frames, panels, words, lettering or cell lines. Bust/head and hands only, BIG expressive face occupies most of each cell. Clean warm dark colored ink, solid crisp anime cel shading, luminous eyes, high readability at 80px, cute authentic Japanese mobile game emotes, fine white sticker contour. Use the supplied Azur Lane original costume sheets as identity reference; match each girl's characteristic hair, hair accessories, eyes, collar and uniform exactly. Three different characters in each row, read left to right.

**图鉴与配装**

Top row: Enterprise with peaked cap proudly saluting next to a tiny carrier aircraft; Akashi green catgirl studying a chunky gray turret in her oversized sleeves; Ayanami red mechanical hair horns unsheathing her red-edged sword. Middle row: Javelin purple ponytail with tiny crown excitedly holding a folded sea map; Z23 blonde navy beret carefully flipping through a blue card index box; Laffey twin white pigtails and bunny hairpins sleepily reading an open manual. Bottom row: Belfast silver-haired maid presenting a miniature dual naval turret on a tray; Akashi peering through an enormous magnifying glass at a gray gear; Z23 holding up two blank colored luggage tags and pointing from one to another. Strong asymmetry in pose, preserve each identity. Render only this ready-to-slice atlas.

**情报与维护**

Top row: Saratoga pink hair black ribbons white cape joyfully announcing through a red megaphone; Javelin purple ponytail with miniature gold crown happily lifting a golden trophy; Enterprise peaked white cap wearing a radio operator headset touching one ear. Middle row: Akashi green cat ears raising a large adjustable wrench; Laffey silver twin pigtails sleepy bunny clips peeking over neatly stacked supply crates; Belfast silver hair maid gracefully winding a large brass clockwork key held in her hands. Bottom row: Z23 blonde navy beret carefully inspecting a clipboard with a magnifying lens; Unicorn lavender twin buns black ribbons gently putting one small parcel into an open box with her tiny white unicorn plush peeking over; Akashi straining comically to carry a large bulging stack of tied supply parcels. Distinct expressive faces and clear props. Render only the ready-to-slice atlas.

**横幅**

Single premium Azur Lane Japanese gacha in-game illustrated guidebook cover background, very wide panoramic 3:1 landscape. Close-up of Javelin (purple ponytail tiny gold crown and dark blue scarf, right girl on reference sheet one) and Laffey (sleepy silver twintails, bunny hair clips, pink outfit, left girl on reference sheet two) leaning together over one open cream notebook and pointing out to a quiet morning port. Intimate expressive cropped waist-up gesture, both faces in the rightmost 40% of canvas, eyes between 30% and 48% from top, character group fully on right. Lovely colored fine clean anime outlines, exquisite soft watercolor and pale warm pigment accents, slightly textured off-white paper. Gentle cel shadows, sunlit pale turquoise sailor collar details, seafoam, lavender, peach. Composition deliberately asymmetrical: the entire left 52% is a luminous ivory sea mist clearing with only a whisper of distant tiny pastel masts and water, suitable for dark blue large typography added later. The figures, harbor and water DISSOLVE organically at the lower edge in watercolor pale blue and ivory paper wash across the entire width. No solid band, no dark panels, no frames, no writing or logo anywhere. Premium printed game artbook art direction, beautiful sculptural faces, recognizably accurate costumes, no excessive sparkles, avoid vivid dark sapphire from an action poster.

**分类道具**

Square transparent sprite sheet, four individual premium Azur Lane inventory item stickers in a strict 2x2 grid with generous transparent gutters. Exactly ONE separate isolated game item per quadrant, equal size, each fills about 65% of its cell. Illustration style matches the depicted character sticker's soft ink/cel coloring, fine navy-gray keyline and warm pale highlights. No characters, people, text, numbers, labels, backing circle, background, panel or drop shadow. Top left an open mint-blue naval logbook with coral ribbon bookmark and illustrated little ship on one page. Top right a chunky blue miniature double-barrel turret on a golden gear base, angled up left. Bottom left a vintage periwinkle maritime radio handset with small antenna and peach signal waves. Bottom right a little coral toolbox with a single mint wrench poking out. Compact clear silhouettes designed for display at 60 pixels, playful painted anime-game object icons, port supply desk motif, slightly turned three quarter view. Pure transparency around every object.

**插件头像**

An official-quality fan-drawn Azur Lane plugin avatar designed for a SMALL CIRCULAR UI profile icon. Use only Laffey, the girl at the LEFT in the first reference sheet, in her original costume: soft snowy silver-white twintails with lavender shadows, red sleepy eyes, tiny upright white rabbit ornaments with red accents, delicate pink collar. Second reference shows unrelated UID app icon compositions; use ONLY the tight circular portrait framing, no character elements from that reference. One large expressive sleepy face fills 75 percent of a SQUARE canvas, a faint smile, one sleeve near chin, faces viewer in slight three-quarter. Close crop, both eyes large and legible at 40px, tiny hint of hair ties at top, airy moonblue and mint backdrop with a minimal coral accent. Premium Japanese game chibi look, delicate colored lines, matte cel shading, soft crisp contours. No words, letters, numbers, logos, watermarks, extraneous objects or frames. Full bleed square artwork: we will add a round frame and crop it in code.

**帮助入口**

Single premium Azur Lane chibi help emote: the game's bright yellow Manjuu chick mascot wearing a white sailor cap with a navy band, perched on an open dark blue harbor guidebook with one tiny anchor, lifting one wing to welcome the player. Gold beak, black oval eyes, round chick silhouette, expressive. Chibi game sticker with crisp warm dark ink outlines, white outer diecut contour, clean cel shading. SQUARE image. Entire silhouette contained with 10 percent blank margin. True transparent background. No lettering or words.

</details>
