# 奥特曼格斗进化Neo

用途：了解项目、获取运行方式、目录结构或查找四核心文档入口时先读本文件。固定侧视的 2D 像素格斗游戏，使用 Godot 4.7；当前提供电脑对战、本地双人、训练、角色/场景选择和对局回放，全名册、装甲、武器与本人声音仍在制作中。

## 获取与运行

需要 Git、Godot 4.7 和 Python 3.12+。GitHub 仓库仅托管源码、配置、JSON 数据、`.uid`/`.import` 文本侧车与文档，停用 Git LFS。运行时图片、音频和字体（`assets/`、`addons/`）与制作源稿（`art/`）留在本机。**仅克隆源码无法运行完整游戏**。首次导入前请确认本机运行素材已就位。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements-checks.txt
.venv/bin/python tools/godot_lock.py -- godot --headless --path . --editor --import --quit
```

macOS 双击 `开始游戏.command`。启动器依次使用 `UFENEO_PYTHON`、项目 `.venv`、PATH 中的 `python3`。Godot 可由 PATH 或本机 `GODOT_PATH` 指定。

启动 **开始游戏.command** → 电脑对战/本地双人/训练 → 选人 → 场景与 BGM → 开始。

1P：AD 移动，S 蹲，W 只作组合上方向、不跳跃，**Space（空格）独立跳跃**；J/K/L/O 攻击，U 防御，I 远程，P 必杀，Q 蓄能，E 切已开放形态，N 闪避。I+↖/↑/↗/↘/↙一方向一招；中立与←/→/↓仍为普通远程，不再识别旧搓招序列。O 点按是超重击，按住 O 蓄力后再松开按档出招。2P 使用方向键与小键盘：↑只作组合上方向，**小键盘+独立跳跃**，超重击为小键盘 0。

手柄默认 L3 必杀、R3 独立跳跃、Back 切形态，上方向只参与组合。防御 + 蓄能可爆气，防御 + 投技可挑衅。在「设置 → 键位设置」可重绑并保存，支持手柄 Back，按 Esc 或点击取消可退出绑定。

| 场景 | 操作 |
| --- | --- |
| 标题和选人 | 首屏只显示当前模式可选角色，Tab / 手柄 Y 轮换「可选、全部、奥特曼、怪兽、宇宙人」。年代和作品可叠加筛选。鼠标点击头像再确认，悬停不会换人 |
| 双方操作 | 1P 用 WASD 移动、Q / E 切形态、J 确认；2P 用方向键、小键盘 7 / 9 和小键盘 1。手柄用十字键、肩键和 A。单手柄确认后自动换人，X 可切换当前玩家 |
| 场景与配乐 | 方向键在三列场景中移动并预览，首行向上进入分类，末行向下进入配乐。J / 手柄 A 确认，Esc / 手柄 B 从 VS 返回选场，再返回选人 |
| 暂停与返回 | Enter / Start 暂停，Esc / 手柄 B 逐层返回。从暂停或训练设置打开招式表，关闭时回到原按钮。用 J 确认继续后，松开再按才会出招 |
| 招式表 | F2 开关，点「1P 当前 / 2P 当前」查看各自键位，Q / E 切换分类，PgUp / PgDn 或手柄肩键翻页 |
| 训练与回放 | F1 判定框，F3 进出训练，F5 切换陪练。录制时用 2P 操作，暂停即停止录制。F4 播放回放，进度和校验结果在底部显示 |
| 重新开始 | R 再战，F6 保留模式重新选人 |

所有 I 相关技能的当前制作规则均为远程，包括空中与方向组合；旧版拳脚、冲撞和贴身投技绑定正在逐角色整改，尚未全部完成。

技能按官方资料的原著用途制作，帧数、射程和数值可作适度游戏化；治疗、复活、补能与传送不能改称杀伤技。当前七角仍在补核官方依据，旧角色卡中的攻击化设计不代表定稿。动作与角色生产统一走 Google Flow 图片 + 视频流程并配合 `sprite-gen` 抽帧去背；必要的主游戏实录审后即删。

技能允许治疗、再生、显形和远程防护等辅助用途。灼烧、电击麻痹等状态按角色实际能力逐项接入，不能把计划中的 Buff 写成已实现；逻辑、画面与回放分别验收。

## 目录结构

| 目录 | 职责 |
| --- | --- |
| `core/` | 纯整数 60 tick 确定性模拟、强类型角色组件、状态机与判定（零外部层依赖） |
| `content/` | 规则参数、状态映射、角色定义/招式/状态帧/形态与音频台账 |
| `input/` | 设备输入映射、电脑 AI 与 `UfeInputFrame` 构造（仅依赖 `core`） |
| `presentation/` | 只读表现层：侧视动画、相机取景、PixelFX 特效与声音播放 |
| `ui/` | 主菜单、HUD 安全区与像素套件界面 |
| `app/` | 主游戏装配与运行入口（`app/scenes/main.tscn`、`UfeAppHarness` 挂载接口） |
| `assets/` | 运行时图集、音频、字体、场景资源，特效统一放在 `assets/fx/phase3/`。二进制留本机，JSON 与 `.import` 入库 |
| `art/` | 制作源稿、身份锚、落格帧（仅跟踪 `art/.gdignore`，其余由 `.gitignore` 忽略） |
| `docs/` | 唯一技术与制作手册（仅 `docs/HANDBOOK.md`） |
| `tools/` | 顶层入口仅 `verify.py` 与 `godot_lock.py`；子包 `art`/`audio`/`check`/`maintenance`/`media`/`roster`/`runtime` |
| `tests/` | 回归按对应运行层分组，`fixtures/` 放数据夹具，`review/` 放主游戏审片挂载、输入及关联回归 |
| `third_party/`、`addons/` | 上游第三方源码许可声明与编辑器/输入图标插件 |

## 开发与验证

```bash
.venv/bin/python tools/maintenance/repository_audit.py
.venv/bin/python tools/check/layering.py
.venv/bin/python tools/godot_lock.py -- .venv/bin/python tools/check/gdscript_warnings.py
.venv/bin/python tools/godot_lock.py -- .venv/bin/python tools/verify.py --keep-going
```

完整验证需要图形桌面。默认递归发现 `tests/` 下直接继承 `SceneTree` 的回归入口，运行主游戏窗口输入与页面导航测试，以及检查注册表中的 `verify` 项。结果见 `reports/verification/latest-run.json`，各项最近一次日志在 `reports/verification/logs/`。测试退出时自动清除隔离存档、临时截图和回放。

导入完成后可用 `.venv/bin/python tools/godot_lock.py -- .venv/bin/python tools/verify.py --skip-import --only main_ui_controls main_ui_pages` 单独复查主游戏输入与导航。`logic_2d` 检查战斗逻辑，`pixel_ui` 检查界面，`check.pixel_ui` 检查界面资源。所有 Godot 进程调用仍须经 `tools/godot_lock.py` 串行。源图/视频与音频制作是可选离线工具链（额外依赖见 `tools/requirements-art.txt`），运行游戏不需要 API 密钥或图像/音频生成服务。逻辑检查通过不等于美术或听感通过。

## 四核心文档索引

全仓现行规范收敛为以下四份核心文档，外加角色目录局部卡 `content/fighters/<id>/{MOVES.md,SOUNDS.md}`：

| 文件 | 内容 | 何时读 |
| --- | --- | --- |
| [README.md](README.md) | 项目总览、获取与运行、目录结构、验证命令、四核心索引（本文件） | 了解或启动项目时 |
| [AGENTS.md](AGENTS.md) | 唯一执行准则、手感基线、美术硬门与不可回退战斗规则 | 每轮开工前 |
| [REBUILD_2D_PLAN.md](REBUILD_2D_PLAN.md) | 游戏设计规格、完整招式矩阵（2.5 节）与工程阶段顺序 | 设计或规划招式时 |
| [docs/HANDBOOK.md](docs/HANDBOOK.md) | 六层 DAG 架构、仓库卫生硬门、数据契约、图/视频双模美术与音频流水线、工具链速查与第三方许可 | 查阅工程实现、数据格式、制作管线与工具命令时 |

`REBUILD_2D_PLAN.md` 不移动、不改名，2.5 节章节编号及锚点保持不变；纯源码 Git 基线停用 Git LFS，仅托管源码、配置、JSON 数据、Godot `.uid`/`.import` 侧车与规范文档。
