# 艾斯奥特曼招式表（Track 2 Flow 装机）

截至 2026-12-04 Track 2 装机，艾斯奥特曼已按 **256×256 昭和标尺（`anchor=[128, 224]`、`target_standing=154`、头部超级之孔、额头超级之星、胸前彩色计时器）** 完成 `121` 态 / `617` 帧整帧像素动作、`31` 色板、全部 **52 招** 帧数据/受击框/攻击框/抓点/发射点校准与 **121 路** Flow 原创带声动作音效接入。

## 1. 身份与原著依据红线

- 公开检索线索与设据来源：
  - 中文维基百科《艾斯·奥特曼》：<https://zh.wikipedia.org/w/index.php?oldid=94579908&variant=zh-cn>（许可：<https://creativecommons.org/licenses/by-sa/4.0/>）
  - 圆谷官方英文角色页（Ultraman Ace）：<https://tsuburaya-prod.com/heroes/ultraman-ace>
  - 角色视觉特征：头顶圆弧凹槽与超级之孔（无初代头鳍）、额头超级之星、胸前红银弧线花纹与蓝色彩色计时器。
- 全 `I` 技纯远程契约：`pulse`、`low_pulse`、`air_pulse`、`ranged_forward`（超极斩击）、`motion_236`（冲击镭射）、`motion_623`（垂直断头刀）、`motion_214`（艾斯断头刀·单轮）、`motion_22`（计时器射击）、`motion_41236`（水平断头刀，自旧抱腰翻摔转为纯远程投射）均零近战 `hitboxes` 与零抓投 `target`。
- 三槽与空中必杀差异：一级 `special`（梅塔利姆光线·L 形垂直右腕射束）、二级 `special2`（多重断头刀·连斩，t32/40/48/56 四段连射带 `hit_overrides`）、三级 `special3`（断头刀三连发配独立 `super_portrait`）、空中 `air_special`（t7 独立下行斜射束 `vy=-7`, `speed=10`）。
- Q 蓄力隔离与零方差步行：`charge_start`/`charge`/`charge_stop` 独占 `ace_fx_q_charge{,_start,_stop}`（6px 排斥隙）；其余技能剥离旧 `*_body` 周身光圈。`walk` / `walk_forward` 固化为 `8×8 = 64t`、`walk_back` 固化为 `8×6 = 48t`。

## 2. 52 招全量装机表

| 招式 ID | 名称 | 类型 | 帧结构 (s/a/r / 总tick) | 伤害 | 耗能 | 特效 / 关键机制 |
| --- | --- | --- | --- | --- | --- | --- |
| `air_crush` | 腾空双拳砸 | `strike` | `4/6/10 (20t)` | `110` | `0` | — |
| `air_pulse` | 俯射菱形弹 | `projectile` | `6/4/10 (20t)` | `65` | `0` | `ace_diamond_flight`, `ace_diamond_hit`, `ace_diamond_start` |
| `air_special` | 空中梅塔利姆光线 | `projectile` | `7/18/8 (33t)` | `60` | `1000` | `ace_metalium_air_beam` (t7独立发射, vy=-7), `ace_metalium_air_hit`, `ace_metalium_air_start` |
| `air_throw` | 空投 | `throw` | `2/4/18 (24t)` | `65` | `0` | — |
| `axe_kick` | 战斧下劈踢 | `strike` | `11/4/9 (24t)` | `95` | `0` | — |
| `back_counter` | 退步回踢 | `strike` | `4/3/15 (22t)` | `65` | `0` | — |
| `burst` | 蓄光震开 | `strike` | `5/8/5 (18t)` | `30` | `2000` | `ace_fx_burst_wave` (t5..12) |
| `chase_end` | 追空压掌 | `strike` | `4/6/10 (20t)` | `65` | `0` | — |
| `chase_light1` | 追空前掌 | `strike` | `2/8/10 (20t)` | `65` | `0` | — |
| `chase_light2` | 追空后肘 | `strike` | `5/4/7 (16t)` | `65` | `0` | — |
| `crouch_light` | 低位短掌 | `strike` | `3/3/12 (18t)` | `65` | `0` | — |
| `crouch_light2` | 低位反掌 | `strike` | `3/7/8 (18t)` | `65` | `0` | — |
| `crush` | 双掌重劈 | `strike` | `12/8/15 (35t)` | `130` | `0` | — |
| `dash_heavy` | 疾走飞踢 | `strike` | `4/7/11 (22t)` | `65` | `0` | — |
| `dash_light` | 突进直掌 | `strike` | `4/8/8 (20t)` | `65` | `0` | — |
| `dash_throw` | 冲刺擒抱 | `throw` | `2/4/18 (24t)` | `65` | `0` | — |
| `diagonal_heavy` | 斜跳飞踢 | `strike` | `3/8/12 (23t)` | `90` | `0` | — |
| `diagonal_light` | 斜跳膝撞 | `strike` | `6/5/9 (20t)` | `65` | `0` | — |
| `dive` | 俯冲脚刀 | `strike` | `4/9/6 (19t)` | `65` | `0` | — |
| `dodge_counter` | 侧闪肋掌 | `strike` | `4/4/12 (20t)` | `65` | `0` | — |
| `guard_counter` | 防御反击 | `strike` | `5/8/11 (24t)` | `65` | `1000` | — |
| `heavy` | 沉腰肘击 | `strike` | `9/8/11 (28t)` | `100` | `0` | — |
| `heavy2` | 重击二段·震肘掌 | `strike` | `8/3/9 (20t)` | `90` | `0` | — |
| `heavy3` | 重击三段·重拳崩击 | `strike` | `10/4/10 (24t)` | `115` | `0` | — |
| `launcher` | 挑掌升击 | `strike` | `6/8/9 (23t)` | `75` | `0` | — |
| `light1` | 前掌短击 | `strike` | `2/6/12 (20t)` | `65` | `0` | — |
| `light2` | 反手横掌 | `strike` | `4/4/12 (20t)` | `65` | `0` | — |
| `light3` | 踏步劈掌 | `strike` | `4/5/11 (20t)` | `65` | `0` | — |
| `light4` | 高段横踢 | `strike` | `10/3/9 (22t)` | `75` | `0` | — |
| `light5` | 直贯冲拳 | `strike` | `12/4/10 (26t)` | `95` | `0` | — |
| `low_pulse` | 低姿菱形弹 | `projectile` | `7/9/7 (23t)` | `65` | `0` | `ace_diamond_flight`, `ace_diamond_hit`, `ace_diamond_start` |
| `motion_214` | 艾斯断头刀·单轮 | `projectile` | `10/12/8 (30t)` | `75` | `0` | `ace_ace_saw_flight`, `ace_ace_saw_hit`, `ace_ace_saw_start`, `ace_permit` |
| `motion_22` | 计时器射击 | `projectile` | `10/15/7 (32t)` | `35` | `300` | `ace_timer_shot_beam`, `ace_timer_shot_hit`, `ace_timer_shot_start` |
| `motion_236` | 冲击镭射 | `projectile` | `9/8/13 (30t)` | `62` | `0` | `ace_punch_laser_beam`, `ace_punch_laser_hit`, `ace_punch_laser_start` |
| `motion_41236` | 水平断头刀 | `projectile` | `16/12/12 (40t)` | `185` | `500` | `ace_fx_horiz_blade_flight`, `ace_fx_horiz_blade_trail`, `ace_fx_horiz_blade_hit`, `ace_fx_horiz_blade_start` |
| `motion_623` | 垂直断头刀 | `projectile` | `7/7/16 (30t)` | `90` | `0` | `ace_vertical_blade_flight`, `ace_vertical_blade_hit`, `ace_vertical_blade_start` |
| `pulse` | 菱形光弹 | `projectile` | `6/8/12 (26t)` | `65` | `0` | `ace_diamond_flight`, `ace_diamond_hit`, `ace_diamond_start` |
| `ranged_forward` | 超极斩击 | `projectile` | `9/4/18 (31t)` | `95` | `0` | `ace_ultra_disc_flight`, `ace_ultra_disc_hit`, `ace_ultra_disc_start` |
| `slide` | 贴地滑铲 | `strike` | `4/9/13 (26t)` | `65` | `0` | — |
| `special` | 梅塔利姆光线 | `projectile` | `24/32/16 (72t)` | `180` | `1000` | `ace_metalium1_beam`, `ace_metalium1_hit`, `ace_metalium1_start` |
| `special2` | 多重断头刀·连斩 | `projectile` | `32/32/16 (80t)` | `300` | `2000` | `ace_fx_multi_cut_flight`, `ace_fx_multi_cut_diag_flight`, `ace_fx_multi_cut_trail`, `ace_fx_multi_cut_hit`, `ace_fx_multi_cut_start` (t32/40/48/56 四连斩 `hit_overrides`) |
| `special3` | 许可·艾斯断头刀 | `projectile` | `32/48/16 (96t)` | `160` | `3000` | `ace_guillotine3_flight` ×3 (vy=-1/0/+1), `ace_guillotine3_hit`, `ace_guillotine3_start`, `ace_permit`, 独立 `super_portrait` |
| `spin_heavy` | 回身摆腿 | `strike` | `9/4/15 (28t)` | `100` | `0` | — |
| `sweep` | 伏身扫腿 | `strike` | `6/7/15 (28t)` | `65` | `0` | — |
| `tackle` | 压肩突进 | `strike` | `4/9/13 (26t)` | `100` | `0` | — |
| `taunt` | 开掌邀战 | `gesture` | `0/0/30 (30t)` | `0` | `0` | — |
| `throw_back` | 后投 | `throw` | `2/4/26 (32t)` | `65` | `0` | — |
| `throw_forward` | 前投 | `throw` | `2/4/26 (32t)` | `65` | `0` | — |
| `vertical_heavy` | 垂跳下劈 | `strike` | `6/4/11 (21t)` | `90` | `0` | — |
| `vertical_light` | 垂跳横掌 | `strike` | `6/4/8 (18t)` | `65` | `0` | — |
| `wake_low` | 起身下段踢 | `strike` | `3/3/16 (22t)` | `65` | `0` | — |
| `wake_mid` | 起身中段踢 | `strike` | `9/5/10 (24t)` | `65` | `0` | — |

## 3. 256×256 校准发射点与挂点（见 `emission_points.json`）

| 招式 / 状态 | 部位 | 代表帧实测坐标（`anchor=[128,224]`） | 依据分类 |
| --- | --- | --- | --- |
| `air_pulse` | 斜下合掌指尖 | `t6: [80, 120]` (`shots[0].spawn`) | `game_design` |
| `air_special` | 空中梅塔利姆L形垂直右腕外缘 | `t7: [52, 134]` (`shots[0].spawn`) | `canon_verified` |
| `burst` | 胸前彩色计时器爆气冲击波核心 | `t5: [-4, 112]` (`attachments[0].anchor`) | `game_system` |
| `low_pulse` | 低姿前伸右手指尖 | `t7: [108, 86]` (`shots[0].spawn`) | `game_design` |
| `motion_214` | 前伸挥切指尖与头顶奥特签名光环 | `t0: [0, 178]` (`attachments[0].anchor`) | `canon_verified` |
| `motion_22` | 胸前蓝色彩色计时器中心 | `t10: [6, 106]` (`shots[0].spawn`) | `canon_verified` |
| `motion_236` | 额头奥特之星正中 | `t9: [20, 132]` (`shots[0].spawn`) | `canon_verified` |
| `motion_41236` | 横甩挥切右手指尖（水平断头刀） | `t16: [93, 102]` (`shots[0].spawn`) | `canon_verified` |
| `motion_623` | 高举垂直手刀刃缘（垂直断头刀） | `t7: [8, 172]` (`shots[0].spawn`) | `canon_verified` |
| `pulse` | 双掌前伸发射指尖 | `t6: [77, 106]` (`shots[0].spawn`) | `canon_verified` |
| `ranged_forward` | 横甩指尖发射点（超极斩击） | `t9: [107, 110]` (`shots[0].spawn`) | `canon_verified` |
| `special` | 梅塔利姆L形垂直右腕外缘 | `t24: [40, 114]` (`shots[0].spawn`) | `canon_verified` |
| `special2` | 四连断头刀连斩各段发射手锋 | `t32: [73, 110]` (`shots[0].spawn`) | `canon_verified` |
| `special3` | 双腕前推三连断头刀发射口与头顶奥特签名 | `t0: [0, 178]` (`attachments[0].anchor`) | `canon_verified` |
| `state:charge` | Q周身蓄能专用层 | `t0: [0, 0]` (`charge_overlay_policy.anchor`) | `game_system` |
| `state:charge_start` | Q周身蓄能专用层 | `t0: [0, 0]` (`charge_overlay_policy.anchor`) | `game_system` |
| `state:charge_stop` | Q周身蓄能专用层 | `t0: [0, 0]` (`charge_overlay_policy.anchor`) | `game_system` |
| `state:crush_charge` | 超重击蓄力双手腕力点 | `t0: [34, 134]` (`power_points[0]`) | `game_system` |
