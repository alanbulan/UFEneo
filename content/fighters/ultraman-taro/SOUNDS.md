# 泰罗奥特曼音频台账（Track 2 Flow 原创动作音轨）

本文件记录 `ultraman-taro` 的 **121 路 Google Flow 带声视频提取动作音效**（`source_kind="original"`、`listening_reviewed=false`、`true_peak_dbfs=-2.4 <= -1.8`）与既有角色音效/语音的正式运行时映射。

## 1. 合规说明

- 制作源台账：`art/fighters/ultraman-taro/flow-20261204/audio/wav_ledger.json`（全量 121 项均保留 `source_mp4` 与 `source_mp4_sha256`、`wav_sha256` 及裁剪时间窗）。
- 安装目录：`assets/audio/characters/ultraman-taro/`。其中 9 项与既有文件同名（`burst`、`charge_start`、`charge_stop`、`dash`、`dodge`、`down`、`guard`、`jump`、`land`），以 `flow_<name>.wav` 并存安装，不覆盖既有 90 项（180 文件含 .import）既有素材与 SHA。
- 听审边界：所有 121 路新建 `taro_flow_*` 均标注 `listening_reviewed: false`、`metadata_reviewed: true`，未经人工听审不得改写为 `true`。
- 语音/脚步/帧音接线：`footsteps.ultraman-taro` 使用 `walk_forward=64t [0,32]`、`walk_back=32t [0,16]`；`frame_sounds` 覆盖 52 招 + `dash` + 受击/捕获 + `super_transform`/`super_special3` 共 60 项；`state_events` 覆盖 69 个非占位状态事件（`walk` 由 `footsteps.walk_forward/walk_back` 驱动，不设空 `state_events.walk` 占位）。

## 2. 121 路 Flow 音轨索引

| 运行时 ID | 安装文件 | 来源视频 | 窗长 (s) | Peak (dBFS) | RMS (dBFS) |
| --- | --- | --- | --- | --- | --- |
| `taro_flow_air_apex` | `air_apex.wav` | `T3_01b_jump_basic.mp4` | `0.340` | `-2.40` | `-15.28` |
| `taro_flow_air_crush` | `air_crush.wav` | `T3_04_air_heavies_dive.mp4` | `0.570` | `-2.40` | `-15.71` |
| `taro_flow_air_fall` | `air_fall.wav` | `T3_01b_jump_basic.mp4` | `0.320` | `-2.40` | `-18.89` |
| `taro_flow_air_pulse` | `air_pulse.wav` | `T4_02_ranged_air.mp4` | `0.520` | `-2.40` | `-20.28` |
| `taro_flow_air_rise` | `air_rise.wav` | `T3_01_jump_basic.mp4` | `1.210` | `-2.40` | `-22.85` |
| `taro_flow_air_special` | `air_special.wav` | `T4_02_ranged_air.mp4` | `1.250` | `-2.40` | `-18.72` |
| `taro_flow_air_tech` | `air_tech.wav` | `T3_02b_air_tech.mp4` | `0.420` | `-2.40` | `-17.34` |
| `taro_flow_air_throw` | `air_throw.wav` | `T3_05_air_hurt_launch_throw.mp4` | `1.220` | `-2.40` | `-19.00` |
| `taro_flow_axe_kick` | `axe_kick.wav` | `T1_pickup2_dashstop_heavy3_hithigh_axekick.mp4` | `0.850` | `-2.40` | `-17.98` |
| `taro_flow_back_counter` | `back_counter.wav` | `T2_05_counters_taunt.mp4` | `0.480` | `-2.40` | `-21.21` |
| `taro_flow_backstep` | `backstep.wav` | `T1_02_walkback_turn_backstep_dodge.mp4` | `1.060` | `-2.40` | `-18.80` |
| `taro_flow_block` | `block.wav` | `T1_07_guard_pack.mp4` | `0.450` | `-2.40` | `-16.87` |
| `taro_flow_blockstun` | `blockstun.wav` | `T1_07_guard_pack.mp4` | `0.440` | `-2.40` | `-16.77` |
| `taro_flow_bounce` | `bounce.wav` | `T2_09b_down_bounce.mp4` | `0.920` | `-2.40` | `-15.68` |
| `taro_flow_burst` | `flow_burst.wav` | `T1_08_hit_stun_burst.mp4` | `0.710` | `-2.40` | `-14.52` |
| `taro_flow_capture_enclosed` | `capture_enclosed.wav` | `T2_07_grabbed_captures.mp4` | `1.110` | `-2.40` | `-16.56` |
| `taro_flow_capture_restore` | `capture_restore.wav` | `T2_07_grabbed_captures.mp4` | `0.570` | `-2.40` | `-17.19` |
| `taro_flow_capture_shrinking` | `capture_shrinking.wav` | `T2_07_grabbed_captures.mp4` | `0.700` | `-2.40` | `-15.86` |
| `taro_flow_charge` | `charge.wav` | `T2_06_charge_pack.mp4` | `1.450` | `-2.40` | `-20.43` |
| `taro_flow_charge_start` | `flow_charge_start.wav` | `T2_06_charge_pack.mp4` | `0.820` | `-2.40` | `-24.93` |
| `taro_flow_charge_stop` | `flow_charge_stop.wav` | `T2_06_charge_pack.mp4` | `0.850` | `-2.40` | `-21.42` |
| `taro_flow_chase_end` | `chase_end.wav` | `T3_04_air_heavies_dive.mp4` | `0.500` | `-2.40` | `-15.14` |
| `taro_flow_chase_light1` | `chase_light1.wav` | `T3_03_air_lights_chase.mp4` | `0.650` | `-2.40` | `-15.64` |
| `taro_flow_chase_light2` | `chase_light2.wav` | `T3_03_air_lights_chase.mp4` | `0.630` | `-2.40` | `-16.56` |
| `taro_flow_chase_takeoff` | `chase_takeoff.wav` | `T3_02_jump_flips_chase.mp4` | `1.050` | `-2.40` | `-15.18` |
| `taro_flow_crouch` | `crouch.wav` | `T1_09_crouch_stance_guard.mp4` | `0.450` | `-2.40` | `-16.05` |
| `taro_flow_crouch_block` | `crouch_block.wav` | `T1_09_crouch_stance_guard.mp4` | `0.550` | `-2.40` | `-17.98` |
| `taro_flow_crouch_blockstun` | `crouch_blockstun.wav` | `T1_09_crouch_stance_guard.mp4` | `0.500` | `-2.40` | `-18.05` |
| `taro_flow_crouch_guard` | `crouch_guard.wav` | `T1_09_crouch_stance_guard.mp4` | `0.500` | `-2.40` | `-14.42` |
| `taro_flow_crouch_hit` | `crouch_hit.wav` | `T2_02_crouch_hit_low_pulse.mp4` | `0.580` | `-2.40` | `-16.91` |
| `taro_flow_crouch_light` | `crouch_light.wav` | `T2_01_crouch_attacks.mp4` | `0.400` | `-2.40` | `-18.40` |
| `taro_flow_crouch_light2` | `crouch_light2.wav` | `T2_01_crouch_attacks.mp4` | `0.490` | `-2.40` | `-21.65` |
| `taro_flow_crouch_rise` | `crouch_rise.wav` | `T1_09_crouch_stance_guard.mp4` | `0.450` | `-2.40` | `-16.40` |
| `taro_flow_crouch_start` | `crouch_start.wav` | `T1_09_crouch_stance_guard.mp4` | `0.460` | `-2.40` | `-17.57` |
| `taro_flow_crouch_turn` | `crouch_turn.wav` | `T1_09b_crouch_turn.mp4` | `0.660` | `-2.40` | `-21.31` |
| `taro_flow_crush` | `crush.wav` | `T2_03_crush_pack.mp4` | `0.970` | `-2.40` | `-17.93` |
| `taro_flow_crush_charge` | `crush_charge.wav` | `T2_03_crush_pack.mp4` | `0.850` | `-2.40` | `-18.31` |
| `taro_flow_crush_charged` | `crush_charged.wav` | `T2_03_crush_pack.mp4` | `1.200` | `-2.40` | `-19.24` |
| `taro_flow_dash` | `flow_dash.wav` | `T1_03_dash_chain.mp4` | `1.110` | `-2.40` | `-25.71` |
| `taro_flow_dash_heavy` | `dash_heavy.wav` | `T1_06b_heavy2_heavy3_dash_heavy_tackle.mp4` | `1.080` | `-2.40` | `-21.19` |
| `taro_flow_dash_light` | `dash_light.wav` | `T1_03_dash_chain.mp4` | `0.860` | `-2.40` | `-18.67` |
| `taro_flow_dash_start` | `dash_start.wav` | `T1_03_dash_chain.mp4` | `0.420` | `-2.40` | `-18.83` |
| `taro_flow_dash_stop` | `dash_stop.wav` | `T1_pickup2_dashstop_heavy3_hithigh_axekick.mp4` | `0.730` | `-2.40` | `-13.71` |
| `taro_flow_dash_throw` | `dash_throw.wav` | `T2_pickup_throws_grab_ranged.mp4` | `0.410` | `-2.40` | `-21.77` |
| `taro_flow_defeat` | `defeat.wav` | `T3_06_match_flow.mp4` | `0.730` | `-2.40` | `-18.53` |
| `taro_flow_diagonal_heavy` | `diagonal_heavy.wav` | `T3_04_air_heavies_dive.mp4` | `0.550` | `-2.40` | `-18.23` |
| `taro_flow_diagonal_light` | `diagonal_light.wav` | `T3_03_air_lights_chase.mp4` | `0.630` | `-2.40` | `-17.06` |
| `taro_flow_dive` | `dive.wav` | `T3_04_air_heavies_dive.mp4` | `0.720` | `-2.40` | `-14.45` |
| `taro_flow_dodge` | `flow_dodge.wav` | `T1_pickup_dodge_dashstop_axekick.mp4` | `0.800` | `-2.40` | `-25.26` |
| `taro_flow_dodge_counter` | `dodge_counter.wav` | `T2_05_counters_taunt.mp4` | `0.540` | `-2.40` | `-25.62` |
| `taro_flow_down` | `flow_down.wav` | `T2_09b_down_bounce.mp4` | `0.480` | `-2.40` | `-16.30` |
| `taro_flow_flip_back` | `flip_back.wav` | `T3_02_jump_flips_chase.mp4` | `0.940` | `-2.40` | `-19.13` |
| `taro_flow_flip_forward` | `flip_forward.wav` | `T3_02_jump_flips_chase.mp4` | `0.800` | `-2.40` | `-16.38` |
| `taro_flow_getup` | `getup.wav` | `T2_10b_wakes_rangedback.mp4` | `0.680` | `-2.40` | `-23.47` |
| `taro_flow_grabbed` | `grabbed.wav` | `T2_pickup_throws_grab_ranged.mp4` | `0.500` | `-2.40` | `-23.04` |
| `taro_flow_guard` | `flow_guard.wav` | `T1_07_guard_pack.mp4` | `0.350` | `-2.40` | `-22.69` |
| `taro_flow_guard_counter` | `guard_counter.wav` | `T1_07_guard_pack.mp4` | `0.650` | `-2.40` | `-17.27` |
| `taro_flow_guardbreak` | `guardbreak.wav` | `T1_07_guard_pack.mp4` | `1.270` | `-2.40` | `-15.50` |
| `taro_flow_heavy` | `heavy.wav` | `T1_05b_heavy_launcher_spin_axe.mp4` | `0.440` | `-2.40` | `-16.83` |
| `taro_flow_heavy2` | `heavy2.wav` | `T1_06b_heavy2_heavy3_dash_heavy_tackle.mp4` | `0.640` | `-2.40` | `-20.35` |
| `taro_flow_heavy3` | `heavy3.wav` | `T1_pickup2_dashstop_heavy3_hithigh_axekick.mp4` | `0.640` | `-2.40` | `-16.97` |
| `taro_flow_hit` | `hit.wav` | `T1_08_hit_stun_burst.mp4` | `0.580` | `-2.40` | `-17.29` |
| `taro_flow_hit_air` | `hit_air.wav` | `T3_05_air_hurt_launch_throw.mp4` | `0.840` | `-2.40` | `-14.17` |
| `taro_flow_hit_crouch` | `hit_crouch.wav` | `T2_02_crouch_hit_low_pulse.mp4` | `0.740` | `-2.40` | `-17.94` |
| `taro_flow_hit_high` | `hit_high.wav` | `T1_pickup2_dashstop_heavy3_hithigh_axekick.mp4` | `1.100` | `-2.40` | `-15.28` |
| `taro_flow_hit_mid` | `hit_mid.wav` | `T1_08_hit_stun_burst.mp4` | `0.820` | `-2.40` | `-18.80` |
| `taro_flow_idle` | `idle.wav` | `T1_01_idle_walk_run.mp4` | `1.400` | `-2.40` | `-17.96` |
| `taro_flow_intro` | `intro.wav` | `T3_06_match_flow.mp4` | `0.560` | `-2.40` | `-19.65` |
| `taro_flow_jump` | `flow_jump.wav` | `T3_01b_jump_basic.mp4` | `0.550` | `-2.40` | `-17.01` |
| `taro_flow_ko` | `ko.wav` | `T2_09b_down_bounce.mp4` | `0.560` | `-2.40` | `-17.71` |
| `taro_flow_land` | `flow_land.wav` | `T3_01b_jump_basic.mp4` | `0.440` | `-2.40` | `-18.35` |
| `taro_flow_launch_fall` | `launch_fall.wav` | `T3_05_air_hurt_launch_throw.mp4` | `0.480` | `-2.40` | `-19.38` |
| `taro_flow_launch_rise` | `launch_rise.wav` | `T3_05_air_hurt_launch_throw.mp4` | `0.600` | `-2.40` | `-14.20` |
| `taro_flow_launcher` | `launcher.wav` | `T1_05b_heavy_launcher_spin_axe.mp4` | `0.520` | `-2.40` | `-17.16` |
| `taro_flow_light1` | `light1.wav` | `T1_04b_light1_to_light5.mp4` | `1.140` | `-2.40` | `-16.98` |
| `taro_flow_light2` | `light2.wav` | `T1_04b_light1_to_light5.mp4` | `0.940` | `-2.40` | `-18.86` |
| `taro_flow_light3` | `light3.wav` | `T1_04b_light1_to_light5.mp4` | `0.920` | `-2.40` | `-22.38` |
| `taro_flow_light4` | `light4.wav` | `T1_04b_light1_to_light5.mp4` | `0.920` | `-2.40` | `-21.58` |
| `taro_flow_light5` | `light5.wav` | `T1_04b_light1_to_light5.mp4` | `0.670` | `-2.40` | `-20.85` |
| `taro_flow_low_pulse` | `low_pulse.wav` | `T2_02_crouch_hit_low_pulse.mp4` | `0.440` | `-2.40` | `-17.49` |
| `taro_flow_motion_214` | `motion_214.wav` | `T4_03_motion_236_623_214.mp4` | `0.500` | `-2.40` | `-18.81` |
| `taro_flow_motion_22` | `motion_22.wav` | `T4_04_motion_22_41236.mp4` | `0.650` | `-2.40` | `-21.14` |
| `taro_flow_motion_236` | `motion_236.wav` | `T4_03_motion_236_623_214.mp4` | `0.550` | `-2.40` | `-17.09` |
| `taro_flow_motion_41236` | `motion_41236.wav` | `T4_04_motion_22_41236.mp4` | `1.380` | `-2.40` | `-15.24` |
| `taro_flow_motion_623` | `motion_623.wav` | `T4_03_motion_236_623_214.mp4` | `0.500` | `-2.40` | `-19.71` |
| `taro_flow_pulse` | `pulse.wav` | `T4_01_ranged_ground.mp4` | `0.680` | `-2.40` | `-23.09` |
| `taro_flow_ranged_back` | `ranged_back.wav` | `T2_10b_wakes_rangedback.mp4` | `0.650` | `-2.40` | `-24.66` |
| `taro_flow_ranged_forward` | `ranged_forward.wav` | `T2_pickup_throws_grab_ranged.mp4` | `0.780` | `-2.40` | `-16.57` |
| `taro_flow_roll_back` | `roll_back.wav` | `T2_10c_rolls_stand.mp4` | `0.870` | `-2.40` | `-24.86` |
| `taro_flow_roll_forward` | `roll_forward.wav` | `T2_10c_rolls_stand.mp4` | `1.140` | `-2.40` | `-25.94` |
| `taro_flow_run` | `run.wav` | `T1_01_idle_walk_run.mp4` | `1.140` | `-2.40` | `-25.70` |
| `taro_flow_slide` | `slide.wav` | `T2_01_crouch_attacks.mp4` | `0.850` | `-2.40` | `-17.52` |
| `taro_flow_special` | `special.wav` | `T4_05_special_lv1.mp4` | `1.500` | `-2.40` | `-18.50` |
| `taro_flow_special2` | `special2.wav` | `T4_06_v2_special2_lv2.mp4` | `0.900` | `-2.40` | `-16.11` |
| `taro_flow_special3` | `special3.wav` | `T4_07_v2_special3_lv3.mp4` | `1.550` | `-2.40` | `-21.53` |
| `taro_flow_spin_heavy` | `spin_heavy.wav` | `T1_05b_heavy_launcher_spin_axe.mp4` | `0.500` | `-2.40` | `-17.41` |
| `taro_flow_stun` | `stun.wav` | `T1_08_hit_stun_burst.mp4` | `1.540` | `-2.40` | `-15.66` |
| `taro_flow_sweep` | `sweep.wav` | `T2_01_crouch_attacks.mp4` | `0.750` | `-2.40` | `-16.65` |
| `taro_flow_tackle` | `tackle.wav` | `T1_06b_heavy2_heavy3_dash_heavy_tackle.mp4` | `1.080` | `-2.40` | `-22.05` |
| `taro_flow_takeoff` | `takeoff.wav` | `T3_01b_jump_basic.mp4` | `0.370` | `-2.40` | `-15.43` |
| `taro_flow_taunt` | `taunt.wav` | `T2_05_counters_taunt.mp4` | `0.600` | `-2.40` | `-24.84` |
| `taro_flow_throw_back` | `throw_back.wav` | `T2_pickup_throws_grab_ranged.mp4` | `0.840` | `-2.40` | `-13.59` |
| `taro_flow_throw_forward` | `throw_forward.wav` | `T2_04_throws_ground.mp4` | `0.780` | `-2.40` | `-23.53` |
| `taro_flow_throw_tech` | `throw_tech.wav` | `T2_04_throws_ground.mp4` | `0.540` | `-2.40` | `-17.47` |
| `taro_flow_thrown_air` | `thrown_air.wav` | `T2_08_thrown_victims.mp4` | `1.250` | `-2.40` | `-14.47` |
| `taro_flow_thrown_back` | `thrown_back.wav` | `T2_08_thrown_victims.mp4` | `1.070` | `-2.40` | `-14.85` |
| `taro_flow_thrown_dash` | `thrown_dash.wav` | `T2_08_thrown_victims.mp4` | `0.960` | `-2.40` | `-14.23` |
| `taro_flow_thrown_forward` | `thrown_forward.wav` | `T2_08_thrown_victims.mp4` | `0.580` | `-2.40` | `-15.53` |
| `taro_flow_timeout` | `timeout.wav` | `T3_06_match_flow.mp4` | `1.080` | `-2.40` | `-18.41` |
| `taro_flow_turn` | `turn.wav` | `T1_02_walkback_turn_backstep_dodge.mp4` | `0.620` | `-2.40` | `-25.59` |
| `taro_flow_vertical_heavy` | `vertical_heavy.wav` | `T3_04_air_heavies_dive.mp4` | `0.480` | `-2.40` | `-15.67` |
| `taro_flow_vertical_jump` | `vertical_jump.wav` | `T3_01b_jump_basic.mp4` | `0.570` | `-2.40` | `-17.16` |
| `taro_flow_vertical_light` | `vertical_light.wav` | `T3_03_air_lights_chase.mp4` | `0.500` | `-2.40` | `-16.01` |
| `taro_flow_victory` | `victory.wav` | `T3_06_match_flow.mp4` | `1.080` | `-2.40` | `-15.04` |
| `taro_flow_wake` | `wake.wav` | `T2_10b_wakes_rangedback.mp4` | `0.710` | `-2.40` | `-24.59` |
| `taro_flow_wake_low` | `wake_low.wav` | `T2_10b_wakes_rangedback.mp4` | `0.730` | `-2.40` | `-19.62` |
| `taro_flow_wake_mid` | `wake_mid.wav` | `T2_10b_wakes_rangedback.mp4` | `0.440` | `-2.40` | `-18.49` |
| `taro_flow_walk` | `walk.wav` | `T1_01_idle_walk_run.mp4` | `1.040` | `-2.40` | `-26.78` |
| `taro_flow_walk_back` | `walk_back.wav` | `T1_02_walkback_turn_backstep_dodge.mp4` | `1.030` | `-2.40` | `-28.57` |
| `taro_flow_walk_forward` | `walk_forward.wav` | `T1_01_idle_walk_run.mp4` | `1.040` | `-2.40` | `-26.78` |
| `taro_flow_win` | `win.wav` | `T3_06_match_flow.mp4` | `1.080` | `-2.40` | `-15.04` |
