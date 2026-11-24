# 宇宙恐龙杰顿（KEEP_ANCHOR · Track 2）招式与演出依据

身份：初代《奥特曼》（1966）第 39 话宇宙恐龙杰顿（`KEEP_ANCHOR` 256×256 昭和标尺，定稿待机站高 `165 px` 与 [model-native.png](../../../assets/fighters/zetton/model-native.png)、[idle](../../../assets/fighters/zetton/animations/idle/)、[catalogue](../../../assets/fighters/zetton/catalogue/) 及 [portrait_zetton.png](../../../assets/ui/neo/portrait_zetton.png) 原样锁定；全套 `117` 条剪辑 / `614` 帧，全套共用 `27/32` 色调色板，已装机见 [manifest.json](../../../assets/fighters/zetton/animations/manifest.json)）。新增/重铸动作（51 组定稿剪辑 + 14 组二值 Alpha PixelFX 特效 + 35 条自带声视频原声提取音效）由 Google Flow 生产并通过 `sprite_quality`、`fx_audio` 与 `character_pipeline` 检查（`root_delegated_by_user`；未经用户逐帧目视复审，不写 `user_approved`）。

## 原始官方依据

- **圆谷官方百科**：https://tsuburaya-prod.com/encyclopedia/zetton （《奥特曼》1966 年第 39 话：身高 `60 m`、体重 `30,000 t`（3 万吨），修正旧版文案误写的「6 万吨」）。
- **核心原作能力依据（《奥特曼》1966 第 39 话）**：
  - 面部橙色竖向发光体发射光弹与波状光线（`pulse` / `low_pulse` / `air_pulse` / `motion_236` / `special` 额灯破坏光弹）；
  - 胸部黄色双发光器官连续射出破坏光弹齐射（`motion_41236` 胸部多向连续光弹）；
  - 双手吸收奥特曼斯派修姆光线后反击与波状光线发射（`motion_623`、`special2`）；
  - 透明化瞬间移动后转位反击（`motion_214`）；
  - 全身前方张开杰顿能量屏障（`motion_22`）；
  - 标志性终结技「一兆度火球」（`special3`，保留已锁定 `zetton_super_fire` 三级图集及 `frame_boxes`）。
- **空中必杀（`air_special`）维持不开放**：`tsuburaya-prod.com/encyclopedia/zetton` 与第 39 话未核实到可靠的「空中发射一兆度火球/光线必杀」官方依据，按用户裁定保留在 [definition.json](definition.json) `unsupported_moves: ["air_special"]`，空中按 `P` 不触发、不耗能量、不以地面动作冒充。

## 佐菲标准全招式矩阵（共 51 招）

手感数值与取消基线以 [feel_rules.gd](../../../core/combat/feel_rules.gd)、[command_table.json](command_table.json) 与 [move_manifest.json](move_manifest.json) 为准：

| 类别 | 招式 ID | 时长(tick) | 主要性质与机制说明 |
|---|---|---:|---|
| 站立轻连段（5段） | `light1` / `light2` / `light3` / `light4` / `light5` | 28 / 29 / 32 / 22 / 26 | 轻爪→重击手刀→横切→前腕斜斩（`light4`）→旋身高扫蹴倒地（`light5`） |
| 站立重连段（3段） | `heavy` / `heavy2` / `heavy3` | 40 / 20 / 24 | 重击→踏步膝撞（`heavy2`）→空中回旋蹴倒地（`heavy3`） |
| 地面派生与特殊技 | `axe_kick` / `launcher` / `spin_heavy` / `tackle` / `crush` | 24 / 40 / 41 / 40 / 44 | `axe_kick`（`W+K`，`overhead` 破蹲防）；`crush` 站 `O` 支持 `crush_charge` 蓄力（`zetton_fx_crush_charge` / `zetton_fx_crush_wave`） |
| 蹲姿与下段 | `crouch_light` / `crouch_light2` / `sweep` / `slide` | 25 / 25 / 41 / 42 | `crouch_light → crouch_light2 → sweep / slide / low_pulse` |
| 冲刺与反击 | `dash_light` / `dash_heavy` / `back_counter` / `dodge_counter` / `guard_counter` / `burst` | 22 / 24 / 24 / 22 / 24 / 18 | `dodge_counter` 为 `level="mid"` 中段，站蹲初代均命中；`burst` 使用 `zetton_fx_burst_wave`（无旧蓄力环） |
| 空中与追击 | `vertical_light` / `vertical_heavy` / `diagonal_light` / `diagonal_heavy` / `air_crush` / `dive` / `chase_light1` / `chase_light2` / `chase_end` | 20 / 23 / 22 / 26 / 22 / 21 / 18 / 18 / 22 | `jump_speed=14`（常规跳顶点 105 px）；保留 `launcher → chase_* → sweep` 完整浮空追击链 |
| 投技与起身反击 | `throw_forward` / `throw_back` / `dash_throw` / `air_throw` / `wake_low` / `wake_mid` | 32 / 32 / 24 / 24 / 22 / 24 | 保留 `grabbed` / `thrown_*` 逐帧腰部抓点与 1–3 tick 拆投窗口 |
| `I` 键基础远程 | `pulse` / `ranged_forward` / `low_pulse` / `air_pulse` | 35 / 42 / 32 / 22 | 全为 `kind="projectile"`、`hitboxes: []`；`low_pulse` 自 `[66,67]` 发射后贴 `ground_height=14` 水平飞行 |
| `I+方向` 严格纯远程 | `motion_236` / `motion_623` / `motion_214` / `motion_22` / `motion_41236` | 40 / 40 / 40 / 40 / 40 | 全 `I` 零近战 `hitboxes`、零贴身 `target` 投技：`236` 脸灯双发波（0 能）、`623` 吸波反击（150 能）、`214` 瞬移后掌弹（100 能）、`22` 前向挡弹与近程屏障波（150 能，`gap=280` 不越界）、`41236` 第 39 话胸部多向光弹齐射（0 能） |
| 三格独立必杀（`P`） | `special` / `special2` / `special3` | 72 / 80 / 96 | 1 级 `额灯破坏光弹`（`zetton_fx_super1_orb`，180/18）；2 级 `波状光线`（`zetton_fx_wave_beam` 连续 `520 px` 光束，300/30）；3 级 `一兆度火球`（锁定 `zetton_super_fire` lv3，480/48，全 96 tick `pause_clock=true`、`0..30` 冻结对手、`t=32` 发射） |
| 挑衅 | `taunt` | 30 | `U+L` 挑衅手势，体力 5，0 伤害 |

> [!IMPORTANT]
> 本角色已严格执行「全 `I` 纯远程」与「三格独立必杀」规范：旧版 `motion_214` / `motion_22` 近战帧与 `motion_41236` 近身投技均已彻底拆除（`hitboxes=[]`、`target={}`）；`Q` 周身蓄能环仅存在于 [charge_overlay_policy.json](../../presentation/charge_overlay_policy.json) 的 `zetton_fx_q_charge_*` 专属层（`anchor=[0,0]`、`behind_fighter=true`、`q_overlap_px=0`），`burst` 改用 `zetton_fx_burst_wave`。

## 实测发射部位与坐标（`dist_sq <= 4`）

逐显示精灵复核与完整帧标见 [emission_points.json](emission_points.json)：

| 招式 / 状态 | 触发 tick | 标定部位 | 发射/蓄能点 `(x, y)` | 绑定特效 |
|---|---:|---|---|---|
| `pulse` | 11 | 面部橙色竖向发光带中央 | `[27, 121]` | `zetton_fireball` |
| `ranged_forward` | 12 | 前推右掌外缘 | `[73, 102]` | `zetton_beam` |
| `low_pulse` | 8 | 低伏面部发光带 | `[66, 67]` | `zetton_fireball` |
| `air_pulse` | 7 | 空中面部发光带 | `[25, 142]` | `zetton_fireball` |
| `motion_236` | 13 / 24 | 面部竖向发光带（双发） | `[44, 122]` / `[42, 123]` | `zetton_beam` |
| `motion_623` | 24 | 吸收反击前掌发射端 | `[76, 102]` | `zetton_beam` |
| `motion_214` | 24 | 瞬移显形后前推双掌指尖 | `[68, 114]` | `zetton_fx_multi_bolt` |
| `motion_22` | 18 | 双掌前方杰顿屏障中轴 | `[74, 116]` | `zetton_fx_barrier_wave` |
| `motion_41236` | 18 | 双胸黄色发光器官中央 | `[24, 94]` | `zetton_fx_multi_bolt` |
| `special` | 24 | 额灯破坏光弹发射口 | `[50, 123]` | `zetton_fx_super1_orb` |
| `special2` | 32..59 | 双掌平推波状光线聚束口 | `[68, 119]` | `zetton_fx_wave_beam` |
| `special3` | 32 | 双手前托一兆度火球发射端 | `[69, 109]` | `zetton_super_fire` |
| `burst` | 0..17 | 脚底中心爆气环 | `[0, 96]` | `zetton_fx_burst_wave` |
| `crush_charge` | sprite 0..2 | 双拳后引蓄力点 | `[-20,102] / [-55,109] / [-60,117]` | `zetton_fx_crush_charge` |
| `charge*` (Q) | 0 | 周身蓄能专用层 | `[0, 0]` | `zetton_fx_q_charge_*` |
