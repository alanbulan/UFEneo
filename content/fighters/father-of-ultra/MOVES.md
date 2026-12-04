# 奥特之父招式与装机卡（Track 2 全量重建）

## 1. 身份与官方依据

- 角色 ID：`father-of-ultra`（奥特之父 / 凯恩 · 1972 初登场无胡须无披风造型）
- 称号：`宇宙警备队大队长`（见 [profile.json](profile.json) / [catalogue_profile.json](catalogue_profile.json)）
- 官方参考来源：[圆谷制作官方角色页](https://tsuburaya-prod.com/heroes/father-of-ultra)、[TV东京资料页](https://www.tv-tokyo.co.jp/anime/ulden2012/sp/chara/index.html)、[讲谈社《艾斯27》](https://cocreco.kodansha.co.jp/telemaga/news/feature/kaijubiyori/rNeiV?page=2)、[讲谈社《捷德25》](https://cocreco.kodansha.co.jp/telemaga/news/feature/kaijubiyori/gdxoB)、[讲谈社输能训练](https://cocreco.kodansha.co.jp/telemaga/news/feature/kaijubiyori/YfJlj?page=2)
- 基本资料：`身高 45 m / 体重 50,000 t`；1972 初登场外观为朱红胸腹、银肩领、红手套、奥特腰带、蓝色彩色计时器与双长角，**无胡须、无披风**。
- 本轮验收范围：`root_delegated_by_user`；图集与数据校验通过不代表美术或听感通过；无录屏。

## 2. 美术与规格基线（Track 2 Flow 重建）

- 战斗画布与标尺：`256×256`、`anchor=[128, 224]`、待机站高 `160 px`（浮空/受投扩展格 `320×320` anchor `[160, 288]`、`thrown_dash` `384×384` anchor `[192, 352]`）；全套 `121` 态、`624` 帧同比例落格，共用 `28` 色（`<= 32` 色）调色板，二值 Alpha `{0, 255}`。
- 待机与图鉴：`assets/fighters/father-of-ultra/model-native.png`、`portraits/hud.png`（40×40）、`catalogue/model-native.png`、`catalogue/anim-strip.png`（`384×256` × 6 帧）与 1972 无胡须无披风版 `super_portrait/atlas.png` 已全部更新同步。
- Q 蓄力与爆气：`Q` 蓄力使用 `father_fx_q_charge_{start,,stop}`，依 `charge_overlay_policy.json` 配置 `6px` 零重叠间隙；`burst` 挂载 `father_fx_burst_wave`（胸前计时器 `[10, 116]`）。
- 全 I 技纯远程契约：所有 `I` 键与五方向技均为纯粹远程发射或远程防护（零近战 `hitboxes` 与抓投 `target`）。`motion_41236` 为远程闪光波版「奥特阵列」，`motion_22`「奥特屏障」携带 `guard_box` + `projectile_guard="reflect"` 护壁，S3「能量充填」`special3` 于 `t42` 触发 `self_heal=150`（纯 1v1 辅助，零攻击框）。

## 3. 全 52 招矩阵

| 招式 ID | 显示名 | 类型 | 图集/逻辑时长 | 起/持/收 | 伤害 | 能量 | 挂载/弹体特效 |
| --- | --- | --- | --- | --- | ---: | ---: | --- |
| `air_crush` | 空中双拳下砸 | `strike` | `6f/20t` | `4/3/13` | `110` | `0` | — |
| `air_pulse` | 空中掌弹 | `projectile` | `5f/20t` | `14/1/5` | `65` | `0` | `father_fx_pulse_flight` |
| `air_special` | 空中父亲射击（游戏改编） | `projectile` | `8f/24t` | `10/1/13` | `60` | `1000` | `father_fx_beam` |
| `air_throw` | 空投·空中揽肩翻摔 | `throw` | `6f/24t` | `2/3/19` | `65` | `0` | — |
| `axe_kick` | 下劈踢 | `strike` | `8f/24t` | `11/4/9` | `95` | `0` | — |
| `back_counter` | 后闪反击 | `strike` | `6f/22t` | `4/3/15` | `65` | `0` | — |
| `burst` | 父亲爆气 | `strike` | `5f/18t` | `5/8/5` | `30` | `2000` | `father_fx_burst_wave` |
| `chase_end` | 追击双掌砸地 | `strike` | `6f/16t` | `6/6/4` | `65` | `0` | — |
| `chase_light1` | 追击前刺拳 | `strike` | `4f/20t` | `5/3/12` | `65` | `0` | — |
| `chase_light2` | 追击横肘 | `strike` | `4f/16t` | `4/8/4` | `65` | `0` | — |
| `crouch_light` | 蹲姿下段直拳 | `strike` | `4f/18t` | `6/4/8` | `65` | `0` | — |
| `crouch_light2` | 蹲姿二段直拳 | `strike` | `4f/18t` | `6/4/8` | `65` | `0` | — |
| `crush` | 双拳破甲砸击 | `strike` | `9f/33t` | `12/8/13` | `130` | `0` | — |
| `dash_heavy` | 冲刺飞踢 | `strike` | `6f/12t` | `4/3/5` | `65` | `0` | — |
| `dash_light` | 冲刺直拳 | `strike` | `5f/20t` | `4/4/12` | `65` | `0` | — |
| `dash_throw` | 冲步抱身摔 | `throw` | `6f/24t` | `2/4/18` | `65` | `0` | — |
| `diagonal_heavy` | 斜跳飞踢 | `strike` | `5f/23t` | `8/3/12` | `90` | `0` | — |
| `diagonal_light` | 斜跳膝撞 | `strike` | `4f/20t` | `5/10/5` | `65` | `0` | — |
| `dive` | 俯冲脚跟踢 | `strike` | `5f/19t` | `4/9/6` | `65` | `0` | — |
| `dodge_counter` | 闪避反击 | `strike` | `5f/20t` | `4/4/12` | `65` | `0` | — |
| `guard_counter` | 防御反击 | `strike` | `6f/24t` | `8/5/11` | `65` | `1000` | — |
| `heavy` | 踏步重拳 | `strike` | `7f/28t` | `9/4/15` | `100` | `0` | — |
| `heavy2` | 重击二段·膝撞 | `strike` | `8f/20t` | `8/3/9` | `90` | `0` | — |
| `heavy3` | 重击三段·回旋终结踢 | `strike` | `8f/24t` | `10/4/10` | `115` | `0` | — |
| `launcher` | 升龙上勾拳 | `strike` | `7f/23t` | `8/3/12` | `75` | `0` | — |
| `light1` | 前手短直拳 | `strike` | `5f/20t` | `5/3/12` | `65` | `0` | — |
| `light2` | 后手直拳 | `strike` | `5f/20t` | `5/3/12` | `65` | `0` | — |
| `light3` | 进身上勾拳 | `strike` | `6f/20t` | `5/3/12` | `65` | `0` | — |
| `light4` | 轻击四段 | `strike` | `8f/22t` | `10/3/9` | `75` | `0` | — |
| `light5` | 轻击五段 | `strike` | `8f/26t` | `12/4/10` | `95` | `0` | — |
| `low_pulse` | 低姿掌弹 | `projectile` | `5f/23t` | `16/1/6` | `65` | `0` | `father_fx_pulse_flight` |
| `motion_214` | 父亲光轮 | `projectile` | `8f/40t` | `13/16/11` | `62` | `0` | `father_fx_catch_back/front`, `father_fx_rings` |
| `motion_22` | 奥特屏障 | `guard` | `8f/40t` | `13/16/11` | `34` | `150` | `father_fx_barrier` |
| `motion_236` | 父亲光掌波 | `projectile` | `8f/40t` | `18/16/6` | `62` | `0` | `father_fx_arrow_flight` |
| `motion_41236` | 奥特阵列 | `projectile` | `8f/40t` | `18/12/10` | `95` | `0` | `father_fx_ultra_array_flight/trail` |
| `motion_623` | 父亲螺旋波 | `projectile` | `8f/40t` | `13/16/11` | `90` | `0` | `father_fx_spiral` |
| `pulse` | 父亲掌弹 | `projectile` | `6f/27t` | `16/1/10` | `65` | `0` | `father_fx_pulse_flight` |
| `ranged_forward` | 月牙射击 | `projectile` | `8f/32t` | `18/1/13` | `95` | `0` | `father_fx_arrow_flight` |
| `slide` | 低身滑铲 | `strike` | `8f/26t` | `8/9/9` | `65` | `0` | — |
| `special` | 父亲射击 | `projectile` | `16f/72t` | `24/32/16` | `180` | `1000` | `father_fx_beam` |
| `special2` | 奥特之角·力量光束 | `projectile` | `16f/80t` | `32/32/16` | `300` | `2000` | `father_fx_beam` |
| `special3` | 能量充填 | `support` | `16f/96t` | `32/48/16` | `0` | `3000` | `father_fx_ultra_charge_wave` |
| `spin_heavy` | 回身横扫肘 | `strike` | `7f/28t` | `9/4/15` | `100` | `0` | — |
| `sweep` | 低扫脚跟 | `strike` | `7f/28t` | `8/12/8` | `65` | `0` | — |
| `tackle` | 沉肩突进 | `strike` | `8f/26t` | `7/6/13` | `100` | `0` | — |
| `taunt` | 抱拳行礼 | `gesture` | `6f/30t` | `0/0/30` | `0` | `0` | — |
| `throw_back` | 后投·抱腰回身摔 | `throw` | `8f/32t` | `2/6/24` | `65` | `0` | — |
| `throw_forward` | 前投·扣臂过肩摔 | `throw` | `8f/32t` | `2/6/24` | `65` | `0` | — |
| `vertical_heavy` | 垂直跳下砸拳 | `strike` | `5f/21t` | `9/8/4` | `90` | `0` | — |
| `vertical_light` | 垂直跳短拳 | `strike` | `4f/18t` | `6/4/8` | `65` | `0` | — |
| `wake_low` | 起身下段踢 | `strike` | `5f/22t` | `6/5/11` | `65` | `0` | — |
| `wake_mid` | 起身中段踢 | `strike` | `6f/24t` | `9/5/10` | `65` | `0` | — |

## 4. 发射点与部位校准表

坐标系以脚底锚 `(0, 0)` 为原点、`x` 朝前、`y` 朝上，全部按 Track 2 `256×256` 整帧 Alpha 实测校准，与本人发射部位误差 `<= 2 px`。

| 招式 | 发射/中心部位 | 帧与坐标 | 依据性质 |
| --- | --- | --- | --- |
| `pulse` | 前伸右掌中心 | f15: `[54, 118]` (`shots[0].spawn`) | game_adaptation |
| `low_pulse` | 低蹲前伸手掌 | f15: `[60, 90]` (`shots[0].spawn`) | game_adaptation |
| `air_pulse` | 空中L架势手掌 | f12: `[36, 109]` (`shots[0].spawn`) | game_adaptation |
| `ranged_forward` | 前伸指尖（月牙射击） | f16: `[65, 120]` (`shots[0].spawn`) | canon_verified |
| `motion_236` | 全展前伸掌刃 | f18: `[78, 116]` (`shots[0].spawn`) | game_adaptation |
| `motion_623` | 双手上举近角/太阳穴 | f13: `[34, 132]` (`shots[0].spawn`) | game_adaptation |
| `motion_214` | 前推掷环掌缘 | f18: `[46, 132]` (`shots[0].spawn`) | game_adaptation |
| `motion_22` | 前推双臂光壁（奥特屏障） | f8..28: `guard_box=[20, 12, 58, 134]`，`anchor=[49, 82]` | canon_verified (`projectile_guard=reflect`) |
| `motion_41236` | 双掌前推闪光波（奥特阵列改编） | f18: `[61, 125]` (`shots[0].spawn`, `beam_origin`) | game_adaptation |
| `special` | 右臂 L 字水平腕掌（父亲射击） | f35..42: `[47, 115]` (`box=[0,-34,420,68]`, `life=8`) | canon_verified |
| `special2` | 双角之间根部（奥特之角·力量光束） | f40..49: `[24, 134]` (`box=[0,-34,480,68]`, `life=10`) | game_adaptation |
| `special3` | 胸前蓝色彩色计时器（能量充填） | f40..55: `[6, 111]` / `[8, 111]` / `[8, 112]` (`attachments[0].anchor`)，`f42 self_heal=150` | canon_verified（1v1自疗改编） |
| `air_special` | 空中 L 字右掌腕（空中父亲射击） | f10..11: `[48, 144]`, f12..14: `[48, 142]`, f15..17: `[38, 138]` (`box=[0,-31,280,61]`) | game_adaptation |
| `burst` | 胸前彩色计时器核心 | f5..17: `[10, 116]` (`attachments[0].anchor`) | game_system |

## 5. 待核查与验收边界

- `listening_reviewed` 保持 `false`，音频与画面表现尚未经过真人实机听审与录屏审阅（无录屏）。
- 1972 初登场造型无胡须、无披风；若后续新增披风或大光线独立形态，另行核据制作。
