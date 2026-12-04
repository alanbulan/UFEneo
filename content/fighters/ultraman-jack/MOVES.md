# 杰克奥特曼招式表（Track 2 Flow 装机）

截至 2026-12-04 Track 2 装机，杰克奥特曼已按 **256×256 昭和标尺（`anchor=[128, 224]`、`target_height=142`、1971 标准造型：双重红纹、银色圆顶低鳍无顶红条、左腕奥特手镯）** 完成 `120` 态 / `625` 帧整帧像素动作、`27` 色板、全部 **51 招** 帧数据/受击框/攻击框/发射点校准与 **88 路** Flow 原创动作音效接入。

## 1. 身份与原著依据红线

- 官方与设定来源：
  - 圆谷官方英文角色页（Ultraman Jack）：<https://tsuburaya-prod.com/heroes/ultraman-jack>
  - 中文维基百科《杰克·奥特曼》：<https://zh.wikipedia.org/w/index.php?oldid=94926277&variant=zh-cn>
  - 万代官方简体中文 ULTRA-ACT 商品页（手镯武器轮廓参考）：<https://tamashiiweb.com/item/10206/?wovn=zh-CHS>
  - 希奈拉玛射线 L 形手势合集线索：<https://www.bilibili.com/video/BV1LM411n7wR/>
- 核心装备边界：左腕佩戴**奥特手镯**（右侧远景手臂保持纯银手套无伪镯）；所有涉及手镯武器的动作均遵循「单件武装切换，不同时凭空多出手镯」原则；无头顶红条。
- **`air_special` 依规留空**：未查得杰克在空中独立发射斯派修姆光线或手镯必杀之可靠原剧依据，依规则列入 `unsupported_moves: ["air_special"]`（跳跃中 `P` 不触发）。
- 全 `I` 技纯远程契约：`pulse`、`low_pulse`、`air_pulse`、`ranged_forward`（超级火花）、`motion_236`（八分光轮）、`motion_623`（雾光射线）、`motion_214`（超级长枪）、`motion_41236`（奥特十字）均零近战 `hitboxes` 与零抓投 `target`；`motion_22`（奥特防御盾）为远程护壁防护与反射。
- 三槽必杀差异：一级 `special`（斯派修姆光线·一级，十字蓄力射线）、二级 `special2`（流星踢，高空翻滚急降踢接 `jack_fx_meteor_kick_wave`）、三级 `special3`（希奈拉玛射线·三级，L 形大威力持续束配独立特写 `super_portrait`）。
- Q 蓄力隔离：`charge_start`/`charge`/`charge_stop` 独占 `jack_fx_q_charge{,_start,_stop}`（6px 排斥隙）；其余技能使用专属弹体、光束、护盾与爆气光波。

## 2. 51 招全量装机表

| 招式 ID | 名称 | 类型 | 帧结构 (s/a/r / 总tick) | 伤害 | 耗能 | 特效 / 关键机制 |
| --- | --- | --- | --- | --- | --- | --- |
| `air_crush` | 空中双拳下砸 | `strike` | `4/6/10 (20t)` | `110` | `0` | — |
| `air_pulse` | 空中超级射线 | `projectile` | `6/4/10 (20t)` | `65` | `0` | `jack_fx_air_pulse_flight`, `jack_fx_air_pulse_hit` |
| `air_throw` | 空投 | `throw` | `2/4/18 (24t)` | `65` | `0` | — |
| `axe_kick` | 下劈踢 | `strike` | `11/4/9 (24t)` | `95` | `0` | — |
| `back_counter` | 撤步前蹬 | `strike` | `9/4/12 (25t)` | `65` | `0` | — |
| `burst` | 双臂震开 | `strike` | `5/8/5 (18t)` | `30` | `2000` | `jack_fx_burst_wave` |
| `chase_end` | 追击单拳砸地 | `strike` | `4/6/10 (20t)` | `65` | `0` | — |
| `chase_light1` | 追击左拳 | `strike` | `2/8/10 (20t)` | `65` | `0` | — |
| `chase_light2` | 追击右拳 | `strike` | `5/4/7 (16t)` | `65` | `0` | — |
| `crouch_light` | 蹲身左直拳 | `strike` | `4/4/12 (20t)` | `65` | `0` | — |
| `crouch_light2` | 蹲身右肘击 | `strike` | `6/4/12 (22t)` | `65` | `0` | — |
| `crush` | 双掌下劈 | `strike` | `16/8/12 (36t)` | `130` | `0` | — |
| `dash_heavy` | 冲刺腾身踢 | `strike` | `9/4/12 (25t)` | `65` | `0` | — |
| `dash_light` | 冲刺前手拳 | `strike` | `6/4/12 (22t)` | `65` | `0` | — |
| `dash_throw` | 冲刺擒抱 | `throw` | `2/4/18 (24t)` | `65` | `0` | — |
| `diagonal_heavy` | 斜跳伸腿飞踢 | `strike` | `4/8/11 (23t)` | `90` | `0` | — |
| `diagonal_light` | 斜跳膝撞 | `strike` | `6/5/9 (20t)` | `65` | `0` | — |
| `dive` | 斜下踏踢 | `strike` | `4/9/6 (19t)` | `65` | `0` | — |
| `dodge_counter` | 侧闪短掌反击 | `strike` | `9/6/7 (22t)` | `65` | `0` | — |
| `guard_counter` | 防御反击 | `strike` | `5/8/11 (24t)` | `65` | `1000` | — |
| `heavy` | 跨步掌根击 | `strike` | `9/8/12 (29t)` | `100` | `0` | — |
| `heavy2` | 重击二段·膝撞 | `strike` | `8/3/9 (20t)` | `90` | `0` | — |
| `heavy3` | 重击三段·回旋终结踢 | `strike` | `10/4/10 (24t)` | `115` | `0` | — |
| `launcher` | 蹬地上勾拳 | `strike` | `9/8/12 (29t)` | `75` | `0` | — |
| `light1` | 银拳直刺 | `strike` | `5/3/12 (20t)` | `65` | `0` | — |
| `light2` | 转胯右摆拳 | `strike` | `5/3/12 (20t)` | `65` | `0` | — |
| `light3` | 前脚侧踢 | `strike` | `9/4/11 (24t)` | `65` | `0` | — |
| `light4` | 轻击四段 | `strike` | `11/4/7 (22t)` | `75` | `0` | — |
| `light5` | 轻击五段 | `strike` | `15/5/6 (26t)` | `95` | `0` | — |
| `low_pulse` | 低姿超级射线 | `projectile` | `7/9/7 (23t)` | `65` | `0` | `jack_fx_short_beam`, `jack_fx_short_hit`, `jack_fx_short_start` |
| `motion_214` | 超级长枪 | `projectile` | `14/8/8 (30t)` | `75` | `0` | `jack_fx_lance_flight`, `jack_fx_lance_hit` |
| `motion_22` | 奥特防御盾 | `guard` | `8/16/8 (32t)` | `0` | `150` | `jack_fx_shield_barrier`, `jack_fx_shield_reflect_hit` |
| `motion_236` | 八分光轮 | `projectile` | `9/8/13 (30t)` | `62` | `0` | `jack_fx_saw_flight`, `jack_fx_saw_hit` |
| `motion_41236` | 奥特十字 | `projectile` | `17/10/9 (36t)` | `110` | `0` | `jack_fx_ultra_cross_flight`, `jack_fx_ultra_cross_hit` |
| `motion_623` | 雾光射线 | `projectile` | `9/8/13 (30t)` | `75` | `0` | `jack_fx_fog_beam_flight`, `jack_fx_fog_beam_hit` |
| `pulse` | 超级射线·短射 | `projectile` | `6/8/12 (26t)` | `65` | `0` | `jack_fx_short_beam`, `jack_fx_short_hit`, `jack_fx_short_start` |
| `ranged_forward` | 超级火花 | `projectile` | `13/4/14 (31t)` | `95` | `0` | `jack_fx_spark_flight`, `jack_fx_spark_hit` |
| `slide` | 低身滑铲 | `strike` | `9/8/12 (29t)` | `65` | `0` | — |
| `special` | 斯派修姆光线·一级 | `projectile` | `24/32/16 (72t)` | `180` | `1000` | `jack_fx_specium_beam`, `jack_fx_specium_hit`, `jack_fx_specium_start` |
| `special2` | 流星踢 | `strike` | `22/14/16 (52t)` | `300` | `2000` | `jack_fx_meteor_kick_wave` |
| `special3` | 希奈拉玛射线·三级 | `projectile` | `32/48/16 (96t)` | `480` | `3000` | `jack_fx_cinerama_beam`, `jack_fx_cinerama_hit`, `jack_fx_cinerama_start` |
| `spin_heavy` | 转身后摆踢 | `strike` | `12/8/9 (29t)` | `100` | `0` | — |
| `sweep` | 低位横扫踢 | `strike` | `9/8/12 (29t)` | `65` | `0` | — |
| `tackle` | 肩胸突进撞 | `strike` | `9/8/16 (33t)` | `100` | `0` | — |
| `taunt` | 挑衅 | `gesture` | `0/0/30 (30t)` | `0` | `0` | — |
| `throw_back` | 后投 | `throw` | `2/4/26 (32t)` | `65` | `0` | — |
| `throw_forward` | 前投 | `throw` | `2/4/26 (32t)` | `65` | `0` | — |
| `vertical_heavy` | 垂直跳下压掌 | `strike` | `6/4/11 (21t)` | `90` | `0` | — |
| `vertical_light` | 垂直跳探拳 | `strike` | `6/4/8 (18t)` | `65` | `0` | — |
| `wake_low` | 起身下段踢 | `strike` | `6/5/11 (22t)` | `65` | `0` | — |
| `wake_mid` | 起身中段踢 | `strike` | `9/5/10 (24t)` | `65` | `0` | — |

## 3. 256×256 校准发射点与挂点（见 `emission_points.json`）

| 招式 / 状态 | 部位 | 实测坐标（`anchor=[128,224]`） | 依据分类 |
| --- | --- | --- | --- |
| `air_pulse` | 空中斜下前伸右手指间 | `[38, 77]` (`beam_origin`) | `game_adaptation` |
| `burst` | 胸前蓝色彩色计时器核心 | `[8, 100]` (`attachments[0].anchor`) | `game_system` |
| `low_pulse` | 蹲姿前伸右手指间 | `[81, 92]` / `[68, 96]` (`beam_origin`) | `game_adaptation` |
| `motion_214` | 过肩挥掷右手指尖（超级长枪） | `[88, 116]` (`spawn`) | `canon_verified` |
| `motion_22` | 胸前双臂架盾中心（奥特防御盾） | `[70, 96]` (`attachments[0].anchor`) | `canon_verified` |
| `motion_236` | 前伸右掌缘（八分光轮） | `[101, 113]` (`spawn`) | `canon_verified` |
| `pulse` | 十字手腕交叉处 | `[30, 120]` (`beam_origin`) | `canon_verified` |
| `ranged_forward` | 右手前挥掷出指尖（超级火花） | `[90, 106]` (`spawn`) | `canon_verified` |
| `special` | 右手腕外缘十字交界（斯派修姆光线·一级） | `[30, 125]` (`beam_origin`) | `canon_verified` |
| `special2` | 斜下蹬踹脚底（流星踢冲击波） | `[49, 85]` (`feedback`) | `canon_verified` |
| `special3` | L字垂直右腕外缘（希奈拉玛射线·三级） | `[41, 124]` (`beam_origin`) | `canon_verified` |
| `state:charge_start` | Q 周身蓄能专用层 | `[0, 0]` (`charge_overlay_policy.anchor`) | `game_system` |
| `state:charge` | Q 周身蓄能专用层 | `[0, 0]` (`charge_overlay_policy.anchor`) | `game_system` |
| `state:charge_stop` | Q 周身蓄能专用层 | `[0, 0]` (`charge_overlay_policy.anchor`) | `game_system` |
| `motion_623` | 斜上举右手指尖（雾光射线） | `[63, 132]` (`spawn`) | `canon_verified` |
| `motion_41236` | 双臂前推指尖（奥特十字） | `[102, 116]` (`spawn`) | `canon_verified` |
| `state:crush_charge` | 蓄力举拳手腕中心 | `[26, 107]` / `[26, 108]` / `[25, 115]` (`power_points[0]`) | `game_system` |

## 4. 验收边界

- `root_delegated_by_user` 完成美术与程序装机；`listening_reviewed` 保持 `false`；无录屏（logic/data/visual pixel gate != live gameplay video or human listening review）。
