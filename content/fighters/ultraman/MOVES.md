# 初代奥特曼（C型 · anchor-v2）招式与演出依据

身份：C型圆头初代奥特曼（`anchor-v2`，192×192 昭和标尺，待机站高 `140 px`，`<=32` 色共用调色板；[model-native.png](../../../assets/fighters/ultraman/model-native.png) 与 [manifest.json](../../../assets/fighters/ultraman/animations/manifest.json)）。全套动作（106 独立剪辑 + 12 运行时别名 = 118 条目，585 帧）与 13 组离线 PixelFX 特效由 Google Flow（Nano Banana + 带声视频生成）重铸落格；`root_delegated_by_user`（尚未由用户逐帧目视复验，不标 `user_approved`）。

## 原始官方依据

- **圆谷官方角色档案**：https://tsuburaya-prod.com/heroes/ultraman （《奥特曼》1966：身高 40m、体重 35,000t、擅长 **Spacium Beam（斯派修姆光线）** 与 **Ultra Slash（八分光轮）**）。
- **辅助文字检索线索（仅作查找定位）**：中文萌娘百科《奥特曼(初代)》条目与《奥特曼》1966 正片分集（第 1 集、第 16 集、第 19/23 集、第 25 集、第 39 集）对照各技能原剧姿势与用途：
  - 第 1 集起招牌十字手势光线：**斯派修姆光线**；
  - 第 16 集（巴尔坦星人二代）等手腕发射与投掷旋转光盘：**八分光轮 / 双发八分光轮**；
  - 第 19/23 集扑火救援高压水流：**奥特水流（Ultra Water Stream）**；
  - 第 25 集（对雷德王二代）双掌远程念力定身悬空：**奥特念力捕抓（Ultra Air Catch）**；
  - 第 39 集（对杰顿）光束手刀/环状拘束/防御护壁与战败倒地：`motion_236`、`motion_214`、`motion_22`、`defeat`。
- **空中必杀（`air_special`）维持不开放**：`tsuburaya-prod.com/heroes/ultraman` 与《奥特曼》1966 本篇未核实到可靠的「空中发射斯派修姆光线 / 空中八分光轮必杀」官方依据；按用户裁定保持在 `definition.json` `unsupported_moves: ["air_special"]` 禁用状态，空中按 `P` 不触发、不耗能量、不用地面帧冒充。

## 佐菲标准全招式矩阵（共 51 招）

手感与帧差基线统一由 [feel_rules.gd](../../../core/combat/feel_rules.gd) 与 [command_table.json](command_table.json)、[move_manifest.json](move_manifest.json) 驱动：

| 类别 | 招式 ID | 帧数 | 主要性质与取消路线 |
|---|---|---:|---|
| 站立轻连段（5段） | `light1` / `light2` / `light3` / `light4` / `light5` | 20 / 20 / 20 / 22 / 26 | 轻手→直拳→踢→重劈手刀→昭和飞踢收尾倒地；可逐段取消接重击/指令/必杀 |
| 站立重连段（3段） | `heavy` / `heavy2` / `heavy3` | 28 / 20 / 24 | 重拳→踏步冲膝→重侧踹倒地；`heavy` / `heavy2` 可派生下一段或升击/下劈踢 |
| 地面派生与特殊技 | `axe_kick` / `launcher` / `spin_heavy` / `tackle` / `crush` | 24 / 23 / 28 / 26 / 33 | `axe_kick` 为 `W+K` `overhead` 破蹲防；`launcher` 浮空追击；`crush` 站按 `O` 4+ tick 蓄力（`crush_charge` + `ultraman_fx_crush_charge` / 释出 `ultraman_fx_crush_wave`） |
| 蹲姿连段与下段 | `crouch_light` / `crouch_light2` / `sweep` / `slide` | 18 / 18 / 28 / 26 | `crouch_light` → `crouch_light2` → `sweep` / `slide` / `low_pulse` |
| 冲刺与反击 | `dash_light` / `dash_heavy` / `back_counter` / `dodge_counter` / `guard_counter` / `burst` | 20 / 12 / 22 / 20 / 24 / 18 | `guard_counter` 耗 1000 能量防反；`burst` 耗 2000 能量吹飞推开（挂接 `ultraman_fx_burst_wave`，无 `charge_aura`） |
| 空中与追击 | `vertical_light` / `vertical_heavy` / `diagonal_light` / `diagonal_heavy` / `air_crush` / `dive` / `chase_light1` / `chase_light2` / `chase_end` | 18 / 21 / 20 / 23 / 20 / 19 / 20 / 16 / 16 | `chase_light1 → chase_light2 → chase_end` 砸地弹地衔接落地扫腿 |
| 投技与起身反击 | `throw_forward` / `throw_back` / `dash_throw` / `air_throw` / `wake_low` / `wake_mid` | 32 / 32 / 24 / 24 / 22 / 24 | `grabbed` 腰抓点 `[[-6,122],[-6,128],[-5,94]]` 对齐；普通投保留 `L` |
| `I` 键基础远程 | `pulse` / `ranged_forward` / `low_pulse` / `air_pulse` | 27 / 32 / 23 / 20 | 全部 `kind="projectile"`、`hitboxes: []`；`pulse`/`low_pulse` 绑定 `ultraman_fx_pulse_{start,flight,trail}`，`air_pulse`（`vy=-10`）绑定 `ultraman_fx_air_pulse_flight` + `ultraman_fx_pulse_{start,trail}`，`ranged_forward` 绑定 `ultraman_fx_slash_{charge,flight,trail}`（6I 八分光轮），`low_pulse` 发射点低于 `pulse` |
| `I+方向` 指令远程技 | `motion_236` / `motion_623` / `motion_214` / `motion_22` / `motion_41236` | 40 / 40 / 40 / 40 / 40 | 严格全 `I` 纯远程（0 近战攻击框、无 `target` 抓取）：`I+↗` 切割光线（`ultraman_fx_arrow_*`）、`I+↘` 奥特攻击光线（`ultraman_fx_rise_spiral`）、`I+↙` 拘束之环（`ultraman_fx_catch_ring_flight`）、`I+↑` 奥特屏障（`ultraman_fx_barrier`，`projectile_guard="reflect"`）、`I+↖` 第 25 集奥特念力捕抓（`ultraman_fx_air_catch`，纯远程浮空波） |
| 三格独立必杀（`P`） | `special` / `special2` / `special3` | 72 / 80 / 96 | 一级 `奥特水流`（1000 能，180 伤 / 18 削，`ultraman_fx_water_stream`）；二级 `双发八分光轮`（2000 能，300 伤 / 30 削，`ultraman_fx_twin_slash`）；三级 `斯派修姆光线`（3000 能，480 伤 / 48 削，`ultraman_fx_spacium_beam`，全程 `pause_clock=true`） |
| 其他 | `taunt` | 30 | 防御+投技（`U+L`）挑衅，体力 5，0 伤害 |

> [!IMPORTANT]
> 本角色已严格执行「全 `I` 必纯远程」硬门：废除旧版 `motion_41236` 近身过肩摔（已改为第 25 集远程反重力 `奥特念力捕抓` `ultraman_fx_air_catch`、`launch=true`、`hitboxes=[]`、`target=null`），全部 9 个 `I` 相关槽位均无近战碰撞框或贴身投技。`Q` 周身蓄能环仅存在于 `charge_start` / `charge` / `charge_stop` 专属层（[charge_overlay_policy.json](../../presentation/charge_overlay_policy.json) 中 `anchor=[0,0]`，实测 0 px 重叠）；`burst` 与所有其它动作均无 `charge_aura`。

## 发射部位与逐帧坐标（`anchor-v2` 实测 `<= 2 px`）

详细逐帧标点见同目录 [emission_points.json](emission_points.json)，全部经现装 `atlas.png` `alpha>=200` 验证 `dist_sq <= 4`：

| 招式 / 状态 | 触发 tick | 标定部位 | 发射/蓄能点 `(x, y)` | 绑定特效 |
|---|---:|---|---|---|
| `pulse` | 6 | 前伸右掌心 | `[57, 114]` | `ultraman_fx_pulse_{start,flight,trail}` |
| `ranged_forward` | 13 | 前伸劈掌指尖（八分光轮） | `[74, 110]` | `ultraman_fx_slash_{charge,flight,trail}` |
| `low_pulse` | 6 | 蹲姿前伸掌心 | `[63, 95]` | `ultraman_fx_pulse_{start,flight,trail}` |
| `air_pulse` | 10 | 空中斜下前伸右掌 | `[91, 118]` | `ultraman_fx_air_pulse_flight` / `ultraman_fx_pulse_{start,trail}` |
| `motion_236` | 13 | 前伸手刀外缘（切割光线） | `[60, 108]` | `ultraman_fx_arrow_{start,flight,trail}` |
| `motion_623` | 18 | 斜上指向手掌（奥特攻击光线） | `[46, 140]` | `ultraman_fx_rise_spiral` |
| `motion_214` | 18 | 双掌前推（拘束之环） | `[68, 106]` | `ultraman_fx_catch_ring_flight` |
| `motion_22` | 8..28 | 前伸奥特屏障 | `[49, 78]` / `[49, 79]` | `ultraman_fx_barrier` |
| `burst` | 0..17 | 胸前震波核心 | `[0, 86]` | `ultraman_fx_burst_wave` |
| `motion_41236` | 13 | 双掌平推正中（奥特念力捕抓） | `[51, 111]` | `ultraman_fx_air_catch` |
| `special` | 24..55 | 双掌合拢喷口（奥特水流） | `[69, 97]` / `[64, 98]` | `ultraman_fx_water_stream` |
| `special2` | 35 | 高举前掷手腕（双发八分光轮） | `[55, 120]` | `ultraman_fx_twin_slash` |
| `special3` | 32..79 | 十字交叉右手外缘（斯派修姆光线） | `[38, 102]` | `ultraman_fx_spacium_beam` |
| `crush_charge` | sprite 0..2 | 后引蓄力右拳核心 | `[-20, 96] / [-26, 108] / [-24, 109]` | `ultraman_fx_crush_charge` |
| `charge*` (Q) | 0 | 周身蓄能专用层 | `[0, 0]` | `ultraman_fx_q_charge_*` |
