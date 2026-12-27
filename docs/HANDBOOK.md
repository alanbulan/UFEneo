# UFEneo 工程与制作手册

[启动与按键](../README.md) · [工作规则](../AGENTS.md) · [招式矩阵](../REBUILD_2D_PLAN.md#2.5)

[架构](#architecture) · [目录与清理](#layout) · [数据](#data) · [美术](#art) · [音频](#audio) · [命令](#verification) · [许可](#licenses)

<a id="architecture"></a>

## 1. 架构总览与六层单向依赖（DAG）

Godot 4.8 负责装配、显示和设备接入，战斗由整数模拟每秒推进 60 tick。输入与表现的数据流：

```text
设备 / 回放 → UfeInputFrame → UfeInputBuffer → UfeMatchDirector (60Hz)
            → 独立状态与判定 → 状态快照 → UfeSideView (只读)
```

### 1.1 六层单向依赖与确定性硬门

| 层 | 允许依赖 | 禁止边界与核心职责 |
| --- | --- | --- |
| `core` | 无（仅消费传入纯数据） | 禁止任何外部层及 `tests/`；禁止 `rand*`/`Time.`/`OS.get_ticks`/`Input.`；仅整数 `x` 与离地 `height` |
| `content` | `core` | 规则配置、状态映射、角色定义/招式/状态帧/形态与台账加载；不依赖 `presentation`/`ui`/`app` |
| `input` | `core` | 设备输入映射、电脑 AI 与 `UfeInputFrame` 构造；不依赖 `presentation`/`ui`/`app` |
| `presentation` | `core`、`content` | 严格只读模拟快照（KO 慢放副本除外）；禁止写活模拟 `stats`/`combat`/`motion`/`state`/坐标 |
| `ui` | `core`、`content`、`input`、`presentation` | 主菜单、HUD 安全区与像素套件界面；禁止反向引用 `app` |
| `app` | `core`、`content`、`input`、`presentation`、`ui` | 主场景 `app/scenes/main.tscn` 装配层，通过 `UfeAppHarness` 抽象挂载审片逻辑 |

- **运行层零 `tests/` 引用**。`tools/check/layering.py` 检查 `.gd` 全局类名和资源路径，另查 `.json`、`.tscn`、`.tres` 与 `.gdshader` 中的跨层路径。主场景依赖 `UfeAppHarness`，分段切换、输入驱动、审片文字和逐帧输出由 `tests/review/cli_harness.gd` 管理。
- **指纹纯净性**：图像、音频与字体路径不进入 `content_fingerprint` 与 `state_hash`。

### 1.2 核心架构模块与职责拆分

| 模块 / 类 | 文件路径 | 核心职责与协议 |
| --- | --- | --- |
| `UfeFighter` | `core/fighters/fighter.gd` | 角色状态入口；持有强类型三组件并对外提供 `visual_pose()` 单源站姿协议 |
| `UfeFighterStats` | `core/fighters/fighter_stats.gd` | `hp`、`energy`、`stamina`、`stun`、`stun_immune`、`chill_ticks`、`chill_percent` |
| `UfeFighterCombat` | `core/fighters/fighter_combat.gd` | `buffer*`、`connected`/`confirmed`/`blocked`、`combo*`、`invulnerable`、`thrower`/`throw_age`/`throw_damage_done`、`power`、`absorbed`、`stamina_delay`、`round_score`、`hit_groups` |
| `UfeFighterMotion` | `core/fighters/fighter_motion.gd` | `jump_*`/`direction`/`duration`/`chase_window`/`land_window`/`bounce_*`、`crush_*`、`hit_pose`/`hit_crouch_guard_resume`/`pose*`、`ko_grounded_pose`、`throw_*`/`release_*`/`capture*` |
| `UfeStateRules` | `core/states/state_rules.gd` | 状态分组、谓词（`is_airborne_state`/`is_crouch_state`/`is_guard_state`/`is_guardable_state`）与舞台边界单一事实源（`STAGE_LEFT = 28`、`STAGE_RIGHT = 1252`、`clamp_stage_x()`、`stage_pair_shift()`） |
| `UfeMatchDirector` | `core/combat/match_director.gd` | 60Hz 主步进管线，负责输入消耗、物理推进、判定调度与状态迁移 |
| `UfeMatchFingerprint` | `core/combat/match_fingerprint.gd` | 内容指纹 `compute()` 与确定性序列化 `state_hash()` |
| `UfeInputBuffer` | `core/combat/input_buffer.gd` | 上下文映射 `command_state()`、缓冲 `remember()`（8 tick、保留最近 2 条）与取消释放 `release()` |
| `UfeHitResolver` / `UfeMeleeHitGroups` | `core/combat/hit_resolver.gd`、`core/combat/melee_hit_groups.gd` | 攻击框命中、防御结算与独立实体多段命中（`hit_groups` 独立计数） |
| `UfeThrowResolver` / `UfeCaptureResolver` | `core/combat/throw_resolver.gd`、`core/combat/capture_resolver.gd` | 双方推进后按抓点配对投技、3 tick 拆投窗口与多段捕获 |
| `UfeProjectileResolver` | `core/combat/projectile_resolver.gd` | 逐帧 `shots[]` 弹道推进、反射（保留原招来源并转移归属）、吸收与持续束追踪 |
| `UfeBattleTransform` | `core/combat/battle_transform.gd` | 战斗变身切换、形态条件与回合内形态保持 |
| `UfeContentDatabase` | `content/content_database.gd` | `_json_cache` 深拷贝缓存，加载招式时应用 `UfeFeelRules` 并执行 `UfeMoveData.validate()` 断言 |
| `UfeSideView` | `presentation/side_view.gd` | 只读表现视图；`_animation(f, manifest)` 仅保留开场/胜负覆盖、缺省回退与图集映射 |
| `UfeBattleEffects` | `presentation/battle_effects.gd` | 管理投射物、挂件、状态覆盖层与拖尾，返回参与镜头取景的持握实体，换局清空采样历史 |
| `UfeBattleScreen` | `app/battle_screen.gd` | 装配 640×360 原生视口、战斗视图和 UI，随窗口调整外层缩放。按玩家记录最近使用的设备，向 HUD、招式表和训练面板同步提示 |
| `UfeInputRouter` | `input/devices/input_router.gd` | 配置或热插拔时重建按键与手柄映射。菜单按下的键在释放前从战斗轮询中排除 |
| `UfeBattleHUD` | `ui/battle_hud.gd` | 管理常驻安全区、血量、拒招原因、模式与回放提示，记录招式表的来源面板和焦点 |
| `UfeReplayMatch` | `app/replay_match.gd` | 用录像中的人物和出场形态装配候选对局，验证内容指纹后交给主场景切换 |
| `UfeAppHarness` | `app/app_harness.gd` | `app/game_app.gd` 运行期审片抽象基类，通过 `--harness=res://tests/review/cli_harness.gd` 注入 |

主游戏先处理重绑弹窗和下拉框，再把事件交给前台页面或战斗菜单。Start 与键盘暂停在事件入口消费一次。招式表从实战直接打开时，关闭后继续实战。从暂停或训练设置进入时，关闭后回到原面板，期间保持模拟冻结。

选人页的「可选」筛选、头像状态与确认共用 `UfeRosterModel.selection_issue()`。`PixelChoice` 在原生视口内展示选项和接收遮罩点击。`content/presentation/supers.json` 中 `portrait_faces_left` 只标记原图朝左的特写，缺省为朝右；选人、暂停和必杀特写按所在一侧决定是否翻转，普通头像和战斗帧不套用这个标记。VS 同时测量双方整段登场的脚底锚点与轮廓，统一倍率。

图鉴用 `PixelChoice` 的选项元数据筛选类别，搜索和分类共用 `query_page()`。无匹配时隐藏旧形象与资料，跳转到指定角色时重置筛选。列表选择只切换图集，画布、根点和像素范围由资源检查验证。

`UfePlayerSettings` 仅合并改动项，先写同目录临时文件再替换正式设置。音量拖动时即时试听，松开或退出时提交。场景方向导航只更新预览，确认、保存其他场景偏好或离开选场页时写入。

`game_app.gd` 中的 `_live_inputs()` 为每个玩家选择一种输入来源。陪练优先于本地 2P 与电脑，回放直接解包录像。`_advance_match()` 统一步进和记录实际输入，`_present_match()` 只读呈现。回放末尾等待结算和声音结束后校验一次，保留结论直至重播或换局。再战和载入成功都清空上一局的 HUD 与训练记录，陪练磁带保留到主动开始新录制。

常驻 HUD 在两侧能量槽之间显示模式与操作提示。出招失败提示沿用模拟的 `move_denied` 事件，保留 60 个模拟 tick，优先显示冰霜状态。训练面板记录最近四次输入变化，F1 调试历史独立保留最近十二次。普通对局跳过训练输入图标的创建和帧数据排版。关闭 F1 时仍记录输入，只在打开后生成调试文字。

### 1.3 单源站姿与序列化协议

- **强类型序列化等价**：`UfeFighterStats`、`UfeFighterCombat`、`UfeFighterMotion` 均提供 `duplicate_state()`、`from_dict()`、`to_dict()`，保留条件键语义（如空 `hit_groups` / `capture*` 不写入无用键），保证重构前后 `snapshot()` 与 `state_hash()` 完全等价。
- **`UfeFighter.visual_pose()`**：统一返回 `{"key", "tick", "move_sprite", "state_tick", "move_tick"}`，将移动（`walk_forward`/`walk_back`）、跳跃、击飞（`launch_rise`/`launch_fall`）、受击、被投、捕获与变身入场的动画名决策收敛至 `core`，`animation_key()` 直接复用；`UfeSideView._animation(f, manifest)` 仅做开场/胜负仪式覆盖、缺省剪辑回退与图集矩形/锚点查表。
- **确定性加载校验**：`UfeContentDatabase` 读取 JSON 后返回 `duplicate(true)` 深拷贝，并在 `fighter()` 加载阶段对每条招式跑 `UfeFeelRules.apply_move()`、`ensure_crush_charge()` 与 `UfeMoveData.validate()` 断言（校验方框正尺寸、合法 `origin_by_frame`、返航武器 `integer_path`、`chill`、`self_heal`、`hit_groups`、`capture` 等）。

---

<a id="layout"></a>

## 2. 目录白名单与仓库卫生硬门

六个运行层的职责见[架构表](#architecture)。[仓库审计](../tools/maintenance/repository_audit.py)随完整回归执行，检查目录、依赖工具、资源路径、敏感内容与 Git 跟踪范围。

| 检查域 | 白名单与强制规范 |
| --- | --- |
| 根目录文件 | 仅 `.editorconfig`、`.gitattributes`、`.gitignore`、`AGENTS.md`、`README.md`、`REBUILD_2D_PLAN.md`、`project.godot`、`开始游戏.command` |
| 项目目录 | 六层 `app/`、`ui/`、`presentation/`、`input/`、`content/`、`core/`，以及 `assets/`、`art/`、`docs/`、`tests/`、`tools/`、`third_party/`、`addons/`。另有本机输出 `reports/` |
| `docs/` | 仅本手册 `HANDBOOK.md` |
| `art/` | 本机制作源只放在 `fighters/`、`audio/`、`shared/`，不按日期另建顶层目录。Git 仅跟踪 `art/.gdignore` |
| `reports/` | 本机验证与审片输出，Git 仅跟踪 `reports/.gdignore`。临时交接文件 `*.merge.json`、补丁残留和备份不入库 |
| `tools/` 顶层 | 可执行入口仅 `verify.py` 与 `godot_lock.py`（另含 `.gdignore`、`requirements-checks.txt`、`requirements-art.txt`） |
| Python 模块 | `tools/` 下模块名全局唯一，禁止通配 `sys.path` 注入与路径猴子补丁，`ROOT = parents[N]` 必须指向仓库根 |
| 文档 | [四份核心文档](../README.md#四核心文档索引)和 `content/fighters/<id>/{MOVES.md,SOUNDS.md}`。第三方与素材的上游说明、许可和归属文件随组件保留 |
| Git | 单仓、单目录，仅 `main`。不建工作树、备份目录或仓外角色目录，不启用 Git LFS。禁止硬编码凭据和超过 95 MiB 的文件 |

### 清理顺序

1. 先运行预览。`--index` 列出路径、字节数和 SHA-256；本机媒体齐备时还会核对图鉴静图和动画条。
2. 缓存清理仅限 Git 已忽略的工具字节码、排除导入目录下的旧 `.import`、失去来源和导入引用的 Godot 缓存及对应折叠记录。确认范围后再执行第二条命令，完成后重复预览。
3. 其它文件逐一核对消费者、动态路径和 SHA。手动审片输出审完即删，不能把 `reports/` 整棵目录当缓存。原始音源、分轨和在制动作还要核对[制作台账](#audio)。保留有效导入、玩家存档、编辑器设置、虚拟环境和活动锁。

```bash
.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/art/storage.py --index
.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/art/storage.py --clean
```

### 2.1 `tools/` 子包职责与 GDScript 零警告硬门

| `tools/` 子包 | 职责 |
| --- | --- |
| `tools/art/` | 角色全流程 CLI（`character_pipeline.py`）、I2V 抽帧（`video_frames.py`）、像素提取（`sprite_extract.py`）、落格拼装与受击框派生 |
| `tools/audio/` | Kits 离线分离客户端（`kits_client.py`）、音频处理管线（`pipeline.py`）、状态音效与转写辅助 |
| `tools/check/` | 资源、像素、分层、警告与音频质检门（全部在 `registry.py` 登记） |
| `tools/maintenance/` | 仓库目录、资源路径和 Git 管理检查（`repository_audit.py`） |
| `tools/media/` | 图鉴原生化与缩放（`catalogue_native.py`、`catalogue_rescale.py`）、参考图校验与音频切片度量 |
| `tools/roster/` | 名册编译、图鉴身份、繁简转换与百科资料整理 |
| `tools/runtime/` | Godot 串行环境（`environment.py`）、游戏启动器、页面截图（`capture_ui.py`）与短审片录制 |

**GDScript 零警告硬门**：`project.godot` `[debug]` 段固化全部 12 项严格警告级别 `=2`。Godot 4.8 的 `gdscript/warnings/directory_rules` 默认只排除 `res://addons`，编辑器会省略默认值。由 `tools/check/gdscript_warnings.py` 只读校验配置并全仓扫描（零警告退出码 `0`）：
- `unused_parameter`、`unused_variable`、`unused_signal`、`integer_division`
- `int_as_enum_without_cast`、`shadowed_variable_base_class`、`shadowed_variable`、`standalone_expression`
- `incompatible_ternary`、`confusable_local_declaration`、`confusable_local_usage`、`shadowed_global_identifier`

### 2.2 运行素材

`assets/`、`addons/` 下的本机媒体与 Git 中的 `.import` 侧车按路径配对。首次导入前需有对应版本的媒体原件。`tools/maintenance/repository_audit.py` 检查侧车路径与目录，`tools/check/fx_audio.py` 核对图集、帧范围及音频哈希。特效统一位于 `assets/fx/phase3/`。主游戏运行无需 `art/` 制作源稿。

---

<a id="data"></a>

## 3. 数据格式契约

所有模拟招式与状态轮廓均由 `content/` 下的 JSON 定义；脚底原点为 `(0, 0)`，朝前为 `+x`，离地向上为 `+y`，单位为原生像素。

### 3.1 核心文件契约表

**查当前状态**：选人看 `content/roster/selection.json`、角色定义和 `UfeRosterModel.selection_issue()`；图鉴看 `content/roster/catalogue_display.json`。动作实装核对命令表、招式数据、图集清单和文件哈希。制作记录查单角 `production_plan.json`、`coverage.json`（如有）和角色卡；`content/roster/production.json` 是阶段快照，不代表当前可玩或人工审核状态。

| 文件路径 | 核心字段与结构说明 |
| --- | --- |
| `content/fighters/<id>/definition.json` | 角色基础信息：`id`、`display_name`、`template`、`playable`、`pilot_playable`、`unsupported_moves`、`max_health`、`walk_speed`、`jump_speed`、`body_radius`、`presentation`（`model`/`manifest`/`cell`/`anchor`/`target_height`/`anchor_y`/`impact_sparks`） |
| `content/fighters/<id>/moves/<id>.json` | 招式头字段：`startup`/`active`/`recovery`/`damage`/`hitstun`/`blockstun`/`pushback`/`stun`/`stamina_cost`/`energy_cost`/`kind`/`level`/`unblockable`/`launch`/`bounce`/`knockdown`；逐 tick 显式 `frames[]` |
| `content/fighters/<id>/state_frames.json` | 非招式状态（`idle`/`walk_forward`/`walk_back`/`crouch`/`guard`/`hit_*`/`down`/`wake` 等）逐 tick `sprite`/`dx`/`dy`/`hurtboxes`/`cancel`/`events` |
| `assets/fighters/<id>/animations/manifest.json` | 图集元数据：`schema: 1`、`cell`、`anchor`、`reviewed`、`clips.<name>`（`texture`、`cell`、`anchor`、`anchor_y`、`rects`、`ticks`、`loop`、`atlas_sha256`、`timeline_driven`） |
| `content/templates/<template>/command_table.json`、`content/fighters/<id>/command_table.json` | 命令按当前 `directions`、`buttons`、`states` 与 `priority` 匹配，无 `motion` 字段；方向技标记 `direction_skill: true`，形态命令标记 `transform: true`，不再使用 `quick_cast` / `quick_transform` 重复条目 |
| `content/states.json` | 状态 ID 到 `res://core/states/*.gd` 脚本路径映射（包含 `transform`、`form_entry`、`capturing`、`captured` 全部运行状态） |
| `content/presentation/phase3_projectiles.json` | 全项目飞行道具、光束、刀光、受击与蓄气特效唯一注册表（`texture`、`rects`、`ticks`、`atlas_sha256`、`colors`、`alpha_binary`、`display_scale: [1,1]`） |

**输入显示**：[键位表](../README.md#controls)与[方向槽映射](../REBUILD_2D_PLAN.md#2.5.7)分别维护。`InputGlyphs.show_input()` 第三参数是当前方向候选项，保留二参数与四参数调用；按钮位 `512` 显示跳跃。上方向和跳跃正常检查冲突，重绑保留旧配置格式，未绑定不回退组合别名。F2 每条指令只列一次。未完成的 I 远程改造在单角卡中保留缺口。

### 3.2 招式帧、远程、多段与投技协议

- **单帧最小结构（`UfeMoveData.validate()` 加载期强制校验）**：每帧必填 `sprite`、`dx`、`dy`、`hitboxes`、`hurtboxes`、`cancel`、`events`（方框 `[x, y, w, h]` 须 `w > 0 && h > 0`）：
  ```json
  {
    "sprite": 1, "dx": 0, "dy": 0,
    "hitboxes": [[22, 82, 56, 32]],
    "hurtboxes": [[-22, 100, 70, 50], [-28, 50, 75, 50], [-52, 0, 103, 50]],
    "cancel": ["special", "motion_236"],
    "events": [{"kind": "sound", "id": "light"}],
    "impact_effect": "impact_light", "block_effect": "impact_guard"
  }
  ```
- **图集剪辑结构（`assets/fighters/<id>/animations/manifest.json` 节选，哈希为占位符）**：
  ```json
  {
    "clips": {
      "idle": {
        "texture": "res://assets/fighters/ultraseven/animations/idle/atlas.png",
        "cell": 192, "anchor": [96, 184], "anchor_y": 184,
        "rects": [[0, 0, 192, 192], [192, 0, 192, 192]], "ticks": [10, 10],
        "loop": true, "atlas_sha256": "..."
      }
    }
  }
  ```
- **远程发射与持续束（`shots[]` 与 `origin_by_frame`）**：`kind: "projectile"` 与射线类招式 `frames[].hitboxes` 必须全空，发射只由命中首帧的 `shots[]` 触发，防止贴身误触发近战分支；持续束可在 `shots[]` 中声明 `origin_by_frame`（键为 `move_tick` 十进制字符串，值为 `[x, y]` 整数），未列出的 tick 回退到 `shot.anchor`：
  ```json
  { "effect": "seven_beam_core", "beam": true, "spawn": [17, 132], "anchor": [17, 132],
    "speed": 0, "life": 8, "origin_by_frame": {"6": [17, 132], "8": [19, 130]} }
  ```
  - 完整逐相持束可显式声明 `"tick_clock": "pose"`（仅 `beam: true`、`speed/vy: 0`、无返航路径）：双方推进、触地清招后，按当前 `move_tick` 的 `shots[]` 发射。发射样本为 `age=0`，`life=N` 精确覆盖 `0..N-1` 共 N 个可显示/接触样本；发射当 tick 不预扣寿命，后续随模拟推进，命中停顿不跳相。`origin_by_frame` 与人物当前可见姿势同 tick，落地/中断仍立即清束。不声明的旧弹体维持原推进及快照格式。佐菲 Z/M87/空中 Z 三束使用此契约；这是修复首相缺失的内容指纹变更，不保证兼容旧版本回放。
- **显式返航武器与独立多段招式（`hit_groups`）**：
  - 返航武器（如头镖/光剑掷返）须声明 `weapon_id`、`integer_path`（首点 `[0,0]`）、`return_ticks`、`return_anchor`、`return_anchor_by_tick` 与 `owner_interrupt_policy: "clear"`。
  - `kind: "strike"` 多段实体招式在根定义 `"hit_groups": {"1": {...}, "2": {...}}`，有效帧填正整数 `"hit_group"`；每段在一次发动内最多接触一次并在 `UfeFighterCombat.hit_groups` 独立记账。
- **投技帧对齐（`target`）**：投技帧通过 `target` 指定被投方 `pose`、`sprite`、`facing`、`mode`（`"hold"`/`"release"`）、`grab_point`、`grip`、`root` 及可选 `hold_point_overrides`/`root_overrides`，靠墙时双方整体平移。

<a id="battle-forms"></a>
<a id="第-5-节--combat_designmd"></a>
<a id="指挥定案"></a>

### 3.3 战斗形态、变身与三槽必杀规范

- **形态与变身**：运行配置以 `content/catalogs/battle_forms.json` 为准（`E` 独立形态键触发，命令标记 `transform: true`；`mode` 为 `palette` 调色板切换或 `definition` 完整角色替换，EX 形态切换后保持至 KO 与胜败结算，新局重建）。只有轮廓完全相同、仅换配色的形态可共用帧；八套装甲（亚刻三装甲、布莱泽法德兰、欧米伽四装甲）未各自齐备 S2–S7 动作、武器、技能、声音与回放闭环前不开放。
- **三槽必杀差异规则**：1/2/3 格能量必杀必须对应**三个不同名称、独立整帧人物动作与实际效果差异的技能**（例如近战/投摔、飞刃切割、连续射击、持续光线、抓取爆炸），不得仅靠改名、加粗光束或改数值拆分同一招式；原剧技能确实极少者须绑定角色、版本与可核实依据登记例外。
- **官方依据与改编边界**：角色 `MOVES.md` 按技能登记圆谷、官方播出平台或官方授权出版物的 URL、已读原文、使用者/版本和实际用途；百科仅作查找线索。官方角色页仅列专名时，不能据此推导动作、颜色或攻击用途。帧数、数值、方向与射程可以游戏化，治疗、复活、补能、传送和识破伪装必须保留用途；无据方案不能靠标注「游戏改编」转为定稿。制作状态分开记录来源已核、机制已接、美术已审、运行审片和听审。

---

<a id="art"></a>

## 4. 角色与特效美术流水线（图/视频双模与统一硬门）

制作严格遵循「**先定帧数据与手感 → 训练模式验手感 → 按逻辑时长生产美术**」。美术帧数与每帧 tick 服从帧数据，严禁切肢拼片、骨骼旋转贴肢、静止人物加特效冒充动作或拉长单帧凑时长。

### 4.1 Google Flow 待机锚与带声动作生产

1. **定帧数据与手感**：按[招式矩阵](../REBUILD_2D_PLAN.md#2.5)与 `core/combat/feel_rules.gd` 写定帧数据与手感档，在训练模式实测双向帧差、取消与滑动推退。
2. **官方皮套照定待机架势**：以 `art/fighters/<id>/sources/` 官方非玩具侧视参考定格斗待机架势（两脚外缘间距 ÷ 站高 = `0.65–0.80`，前后脚屈膝，双拳胸前护架，视线朝前）。`tools/art/identity_anchor.py` 产出的 4× 图鉴锚若原生宽 `<60 px` 则仅保证配色与像素块，不得单独作身材参考。
3. **定唯一待机锚**：按[美术硬门](../AGENTS.md#美术硬门)通过本机 Chrome 的 Google Flow（Nano Banana）出图。下载后立即移入 `art/fighters/<id>/flow-<YYYYMMDD>/`，登记 SHA、模型和提示词。用 `character_pipeline.py anchor` 比较分辨率、色数、连通块与轮廓比例，选一张侧视像素待机整帧作为全部动作的身份锚。
4. **带声动作**：`sprite-gen video-canvas` 制作绿幕首帧 → Flow 视频模型开启声音、A/B 择优 → 原片归入同一制作目录 → `sprite-gen video-frames` 去背 → 循环剪辑用 `sprite-gen video-loop`。提示词约 150–250 字，只写外观与动作，保持四肢粗细，不加本人没有的部件，不写作品、角色或技能专名。采纳随片声音时走[音频质检与听审](#audio)。
5. **同比例落格**：用 `character_pipeline.py stage` 统一缩放并映射到本人色板。默认格 `192×192`、根点 `[96, 184]`。高大或宽展动作可升格，如 `256×256` / `[128, 248]`，在 `cells.json` 与 `manifest.json` 登记各剪辑的格和根点。站高取 `content/roster/catalogue_display.json`，不逐帧缩放或裁切轮廓。
6. **装配与检查**：`compose_clip.py` 拼剪辑 → `install_cells.py` 输出 `atlas.png` 与 `manifest.json` → `derive_fighter_data.py` 按 Alpha 轮廓派生受击框与 `state_frames.json` → `character_pipeline.py check` 检查像素与覆盖缺口。参数见[制作命令](#authoring)。

### 4.2 武器、脱手挂件与 PixelFX 规范

- **持械与脱手武器**：手持武器须与人物一起生成完整像素帧；脱手/悬停武器不烘焙进人物帧，空手人物帧通过招式帧 `attachments`（`effect`、`anchor`、`sprite`）挂接，并在出手帧同落点用 `shots[]` 接替，确保人物本体保持单连通。
- **特效烘焙与发射点**：人物帧严禁烘焙光束、光晕、颗粒或蓄气圈；周身蓄气圈只出现在真实 `Q` 蓄能（`charge_start`/`charge`/`charge_stop`）。飞行道具、刀光与打击光效统一由 `third_party/pixelfx` 离线烘焙为透明整帧（位于 `assets/fx/phase3/`），全部登记在 `content/presentation/phase3_projectiles.json` 并核对 `atlas_sha256` 与 `display_scale: [1,1]`；发射点对本人解剖部位双向误差 `≤ 2` 原生像素；近身命中框短边 `≥ round(0.22 × target_height)`。

- **现用图集复核**随完整验证检查角色动作、特效和变体的原图、导入侧车、帧范围和 `atlas_sha256`。哈希缺失或不匹配会阻止通过。旧图集补登记的哈希以本机实存文件为准。用 `.venv/bin/python tools/art/install_flow_fx.py --all --check` 从精选源图复算角色与共享特效。用 `node tools/art/bake_pixelfx.mjs --all --check` 复算 PixelFX 冰冻状态 `fx_status_chill`。
- 已撤下的制作脚本按可核实的 Git 对象记录为 `authoring_git_blob` 或 `bake_module_git_blob`。在有完整历史的仓库用 `git cat-file blob <对象编号>` 查阅。`historical_texture` 和 `missing_raw_sheet` 只记录当时路径，保留原 SHA 与审核结论，不作为当前装机依据。历史台账里的旧报告和原始制作说明按原文保留。

### 4.3 统一质量、图鉴与取景硬门

| 检查维度 | 唯一现行硬指标 | 说明与执行工具 |
| --- | --- | --- |
| 走路循环 | `walk_forward` / `walk_back` 帧时长 `variance == 0` | 各帧严格等 tick 且相邻帧有可见手/臂/腿位移（`seven_demo_pipeline.py`、`sprite_quality.py`） |
| 远近肢体与色板 | 全套共用 `≤ 32` 色整图映射；近亮远暗、交叠 1px 深轮廓 | 保留额灯/计时器识别色，严禁程序局部区域换色或伪造剪影 |
| Alpha 与辉光门 | 二值 Alpha `{0, 255}`；非技能帧单连通 | 主体=`alpha>=200` 最大连通块外扩 `3 px`；主体外 `alpha>=200 == 0` 且 `alpha>=16 <= 100 px`；游离碎点 `<= 16 px` 报错 |
| 比例与冠顶测量 | 站姿帧高差 `≤ 8%`；同组相邻站姿突变 `≤ 10%` | 蹲/躺/被投/腾空豁免并登记；冠顶取眼列左右约 `26 px` 头部列带，不取整帧最高 Alpha 行 |
| 图鉴规格 | 固定 `384×256`、根点 `[192, 248]`（`3.84 px/m`，人 `96`） | 经 `catalogue_native.py` / `catalogue_rescale.py` 生成；横卧体型按 3 帧最大宽等比缩入（`strip_width_fit`）；静图与待机条同尺同色板（`catalogue_idle.py`） |
| 镜头与安全区 | 原生视口 `640×360`；镜头缩放固定 `1`（仅超半屏用 `1/2`/`1/3`） | 双方整帧 Alpha 与活跃投射物/持握实体受 `hud.battle_safe_rect()` 约束；通用候选验收用 `tests/review/common/candidate_harness.gd`（`UfeCandidateHarness`） |

> **制动规则**：同一项检查连续拒收 3 帧立即暂停并输出诊断图，同一问题最多尝试 2 种修法；逻辑或数值检查通过不等于美术人工审片通过。

逐帧非站姿登记须给出 `standing_reason`、制作 `output` 与 `output_sha256`。`sprite_quality.py` 仅在制作输出哈希和当前图集对应帧像素均一致时采用豁免；同名旧帧、缺少原因或已变更的输出只报失效登记并恢复站姿检查。默认读取 `art/fighters/<id>/stage1/cells/cells.json`，其它当前制作目录可用 `--standing-metadata` 明确指定；登记与输出必须位于本角色 `art/fighters/<id>/` 内。数值过门不替代姿势原因和美术审阅。

---

<a id="audio"></a>

## 5. 音频规范

### 5.1 台账双向绑定与来源分级

`content/audio/sources.json` 的已安装记录与 `content/audio/runtime.json` 的 `sounds` 键双向绑定，`voices` 通过声音 ID 引用。未安装记录标 `pending_install`，已安装运行音频存放在 `assets/audio/`。

`tools/check/audio_manifest.py` 按文件统计运行引用、仅待装成品、制作素材和待复核项，并报告原视频路径缺失或哈希不符。运行清单和待装记录共用同一路径时只计入运行引用。`assets/audio/production/v3/` 下的 `source/`、`clips/loop-input/` 和 `clips/separate-input/` 只供离线制作，使用 `.gdignore` 跳过 Godot 导入。`clips/v002/` 和 `kits/` 含待装或在用成品，`phase3_fx_audio` 会实际加载待装音频。

`assets/audio/shared/` 留存已登记的合成源。`content/presentation/character_sounds.json` 登记初代 `c-type/preview-v001/` 的试听素材。`call-1` 属于图鉴动态候选，保留导入。其余三段试听与合成源通过 `.gdignore` 排除导入，按 SHA-256 核对后计入制作素材。战斗事件按 `runtime.json` 的 `sounds` 与 `aliases` 解析。

Flow 动作音效装机后，若提取的 WAV 与运行文件逐字节相同，且原视频、裁剪记录和两端 SHA-256 均核对通过，可只保留装机 WAV。此时 `source` / `source_sha256` 与 `video_source` / `video_sha256` 同指原视频，`path` / `sha256` 指向装机 WAV。保留原视频和 `wav_ledger.json`，缺少原视频或增益、剪辑不同的制作音频继续留存。

| 字段 / 分类 | 规范要求 |
| --- | --- |
| `sources.json` 必填字段 | `id`、`path`、`sha256`、`duration_seconds`、`sample_rate`、`true_peak_dbfs`、`source_kind`、`license`、`listening_reviewed`（可选 `integrated_lufs`） |
| `source_kind = original` | 项目自制（合成、录音、自制编曲或从本机 Flow 带声生成视频提取的动作音效），保留工程参数/原视频来源信息 |
| `source_kind = episode` | 原剧/官方音源；公开转载副本必须同时写 `reprint: true` 并登记 `platform`、`uploader`、`source_url`、`source_timecode`、`raw_sha256`、`captured_utc` |
| `source_kind = derivative` | 二创、翻奏、MAD 等；严禁把二创或转载冒充原剧原声 |
| 人工听审 | 从视频提取音效、通过逻辑或格式检查、可在图鉴试听，均不代表已听审。未经人工听审不得把 `listening_reviewed` 写成 `true` |

**图鉴试听顺序**：[选声代码](../ui/kit/catalogue_sound.gd)优先按本体查找 `roars-v3/intro.wav`、`roar_threat.wav`、`c-type/preview-v001/call-1/sound.wav`。没有可用文件时，再查 `voices.<id>.intro`，排除 `NON_SELF_INTRO`，同时要求台账为 `installed` 或 `installed_pending_user_listening` 且资源可加载。最后回退到 `catalogue_pick.wav`，不借用他人声音或胜利、攻击音效。

### 5.2 音频规格、质检门与 Kits 边界

- **格式与混音标准**：运行时音效与语音统一 **48kHz、16-bit PCM WAV**；战斗 BGM 循环为 **48kHz 双声道 OGG Vorbis**（必杀仅把 BGM 音量压低到 `0.55` 不切曲）。
- **检查范围**：`tools/check/fx_audio.py` 校验 `sha256`、时长及 `true_peak_dbfs <= -1.8`；`tools/check/audio_manifest.py` 检查路径和最小时长 `>= 0.03s`，对可解码波形检查峰值 `0.01..0.995` 与同类 RMS 极差 `<= 12.0 dB`。无波形数据的 OGG 不参与峰值和 RMS 检查。
- **Kits 离线接口**：`tools/audio/pipeline.py` 仅作离线人声分离、分轨与语音转换（非文生音效/音乐）；凭据仅存本机环境变量 `UFE_KITS_API_KEY` 或 `~/.codex/secrets/ufeneo-music.key`（权限 `0600`），严禁入库、打印或复制。

---

<a id="verification"></a>

## 6. 工具链速查表

从仓库根目录执行，首次配置和完整回归命令见 [README](../README.md#开发与验证)。所有 Godot 导入、验证、截图与录制都通过 `tools/godot_lock.py` 串行；不删除活锁，不关闭用户进程。

### 6.1 验证与审片命令

完整验证会导入资源、启动主游戏、运行游戏回归和桌面页面测试、审计仓库并执行[注册表](../tools/check/registry.py)中 `verify` 类检查。`authoring_gate` 为制作期专项检查，不包含在日常回归内。

导入成功后可分项复查。启动失败时先跑 `main-startup`，它检查退出码、错误日志和主场景启动标记。查看 `reports/verification/logs/main-startup.log` 中最早的脚本报错和行号。

```bash
.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/verify.py --skip-import --only main-startup
.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/maintenance/repository_audit.py
.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/verify.py --skip-import --only layering gdscript_warnings logic_2d
.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/verify.py --skip-import --only pixel_ui check.pixel_ui main_ui_controls main_ui_pages
```

`tests/` 按运行层和 `review/` 分组，数据夹具放在 `fixtures/`。`tools/verify.py` 递归发现直接继承 `SceneTree` 的入口，文件主名必须唯一。`--only` 使用主名，同名的 Python 检查加 `check.` 前缀。专项审片的长度由对应驱动决定，例如佐菲四种投技双向共八段，每段 180 tick。

`reports/verification/latest-run.json` 只反映最近一次执行，包括 `--only`。`logs/` 每项只保留最近一次日志，`repository-audit.json` 是仓库审计结果。回归截图、逐帧数据、回放与隔离存档在 `runs/` 下临时生成，退出时清除；手工截图、录屏审完即删。

<a id="authoring"></a>

### 6.2 制作工具命令

离线制作使用 `.venv/bin/python -m pip install -r tools/requirements-art.txt`（已包含检查依赖），另需 `ffmpeg`、`ffprobe`。表中 `<…>` 为待替换的实参，`[…]` 为可选参数。

| 工具 | 命令与子命令 | 说明 |
| --- | --- | --- |
| 角色锚点择优 | `.venv/bin/python tools/art/character_pipeline.py anchor --fighter <id> --candidate <label=path> [--select <label>]` | 对比 Flow 候选分辨率/色数/连通块/头身与站距比并定标待机锚 |
| 备用视频抽帧维护 | `.venv/bin/python tools/art/character_pipeline.py extract-video --fighter <id> --video <mp4> --clip <name> --anchor <idle.png>` | 备用维护路径；正式 Flow 视频抽帧与去背走 `sprite-gen video-canvas / video-frames / video-loop` |
| 落格与拼装 | `.venv/bin/python tools/art/character_pipeline.py stage --fighter <id> --scale-source <idle.png> --target-standing <H> --frame <name=path>` | 统一比例落格（可选 `--compose-clip` / `--ticks` 直接拼剪辑） |
| 派生与安装 | `.venv/bin/python tools/art/character_pipeline.py derive --fighter <id> --write` / `install --fighter <id>` | 派生受击框与 `state_frames.json`，安装 `atlas.png` 与 `manifest.json` |
| 质检与缺口 | `.venv/bin/python tools/art/character_pipeline.py check --fighter <id>` | 串联 `sprite_quality.py` 硬门与 `parity_matrix.py` 完整度检查 |
| 单项美术工具 | `tools/art/{identity_anchor,stage_cells,compose_clip,derive_fighter_data,install_cells,parity_matrix}.py` | 4× 锚、落格、拼 clip、按像素轮廓派生受击框、安装图集、缺口对比 |
| 图鉴原生/缩放 | `tools/media/art/{catalogue_native,catalogue_rescale}.py` | 生成与重设 `384×256` 图鉴静态定稿与待机条 |
| 主游戏 UI 截图 | `.venv/bin/python -B tools/godot_lock.py -- .venv/bin/python -B tools/runtime/capture_ui.py title select --resolution 1280x720` | 经 `res://tests/review/cli_harness.gd` 截取主游戏 UI 页面，默认输出到 `reports/review/ui-captures/` |
| 音频工具 | `.venv/bin/python tools/audio/pipeline.py <doctor\|models\|extract\|prepare-voice\|cut-cue\|submit\|poll\|download\|mix>` | 本地依赖与 Kits 分轨/转换工作流 |

---

<a id="licenses"></a>

## 7. 第三方许可归属

| 组件 / 目录 | 用途 | 许可与来源 |
| --- | --- | --- |
| `third_party/shoto/` | 纯逻辑指令解析与招式相位适配 | MIT（`aminRX/shoto-fighter-godot`） |
| `addons/controller_icons/` | 控制器/键盘提示图标插件（3.1.8） | MIT（`rsubtil/controller_icons`） |
| `third_party/sprite_gen_grid_range/` | 像素网格检测与还原（已内聚至 `tools/art/sprite_extract.py`） | Apache-2.0（含 MIT 提取端口声明，见 `NOTICE`） |
| `third_party/pixelfx/` | 离线烘焙透明像素特效（人物未采用库骨架） | MIT（`patch-gg/pixelfx`，见 `NOTICE.md`） |
| `third_party/pixel-snapper/` | 离线网格校正研究参考（未设为生产默认） | MIT（`Hugo-Dz/spritefusion-pixel-snapper`） |
| `third_party/rtmlib/` | 可选离线人体关键点参考测量（不做骨骼绑定） | Apache-2.0（`rtmlib` / `DWPose` / `MMPose`） |
| `third_party/libresprite/` | 可选离线像素编辑参考许可声明（未捆绑可执行文件） | GPL-2.0（`LibreSprite/LibreSprite`） |
| `third_party/godot_ui_components/` | UI Tween/过渡及溶解着色器参考适配 | MIT（`MrEliptik/godot_ui_components`） |
| `addons/godot_ai/` | 仅开发期编辑器调试辅助插件 | MIT（`hi-godot/godot-ai`） |
| 字体与 UI 套件 | Fusion Pixel Font（12px）/ Kenney Pixel UI | SIL OFL 1.1 / CC0（见 `assets/ui/` 许可文本） |
