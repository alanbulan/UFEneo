# 艾斯奥特曼音频台账（Track 2 Flow 原创动作音轨）

本文件记录 `ultraman-ace` 的 **121 路 Google Flow 带声视频提取动作音效**（`source_kind="original"`、`listening_reviewed=false`、`true_peak_dbfs=-2.4 <= -1.8`）与既有角色音效/语音的正式运行时映射。

## 1. 合规说明

- 制作源台账：`art/fighters/ultraman-ace/flow-20261204/audio/wav_ledger.json`（全量 121 项均通过波形互相关追溯到 `clips/*.mp4` 与裁剪时间窗，并保留 `video_source` 与 `video_sha256`）。
- 安装目录：`assets/audio/characters/ultraman-ace/`。其中 9 项与历史命名冲突（`burst`、`charge_start`、`charge_stop`、`dash`、`dodge`、`down`、`guard`、`jump`、`land`），以 `flow_<name>.wav` 并存安装，不覆盖既有 104 项运行时音轨与 SHA。
- 听审边界：所有 121 路新建 `ace_flow_*` 均标注 `listening_reviewed: false`、`metadata_reviewed: true`，须待人工听审后再置 `true`。
- 语音/脚步/帧音接线：`footsteps.ultraman-ace` 使用 `walk_forward=64t [0,32]`、`walk_back=48t [0,24]`；`frame_sounds` 覆盖 52 招 + `dash` + 受击/捕获共 58 项；`state_events` 覆盖 70 个状态事件。

## 2. 121 路 Flow 音轨索引

| 运行时 ID | 安装文件 | 来源视频 | 窗长 (s) | Peak (dBFS) | RMS (dBFS) |
| --- | --- | --- | --- | --- | --- |
| `ace_flow_air_apex` | `air_apex.wav` | `T3_01_jump_basic.mp4` | `0.500` | `-2.40` | `-14.04` |
| `ace_flow_air_crush` | `air_crush.wav` | `T3_04b_air_chops_dry.mp4` | `0.570` | `-2.40` | `-16.62` |
| `ace_flow_air_fall` | `air_fall.wav` | `T3_01_jump_basic.mp4` | `0.600` | `-2.40` | `-17.06` |
| `ace_flow_air_pulse` | `air_pulse.wav` | `T4_02_ranged_air.mp4` | `1.250` | `-2.40` | `-15.85` |
| `ace_flow_air_rise` | `air_rise.wav` | `T3_01_jump_basic.mp4` | `0.630` | `-2.40` | `-13.44` |
| `ace_flow_air_special` | `air_special.wav` | `T4_02_ranged_air.mp4` | `1.500` | `-2.40` | `-15.89` |
| `ace_flow_air_tech` | `air_tech.wav` | `T3_02_jump_flips_chase.mp4` | `0.670` | `-2.40` | `-16.59` |
| `ace_flow_air_throw` | `air_throw.wav` | `T3_05_air_hurt_launch_throw.mp4` | `1.040` | `-2.40` | `-22.61` |
| `ace_flow_axe_kick` | `axe_kick.wav` | `T1_05_heavy_launcher_spin_axe.mp4` | `1.280` | `-2.40` | `-16.33` |
| `ace_flow_back_counter` | `back_counter.wav` | `T2_05_counters_taunt.mp4` | `1.100` | `-2.40` | `-19.65` |
| `ace_flow_backstep` | `backstep.wav` | `T1_02_walkback_turn_backstep_dodge.mp4` | `1.050` | `-2.40` | `-20.11` |
| `ace_flow_block` | `block.wav` | `T1_07_guard_pack.mp4` | `0.400` | `-2.40` | `-15.35` |
| `ace_flow_blockstun` | `blockstun.wav` | `T1_07_guard_pack.mp4` | `0.350` | `-2.40` | `-17.39` |
| `ace_flow_bounce` | `bounce.wav` | `T2_09_down_bounce_wake.mp4` | `0.660` | `-2.40` | `-17.91` |
| `ace_flow_burst` | `flow_burst.wav` | `T1_08_hit_stun_burst.mp4` | `1.080` | `-2.40` | `-14.88` |
| `ace_flow_capture_enclosed` | `capture_enclosed.wav` | `T2_07_grabbed_captures.mp4` | `1.200` | `-2.40` | `-9.84` |
| `ace_flow_capture_restore` | `capture_restore.wav` | `T2_07_grabbed_captures.mp4` | `1.350` | `-2.40` | `-17.13` |
| `ace_flow_capture_shrinking` | `capture_shrinking.wav` | `T2_07_grabbed_captures.mp4` | `0.950` | `-2.40` | `-15.35` |
| `ace_flow_charge` | `charge.wav` | `T2_06_charge_pack.mp4` | `1.600` | `-2.40` | `-14.06` |
| `ace_flow_charge_start` | `flow_charge_start.wav` | `T2_06_charge_pack.mp4` | `0.700` | `-2.40` | `-11.54` |
| `ace_flow_charge_stop` | `flow_charge_stop.wav` | `T2_06_charge_pack.mp4` | `1.100` | `-2.40` | `-13.49` |
| `ace_flow_chase_end` | `chase_end.wav` | `T3_04b_air_chops_dry.mp4` | `0.600` | `-2.40` | `-15.64` |
| `ace_flow_chase_light1` | `chase_light1.wav` | `T3_03_air_lights_chase.mp4` | `0.950` | `-2.40` | `-18.25` |
| `ace_flow_chase_light2` | `chase_light2.wav` | `T3_03_air_lights_chase.mp4` | `1.000` | `-2.40` | `-21.06` |
| `ace_flow_chase_takeoff` | `chase_takeoff.wav` | `T3_02_jump_flips_chase.mp4` | `0.600` | `-2.40` | `-16.95` |
| `ace_flow_crouch` | `crouch.wav` | `T1_09_crouch_stance_guard.mp4` | `0.360` | `-2.40` | `-16.21` |
| `ace_flow_crouch_block` | `crouch_block.wav` | `T1_09_crouch_stance_guard.mp4` | `0.380` | `-2.40` | `-23.03` |
| `ace_flow_crouch_blockstun` | `crouch_blockstun.wav` | `T1_09_crouch_stance_guard.mp4` | `0.400` | `-2.40` | `-23.25` |
| `ace_flow_crouch_guard` | `crouch_guard.wav` | `T1_09_crouch_stance_guard.mp4` | `0.340` | `-2.40` | `-20.39` |
| `ace_flow_crouch_hit` | `crouch_hit.wav` | `T1_09b_crouch_turn_hit.mp4` | `1.000` | `-2.40` | `-17.41` |
| `ace_flow_crouch_light` | `crouch_light.wav` | `T2_01_crouch_attacks.mp4` | `0.520` | `-2.40` | `-17.43` |
| `ace_flow_crouch_light2` | `crouch_light2.wav` | `T2_01_crouch_attacks.mp4` | `0.620` | `-2.40` | `-17.32` |
| `ace_flow_crouch_rise` | `crouch_rise.wav` | `T1_09_crouch_stance_guard.mp4` | `0.630` | `-2.40` | `-17.99` |
| `ace_flow_crouch_start` | `crouch_start.wav` | `T1_09_crouch_stance_guard.mp4` | `0.480` | `-2.40` | `-18.24` |
| `ace_flow_crouch_turn` | `crouch_turn.wav` | `T1_09b_crouch_turn_hit.mp4` | `1.020` | `-2.40` | `-26.63` |
| `ace_flow_crush` | `crush.wav` | `T2_03_crush_pack.mp4` | `1.050` | `-2.40` | `-16.59` |
| `ace_flow_crush_charge` | `crush_charge.wav` | `T2_03_crush_pack.mp4` | `1.450` | `-2.40` | `-13.88` |
| `ace_flow_crush_charged` | `crush_charged.wav` | `T2_03_crush_pack.mp4` | `1.350` | `-2.40` | `-17.68` |
| `ace_flow_dash` | `flow_dash.wav` | `T1_03_dash_chain.mp4` | `0.970` | `-2.40` | `-24.58` |
| `ace_flow_dash_heavy` | `dash_heavy.wav` | `T1_06_heavy2_heavy3_dash_heavy_tackle.mp4` | `1.380` | `-2.40` | `-18.56` |
| `ace_flow_dash_light` | `dash_light.wav` | `T1_03_dash_chain.mp4` | `0.580` | `-2.40` | `-17.73` |
| `ace_flow_dash_start` | `dash_start.wav` | `T1_03_dash_chain.mp4` | `0.600` | `-2.40` | `-27.57` |
| `ace_flow_dash_stop` | `dash_stop.wav` | `T1_03_dash_chain.mp4` | `0.550` | `-2.40` | `-24.19` |
| `ace_flow_dash_throw` | `dash_throw.wav` | `T2_04_throws_ground.mp4` | `0.700` | `-2.40` | `-17.20` |
| `ace_flow_defeat` | `defeat.wav` | `T3_06_match_flow.mp4` | `0.800` | `-2.40` | `-17.81` |
| `ace_flow_diagonal_heavy` | `diagonal_heavy.wav` | `T3_04_air_heavies_dive.mp4` | `0.600` | `-2.40` | `-17.38` |
| `ace_flow_diagonal_light` | `diagonal_light.wav` | `T3_03_air_lights_chase.mp4` | `1.100` | `-2.40` | `-16.97` |
| `ace_flow_dive` | `dive.wav` | `T3_04_air_heavies_dive.mp4` | `0.760` | `-2.40` | `-16.72` |
| `ace_flow_dodge` | `flow_dodge.wav` | `T1_02_walkback_turn_backstep_dodge.mp4` | `0.650` | `-2.40` | `-18.40` |
| `ace_flow_dodge_counter` | `dodge_counter.wav` | `T2_05_counters_taunt.mp4` | `0.700` | `-2.40` | `-17.40` |
| `ace_flow_down` | `flow_down.wav` | `T2_09_down_bounce_wake.mp4` | `0.600` | `-2.40` | `-19.38` |
| `ace_flow_flip_back` | `flip_back.wav` | `T3_02_jump_flips_chase.mp4` | `0.380` | `-2.40` | `-19.31` |
| `ace_flow_flip_forward` | `flip_forward.wav` | `T3_02_jump_flips_chase.mp4` | `0.340` | `-2.40` | `-16.88` |
| `ace_flow_getup` | `getup.wav` | `T2_09b_wake_getup.mp4` | `0.900` | `-2.40` | `-16.88` |
| `ace_flow_grabbed` | `grabbed.wav` | `T2_07_grabbed_captures.mp4` | `1.000` | `-2.40` | `-15.42` |
| `ace_flow_guard` | `flow_guard.wav` | `T1_07_guard_pack.mp4` | `0.600` | `-2.40` | `-19.51` |
| `ace_flow_guard_counter` | `guard_counter.wav` | `T1_07_guard_pack.mp4` | `0.800` | `-2.40` | `-17.78` |
| `ace_flow_guardbreak` | `guardbreak.wav` | `T1_07_guard_pack.mp4` | `1.350` | `-2.40` | `-16.31` |
| `ace_flow_heavy` | `heavy.wav` | `T1_05_heavy_launcher_spin_axe.mp4` | `0.750` | `-2.40` | `-17.13` |
| `ace_flow_heavy2` | `heavy2.wav` | `T1_06_heavy2_heavy3_dash_heavy_tackle.mp4` | `0.560` | `-2.40` | `-22.13` |
| `ace_flow_heavy3` | `heavy3.wav` | `T1_06_heavy2_heavy3_dash_heavy_tackle.mp4` | `0.740` | `-2.40` | `-16.75` |
| `ace_flow_hit` | `hit.wav` | `T1_08_hit_stun_burst.mp4` | `0.800` | `-2.40` | `-19.65` |
| `ace_flow_hit_air` | `hit_air.wav` | `T3_05_air_hurt_launch_throw.mp4` | `0.560` | `-2.40` | `-19.46` |
| `ace_flow_hit_crouch` | `hit_crouch.wav` | `T1_09b_crouch_turn_hit.mp4` | `1.080` | `-2.40` | `-17.75` |
| `ace_flow_hit_high` | `hit_high.wav` | `T1_08_hit_stun_burst.mp4` | `0.700` | `-2.40` | `-20.72` |
| `ace_flow_hit_mid` | `hit_mid.wav` | `T1_08_hit_stun_burst.mp4` | `0.800` | `-2.40` | `-19.65` |
| `ace_flow_idle` | `idle.wav` | `T1_01_idle_walk_run.mp4` | `1.400` | `-2.40` | `-18.01` |
| `ace_flow_intro` | `intro.wav` | `T3_06_match_flow.mp4` | `0.950` | `-2.40` | `-17.79` |
| `ace_flow_jump` | `flow_jump.wav` | `T3_01_jump_basic.mp4` | `0.500` | `-2.40` | `-13.83` |
| `ace_flow_ko` | `ko.wav` | `T2_09_down_bounce_wake.mp4` | `0.700` | `-2.40` | `-17.02` |
| `ace_flow_land` | `flow_land.wav` | `T3_01_jump_basic.mp4` | `0.650` | `-2.40` | `-17.64` |
| `ace_flow_launch_fall` | `launch_fall.wav` | `T3_05_air_hurt_launch_throw.mp4` | `1.000` | `-2.40` | `-18.09` |
| `ace_flow_launch_rise` | `launch_rise.wav` | `T3_05_air_hurt_launch_throw.mp4` | `1.200` | `-2.40` | `-15.57` |
| `ace_flow_launcher` | `launcher.wav` | `T1_05_heavy_launcher_spin_axe.mp4` | `0.700` | `-2.40` | `-19.30` |
| `ace_flow_light1` | `light1.wav` | `T1_04_light1_to_light5.mp4` | `0.750` | `-2.40` | `-19.67` |
| `ace_flow_light2` | `light2.wav` | `T1_04_light1_to_light5.mp4` | `0.900` | `-2.40` | `-19.61` |
| `ace_flow_light3` | `light3.wav` | `T1_04_light1_to_light5.mp4` | `0.750` | `-2.40` | `-20.90` |
| `ace_flow_light4` | `light4.wav` | `T1_04_light1_to_light5.mp4` | `0.900` | `-2.40` | `-20.20` |
| `ace_flow_light5` | `light5.wav` | `T1_04_light1_to_light5.mp4` | `0.800` | `-2.40` | `-21.37` |
| `ace_flow_low_pulse` | `low_pulse.wav` | `T2_02_crouch_hit_low_pulse.mp4` | `1.250` | `-2.40` | `-19.35` |
| `ace_flow_motion_214` | `motion_214.wav` | `T4_03_motion_236_623_214.mp4` | `1.150` | `-2.40` | `-14.67` |
| `ace_flow_motion_22` | `motion_22.wav` | `T4_04_motion_22_41236.mp4` | `1.800` | `-2.40` | `-17.29` |
| `ace_flow_motion_236` | `motion_236.wav` | `T4_03_motion_236_623_214.mp4` | `1.250` | `-2.40` | `-15.94` |
| `ace_flow_motion_41236` | `motion_41236.wav` | `T4_04_motion_22_41236.mp4` | `1.460` | `-2.40` | `-27.27` |
| `ace_flow_motion_623` | `motion_623.wav` | `T4_03_motion_236_623_214.mp4` | `1.100` | `-2.40` | `-16.45` |
| `ace_flow_pulse` | `pulse.wav` | `T4_01_ranged_ground.mp4` | `1.150` | `-2.40` | `-17.62` |
| `ace_flow_ranged_back` | `ranged_back.wav` | `T4_01_ranged_ground.mp4` | `0.700` | `-2.40` | `-18.62` |
| `ace_flow_ranged_forward` | `ranged_forward.wav` | `T4_01_ranged_ground.mp4` | `0.700` | `-2.40` | `-18.10` |
| `ace_flow_roll_back` | `roll_back.wav` | `T2_10b_wakes_rolls.mp4` | `0.820` | `-2.40` | `-16.42` |
| `ace_flow_roll_forward` | `roll_forward.wav` | `T2_10b_wakes_rolls.mp4` | `1.170` | `-2.40` | `-22.02` |
| `ace_flow_run` | `run.wav` | `T1_01_idle_walk_run.mp4` | `1.280` | `-2.40` | `-23.59` |
| `ace_flow_slide` | `slide.wav` | `T2_01_crouch_attacks.mp4` | `0.960` | `-2.40` | `-17.36` |
| `ace_flow_special` | `special.wav` | `T4_05_v2_special_lv1.mp4` | `1.910` | `-2.40` | `-16.10` |
| `ace_flow_special2` | `special2.wav` | `T4_06_v2_special2_lv2.mp4` | `3.150` | `-2.40` | `-23.30` |
| `ace_flow_special3` | `special3.wav` | `T4_07_special3_lv3.mp4` | `4.400` | `-2.40` | `-17.58` |
| `ace_flow_spin_heavy` | `spin_heavy.wav` | `T1_05_heavy_launcher_spin_axe.mp4` | `0.900` | `-2.40` | `-16.79` |
| `ace_flow_stun` | `stun.wav` | `T1_08_hit_stun_burst.mp4` | `1.100` | `-2.40` | `-11.74` |
| `ace_flow_sweep` | `sweep.wav` | `T2_01_crouch_attacks.mp4` | `0.560` | `-2.40` | `-16.29` |
| `ace_flow_tackle` | `tackle.wav` | `T1_06_heavy2_heavy3_dash_heavy_tackle.mp4` | `0.960` | `-2.40` | `-16.06` |
| `ace_flow_takeoff` | `takeoff.wav` | `T3_01_jump_basic.mp4` | `0.400` | `-2.40` | `-18.25` |
| `ace_flow_taunt` | `taunt.wav` | `T2_05_counters_taunt.mp4` | `1.450` | `-2.40` | `-21.36` |
| `ace_flow_throw_back` | `throw_back.wav` | `T2_04b_throws_solo.mp4` | `2.450` | `-2.40` | `-19.23` |
| `ace_flow_throw_forward` | `throw_forward.wav` | `T2_04b_throws_solo.mp4` | `1.400` | `-2.40` | `-22.16` |
| `ace_flow_throw_tech` | `throw_tech.wav` | `T2_04_throws_ground.mp4` | `0.600` | `-2.40` | `-17.70` |
| `ace_flow_thrown_air` | `thrown_air.wav` | `T2_08b_thrown_victims.mp4` | `1.240` | `-2.40` | `-16.66` |
| `ace_flow_thrown_back` | `thrown_back.wav` | `T2_08b_thrown_victims.mp4` | `1.200` | `-2.40` | `-19.97` |
| `ace_flow_thrown_dash` | `thrown_dash.wav` | `T2_08b_thrown_victims.mp4` | `1.260` | `-2.40` | `-17.16` |
| `ace_flow_thrown_forward` | `thrown_forward.wav` | `T2_08b_thrown_victims.mp4` | `1.240` | `-2.40` | `-22.66` |
| `ace_flow_timeout` | `timeout.wav` | `T3_06_match_flow.mp4` | `0.800` | `-2.40` | `-18.62` |
| `ace_flow_turn` | `turn.wav` | `T1_02_walkback_turn_backstep_dodge.mp4` | `0.700` | `-2.40` | `-24.65` |
| `ace_flow_vertical_heavy` | `vertical_heavy.wav` | `T3_04b_air_chops_dry.mp4` | `0.180` | `-2.40` | `-27.62` |
| `ace_flow_vertical_jump` | `vertical_jump.wav` | `T3_01_jump_basic.mp4` | `1.620` | `-2.40` | `-15.76` |
| `ace_flow_vertical_light` | `vertical_light.wav` | `T3_03_air_lights_chase.mp4` | `0.500` | `-2.40` | `-17.83` |
| `ace_flow_victory` | `victory.wav` | `T3_06_match_flow.mp4` | `1.100` | `-2.40` | `-15.94` |
| `ace_flow_wake` | `wake.wav` | `T2_09b_wake_getup.mp4` | `0.900` | `-2.40` | `-16.88` |
| `ace_flow_wake_low` | `wake_low.wav` | `T2_10b_wakes_rolls.mp4` | `0.690` | `-2.40` | `-16.26` |
| `ace_flow_wake_mid` | `wake_mid.wav` | `T2_10b_wakes_rolls.mp4` | `0.580` | `-2.40` | `-18.75` |
| `ace_flow_walk` | `walk.wav` | `T1_01_idle_walk_run.mp4` | `1.650` | `-2.40` | `-25.87` |
| `ace_flow_walk_back` | `walk_back.wav` | `T1_02_walkback_turn_backstep_dodge.mp4` | `1.300` | `-2.40` | `-30.32` |
| `ace_flow_walk_forward` | `walk_forward.wav` | `T1_01_idle_walk_run.mp4` | `1.650` | `-2.40` | `-25.87` |
| `ace_flow_win` | `win.wav` | `T3_06_match_flow.mp4` | `1.100` | `-2.40` | `-15.94` |
