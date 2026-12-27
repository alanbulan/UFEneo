# 奥特曼格斗进化Neo

Godot 4.8 制作的固定侧视 2D 像素格斗游戏。可对战电脑、本地双人、训练和回放。图鉴展示完整名册，实际能上场的角色和形态以当前模式的「可选」列表为准。

## 获取与运行

**本机已配置好时**，在 macOS 双击 [开始游戏.command](开始游戏.command)，选择模式 → 双方选人 → 场景与配乐 → 开始对战。运行游戏不需要制作工具、网络服务或 API 密钥。Godot AI（MCP）仅用于编辑器调试。

**首次配置时**，准备 Godot 4.8、Python 3.12+ 和匹配当前版本的本机媒体。Git 只同步源码、配置、JSON、Godot `.uid` / `.import` 文本侧车及文档，不使用 Git LFS。仅克隆源码无法运行完整游戏：先将图片、声音和字体放回 `assets/`、`addons/` 的对应位置，特效在 `assets/fx/phase3/`。不需要 `art/` 制作源稿。

在仓库根目录执行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements-checks.txt
.venv/bin/python -B tools/godot_lock.py -- godot --headless --path . --editor --import --quit
```

启动器依次查找 `UFENEO_PYTHON`、项目 `.venv` 和 `python3`。Godot 不在 `PATH` 时，可在本机设置 `GODOT_PATH`，并在导入命令中用 `"$GODOT_PATH"` 替代 `godot`。

<a id="controls"></a>

## 默认操作

| 对战动作 | 1P 键盘 | 2P 键盘（数字区为小键盘） | 手柄 |
| --- | --- | --- | --- |
| 移动、蹲、上方向 | A / D、S、W | ← / →、↓、↑ | 左摇杆或十字键 |
| 独立跳跃 | 空格 | `+` | R3 |
| 轻击、重击、投技、超重击 | J、K、L、O | 1、2、3、0 | X、Y、A、B |
| 防御、远程、必杀 | U、I、P | 4、7、6 | LT、RB、L3 |
| 蓄能、切换已开放形态、闪避 | Q、E、N | 5、`.`、9 | RT、Back、LB |

**上方向不跳跃**。按角色朝向组合方向与远程键即可出招，无需连续搓方向。站立时点按超重击直接出招，按住蓄力，松开或蓄满出手。防御 + 蓄能可爆气，防御 + 投技可挑衅。可在「设置 → 键位设置」重绑，按 Esc 或点取消退出捕获。

| 场景 | 操作 |
| --- | --- |
| 选人 | Tab / 手柄 Y 切换「可选、全部、奥特曼、怪兽、宇宙人」，可叠加年代和作品筛选。点击头像后确认，悬停不换人 |
| 双方操作 | 1P 用 WASD 移动、Q / E 切形态、J 确认；2P 用方向键、小键盘 7 / 9 和 1。手柄用十字键、肩键和 A，单手柄确认后自动换人，X 切换当前玩家 |
| 场景与配乐 | 方向键预览场景，首行向上进入分类，末行向下进入配乐。J / 手柄 A 确认，Esc / 手柄 B 逐层返回 |
| 暂停与招式表 | Enter / Start 暂停，F2 开关招式表。切换「1P 当前 / 2P 当前」查看各自键位，Q / E 切换分类，PgUp / PgDn 或手柄肩键翻页 |
| 训练与回放 | F1 判定框，F3 进出训练，F5 切换陪练。录制陪练时操作 2P，暂停即停止录制。F4 播放对局回放，底部显示进度和校验结果 |
| 重新开始 | R 再战，F6 保留模式重新选人 |

## 开发与验证

主场景是 [app/scenes/main.tscn](app/scenes/main.tscn)。在有本机媒体和图形桌面的环境运行完整回归：

```bash
.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/verify.py --keep-going
```

结果见 `reports/verification/latest-run.json`。单项检查、日志和清理范围见[工程手册](docs/HANDBOOK.md#verification)。自动检查不能代替美术审片或人工听审。

<a id="目录结构"></a>

## 四核心文档索引

| 要做什么 | 从哪里开始 |
| --- | --- |
| 启动游戏、查默认键位 | 本页[获取与运行](#获取与运行)、[默认操作](#controls) |
| 开始开发、核对不可回退的规则 | [AGENTS.md](AGENTS.md) 是唯一执行准则 |
| 查游戏设计、动作覆盖与验收阶段 | [REBUILD_2D_PLAN.md](REBUILD_2D_PLAN.md) · [2.5 招式矩阵](REBUILD_2D_PLAN.md#2.5) · [阶段计划](REBUILD_2D_PLAN.md#milestones) |
| 查工程实现与工具 | [架构](docs/HANDBOOK.md#architecture) · [目录与清理](docs/HANDBOOK.md#layout) · [数据契约](docs/HANDBOOK.md#data) · [美术](docs/HANDBOOK.md#art) · [声音](docs/HANDBOOK.md#audio) · [验证](docs/HANDBOOK.md#verification) · [许可](docs/HANDBOOK.md#licenses) |

各角色特有的招式依据与声音来源只写在 `content/fighters/<id>/MOVES.md`、`SOUNDS.md`。设计目标、当前装机状态和人工审核结论分开记录。
