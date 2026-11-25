# 赛文奥特曼招式与装机卡（Track 2 全量重建）

## 1. 身份与官方依据

- 角色 ID：`ultraseven`（赛文奥特曼 · 昭和 1967 标准形态）
- 称号：`恒星观测员340号`（沿用指挥定案，见 [profile.json](profile.json)）
- 官方参考来源：[圆谷制作官方角色页](https://tsuburaya-prod.com/heroes/ultraseven)、[中文维基百科角色页](https://zh.wikipedia.org/zh-cn/%E8%B6%85%E4%BA%BA%E4%B8%83%E8%99%9F_(%E8%A7%92%E8%89%B2))
- 基本资料：`身高 40 m / 体重 35,000 t`；特征为头顶可拆御宇宙飞镖（头镖）、额头绿色光束灯与分节胸肩护甲（无胸口彩色计时器，不套用初代胸灯）。
- 本轮验收范围：`root_delegated_by_user`；图集与数据检查通过不代表美术或听感通过；无录屏。

## 2. 美术与规格基线（Track 2 Flow 重建）

- 战斗画布与标尺：`256×256`、`anchor=[128, 248]`、站高目标 `160 px`；全套 `123` 个剪辑、`643` 帧由 `REBUILD_ANCHOR` 同比例落格，共用 `28` 色（`<= 32` 色）调色板，零半透明残留。
- 待机与图鉴：`assets/fighters/ultraseven/model-native.png` 与 `catalogue/model-native.png`、`catalogue/anim-strip.png`（`384×256` × 6 帧）同步由新待机条重建；保留既有官方 `portrait.png`。
- 蓄力与爆气统一策略：遵循 `7b2eb2c1` / 统一 `crush` 守卫，`definition.json` 不声明 `impact_sparks` / `crush_charge_effect` / `crush_release_effect`；`Q` 蓄力使用 `seven_fx_q_charge_{start,,stop}` 并以 `charge_overlay_policy.json` 配置 `6px` 间隙零重叠（`0px` 重叠）；`burst` 挂载 `seven_fx_burst_wave`。
- `V4` 特效与远近隔离：完整保留 `77b9b1a1` 光学像素光束（`seven_fx_wide*`、`seven_fx_emerium*`、`seven_shake_pixelfx_beam` 等），同时升级/新增 `seven_fx_air_pulse_flight`、`seven_pixelfx_emerium_air`（均为 `<=32` 色 `{0,255}` 光学翠绿像素束），并保留统一 `crush` 规则。所有 `I` 键与方向技能均为纯粹远程发射（零近战 `hitboxes`），`air_pulse`（独立 6 帧 / 32t 斜下艾梅利姆）与 `air_special`（空中念力头镖 `integer_path` 3 段回收）严格独立。

## 3. 全 52 招矩阵（对齐佐菲 / 初代标准）

| 招式 ID | 显示名 | 类型 | 图集/逻辑时长 | 起/持/收 | 伤害 | 能量 | 输入映射 | 挂载/弹体特效 |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- |
| `air_crush` | 空中双拳下砸 | `strike` | `6f/20t` | `4/6/10` | `110` | `0` |  () | — |
| `air_pulse` | 空中艾梅利姆光线 | `projectile` | `6f/32t` | `8/1/23` | `65` | `0` |  () | `seven_fx_air_pulse_flight` |
| `air_special` | 空中念力头镖（游戏改编） | `projectile` | `14f/33t` | `7/4/22` | `60` | `1000` |  () | `seven_slugger` |
| `air_throw` | 空投 | `throw` | `6f/24t` | `2/4/18` | `65` | `0` |  () | — |
| `axe_kick` | 过顶下劈踢 | `strike` | `8f/24t` | `11/4/9` | `95` | `0` |  ();  () | — |
| `back_counter` | 后撤反击 | `strike` | `6f/22t` | `4/3/15` | `65` | `0` |  () | — |
| `burst` | 爆气脱离 | `strike` | `5f/20t` | `6/8/6` | `30` | `2000` |  () | `seven_fx_burst_wave` |
| `chase_end` | 空中终结砸地 | `strike` | `6f/20t` | `4/6/10` | `65` | `0` |  () | — |
| `chase_light1` | 追击空中轻击一段 | `strike` | `4f/20t` | `2/8/10` | `65` | `0` |  () | — |
| `chase_light2` | 空中轻击二段 | `strike` | `4f/16t` | `5/4/7` | `65` | `0` |  () | — |
| `crouch_light` | 下段轻击一段 | `strike` | `4f/18t` | `3/3/12` | `65` | `0` |  () | — |
| `crouch_light2` | 下段轻击二段 | `strike` | `4f/18t` | `3/7/8` | `65` | `0` |  () | — |
| `crush` | 超重击 | `strike` | `9f/35t` | `12/8/15` | `130` | `0` |  ();  () | — |
| `dash_heavy` | 冲刺飞踢 | `strike` | `6f/22t` | `4/7/11` | `65` | `0` |  () | — |
| `dash_light` | 冲刺拳 | `strike` | `5f/20t` | `4/8/8` | `65` | `0` |  () | — |
| `dash_throw` | 冲刺擒抱 | `throw` | `6f/24t` | `2/4/18` | `65` | `0` |  () | — |
| `diagonal_heavy` | 斜跳飞踢 | `strike` | `5f/23t` | `3/8/12` | `90` | `0` |  () | — |
| `diagonal_light` | 斜跳膝撞 | `strike` | `4f/20t` | `6/5/9` | `65` | `0` |  () | — |
| `dive` | 俯冲踢 | `strike` | `5f/19t` | `4/9/6` | `65` | `0` |  () | — |
| `dodge_counter` | 闪避反击 | `strike` | `5f/20t` | `4/4/12` | `65` | `0` |  () | — |
| `guard_counter` | 防御反击 | `strike` | `6f/24t` | `5/8/11` | `65` | `1000` |  () | — |
| `heavy` | 重直拳 | `strike` | `7f/28t` | `9/8/11` | `100` | `0` |  () | — |
| `heavy2` | 重击二段·高膝撞 | `strike` | `8f/20t` | `8/3/9` | `90` | `0` |  () | — |
| `heavy3` | 重击三段·横踹终结 | `strike` | `8f/24t` | `10/4/10` | `115` | `0` |  () | — |
| `launcher` | 升击 | `strike` | `7f/23t` | `6/8/9` | `75` | `0` |  () | — |
| `light1` | 轻击一段 | `strike` | `5f/20t` | `2/6/12` | `65` | `0` |  () | — |
| `light2` | 轻击二段 | `strike` | `5f/20t` | `4/4/12` | `65` | `0` |  () | — |
| `light3` | 轻击三段 | `strike` | `6f/20t` | `4/5/11` | `65` | `0` |  () | — |
| `light4` | 奥特手刀重劈 | `strike` | `8f/22t` | `10/3/9` | `75` | `0` |  () | — |
| `light5` | 昭和飞踢 | `strike` | `8f/26t` | `12/4/10` | `95` | `0` |  () | — |
| `low_pulse` | 低姿艾梅利姆光线 | `projectile` | `5f/23t` | `7/9/7` | `65` | `0` |  () | `seven_beam_core` |
| `motion_214` | 合掌光线 | `projectile` | `8f/30t` | `10/12/8` | `75` | `0` |  () | `seven_shake_pixelfx_beam` |
| `motion_22` | 超级念力 | `projectile` | `8f/32t` | `10/1/21` | `35` | `300` |  () | `seven_psychic_core` |
| `motion_236` | 楔形光线 | `projectile` | `8f/30t` | `13/1/16` | `62` | `0` |  () | `seven_wedge_core` |
| `motion_41236` | 宽幅光线 | `projectile` | `8f/40t` | `16/12/12` | `105` | `0` |  () | `seven_fx_wide1` |
| `motion_623` | 艾梅利姆光线·对空 | `projectile` | `8f/30t` | `7/1/22` | `90` | `0` |  () | `seven_pixelfx_emerium_air` |
| `pulse` | 艾梅利姆光线 | `projectile` | `6f/26t` | `6/8/12` | `65` | `0` |  () | `seven_beam_core` |
| `ranged_forward` | 头镖投掷 | `projectile` | `8f/31t` | `13/4/14` | `95` | `0` |  () | `seven_slugger` |
| `slide` | 滑铲 | `strike` | `8f/26t` | `4/9/13` | `65` | `0` |  () | — |
| `special` | 集束射线·一级 | `projectile` | `14f/72t` | `24/32/16` | `180` | `1000` |  () | `seven_fx_wide2`, `seven_fx_wide_start` |
| `special2` | 头镖战法 | `projectile` | `10f/96t` | `30/48/18` | `68` | `2000` | 系统/特殊入口 | `seven_slugger_edge` |
| `special3` | 艾梅利姆光线·三级 | `projectile` | `16f/96t` | `32/48/16` | `480` | `3000` | 系统/特殊入口 | `seven_fx_emerium`, `seven_fx_emerium_start` |
| `spin_heavy` | 回旋后踢 | `strike` | `7f/28t` | `9/4/15` | `100` | `0` |  () | — |
| `sweep` | 扫腿 | `strike` | `7f/28t` | `6/7/15` | `65` | `0` |  ();  ();  () | — |
| `tackle` | 突进肩撞 | `strike` | `8f/26t` | `4/9/13` | `100` | `0` |  () | — |
| `taunt` | 挑衅 | `gesture` | `6f/30t` | `0/0/30` | `0` | `0` |  () | — |
| `throw_back` | 后投 | `throw` | `8f/32t` | `2/4/26` | `65` | `0` |  () | — |
| `throw_forward` | 前投 | `throw` | `8f/32t` | `2/4/26` | `65` | `0` |  () | — |
| `vertical_heavy` | 垂直跳下击 | `strike` | `5f/21t` | `6/4/11` | `90` | `0` |  () | — |
| `vertical_light` | 垂直跳轻击 | `strike` | `4f/18t` | `6/4/8` | `65` | `0` |  () | — |
| `wake_low` | 起身下段踢 | `strike` | `5f/22t` | `6/5/11` | `65` | `0` |  () | — |
| `wake_mid` | 起身中段踢 | `strike` | `6f/24t` | `9/5/10` | `65` | `0` |  () | — |

## 4. 发射点与部位校准表（[emission_points.json](emission_points.json)）

坐标系以脚底锚 `(0, 0)` 为原点，`x` 朝前、`y` 朝上，双向允许误差 `<= 2 px`。

| 招式 | 发射部位 | 帧与坐标 | 依据性质 | 来源 |
| --- | --- | --- | --- | --- |
| `pulse` | 额头光束灯（艾梅利姆光线） | f6: `[13, 143]` (`projectile.spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `low_pulse` | 低姿额头光束灯 | f7: `[55, 118]` (`projectile.spawn`), f11: `[56, 123]` (`origin_by_frame.11`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `air_pulse` | 空中额头光束灯（斜下艾梅利姆） | f8: `[-24, 163]` (`projectile.spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `ranged_forward` | 前伸右掌指尖（头镖直掷） | f13: `[88, 125]` (`projectile.spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `motion_236` | 前伸右掌掌刃（楔形光线） | f13: `[54, 145]` (`shots[0].spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `motion_623` | 斜仰额头光束灯（对空艾梅利姆） | f7: `[63, 145]` (`projectile.spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `motion_214` | 双掌前推掌心（合掌光线） | f10: `[71, 128]` (`shots[0].spawn`), f14: `[72, 128]` (`origin_by_frame.14`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `motion_22` | 前推左掌中心（超级念力） | f10: `[79, 138]` (`shots[0].spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `motion_41236` | 单臂L形肘腕交汇（宽幅光线） | f16: `[35, 114]` (`projectile.spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `special` | L形双臂交汇（集束射线·一级） | f24: `[44, 112]` (`shots[0].spawn`), f32: `[44, 110]` (`origin_by_frame.32`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `special2` | 双掌前推（头镖战法） | f30: `[86, 120]` (`shots[0].spawn`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `special3` | B型双指太阳穴额灯（艾梅利姆光线·三级） | f32: `[12, 141]` (`shots[0].spawn`), f68: `[13, 141]` (`origin_by_frame.68`) | canon_verified | https://tsuburaya-prod.com/heroes/ultraseven |
| `air_special` | 空中摘镖掷出右手（空中念力头镖） | f7: `[77, 157]` (`projectile.spawn`) | game_adaptation | https://tsuburaya-prod.com/heroes/ultraseven |
| `burst` | 胸甲核心（爆气脱离波） | f0: `[48, 78]` (`attachments[0].anchor`) | game_system | REBUILD_2D_PLAN.md 2.5.5 |
