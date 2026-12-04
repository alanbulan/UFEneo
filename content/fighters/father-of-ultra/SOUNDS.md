# 奥特之父声音卡（Track 2 Flow 装机）

截至 2026-12-04 Track 2 装机，奥特之父共有 **94 条**角色登记音频：保留 **9 条**历史战吼候选语音（`source_kind=episode`，`reprint=true`，对应 `voices` 10 个槽位，其中 `light` 复用 `attack`）、新增 **85 条** Google Flow 带声视频提取原创动作音效（`father_flow_*`，`source_kind=original`）。全部记录均保持 `listening_reviewed=false`（未经人耳听审；逻辑与文件校验通过不代表听感通过，`root_delegated_by_user`，无录屏）。

## 1. 保留历史候选语音（9 条，未改动文件与波形）

| 事件槽 | 运行 ID | 来源 / 合集内时间码 | 听审状态 |
| --- | --- | --- | --- |
| 登场 `intro` | `father_voice_intro_20261110` | Bilibili BV1SNEc6YEy7 / 00:00:00.228–00:00:01.340 | `listening_reviewed=false` |
| 攻击 `attack` / `light` | `father_voice_attack_20261110` | Bilibili BV1SNEc6YEy7 / 00:00:02.128–00:00:03.212 | `listening_reviewed=false` |
| 必杀 `super` | `father_voice_special_20261110` | Bilibili BV1SNEc6YEy7 / 00:00:04.200–00:00:05.680 | `listening_reviewed=false` |
| 受击 `hit` | `father_voice_hit_20261110` | Bilibili BV1SNEc6YEy7 / 00:00:03.446–00:00:04.020 | `listening_reviewed=false` |
| 胜利 `victory` | `father_voice_win_20261110` | Bilibili BV1SNEc6YEy7 / 00:00:06.121–00:00:07.760 | `listening_reviewed=false` |
| 倒地 `down` | `father_voice_down_20261111` | Bilibili BV1GfV5zjE14 / 00:00:03.840–00:00:04.420 | `listening_reviewed=false` |
| 挑衅 `taunt` | `father_voice_taunt_20261111` | Bilibili BV1GfV5zjE14 / 00:00:00.980–00:00:01.920 | `listening_reviewed=false` |
| 重击 `heavy` | `father_voice_heavy_20261111` | Bilibili BV1GfV5zjE14 / 00:00:06.520–00:00:09.020 | `listening_reviewed=false` |
| 超时 `timeout` | `father_voice_timeout_20261111` | Bilibili BV1GfV5zjE14 / 00:00:13.940–00:00:16.440 | `listening_reviewed=false` |

- 两源均登记 `source_kind=episode`、`reprint=true`，合集位置未逐集定位，未作人耳声纹确认。

## 2. 新增 Flow 带声动作音效（85 条，`original`）

- 统一采样格式：`48000 Hz`、单声道、16-bit PCM WAV；安装位置 `assets/audio/characters/father-of-ultra/<stem>.wav`。
- 实测范围：时长 `5.035s`–`5.035s`；RMS `-30.75` 至 `-15.70 dBFS`；真峰值 `-2.40` 至 `-2.40 dBFS`（全数满足 `<= -1.8 dBFS`）。
- 台账字段：在 [sources.json](../../audio/sources.json) 逐条登记原 WAV 路径与 SHA-256、源视频 `video_source` 与 `video_sha256`、`runtime_status="installed"`、`listening_reviewed=false`、`metadata_reviewed=true`。

## 3. 运行时接线（[runtime.json](../../audio/runtime.json) / [state_events.json](../../audio/state_events.json)）

- `voices.father-of-ultra`：10 槽映射 9 条 `father_voice_*`（`attack` 与 `light` 共用 `father_voice_attack_20261110`）。
- `footsteps.father-of-ultra`：`walk_forward` 为 `cycle_ticks=72`、`contacts=[0, 36]` 播放 `father_flow_walk_forward`；`walk_back` 为 `cycle_ticks=64`、`contacts=[0, 32]` 播放 `father_flow_walk_back`。
- `state_events.father-of-ultra`：共 `70` 个状态键；`walk`、`walk_forward`、`walk_back` 留空由脚步调度器驱动，`bounce/down/defeat/ko/intro/victory/win/timeout/stun/launch_rise` 并联对应 `father_flow_*` 与既有 `father_voice_*`。
- `frame_sounds.father-of-ultra`：覆盖全部 `52` 招起手帧 `0`（`chase_light1/2` 复用 `father_flow_chase_pack`，`heavy`/`taunt` 并联保留 `father_voice_heavy_20261111` / `father_voice_taunt_20261111`）、`dash` sprite `1/3`（`father_flow_dash_pack`）、`hit_*` sprite `0`（`father_voice_hit_20261110`）与 `capture_enclosed`。

<details>
<summary>85 条新增 Flow 音效清单（点击展开）</summary>

| 运行 ID | 运行路径 | 时长 | RMS (dBFS) | 峰值 (dBFS) | 源视频 |
| --- | --- | ---: | ---: | ---: | --- |
| `father_flow_air_crush` | `res://assets/audio/characters/father-of-ultra/air_crush.wav` | `5.0347s` | `-20.39` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/air_crush_v3.mp4` |
| `father_flow_air_pulse` | `res://assets/audio/characters/father-of-ultra/air_pulse.wav` | `5.0347s` | `-20.7` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/air_pulse.mp4` |
| `father_flow_air_special` | `res://assets/audio/characters/father-of-ultra/air_special.wav` | `5.0347s` | `-21.25` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/air_special.mp4` |
| `father_flow_air_tech` | `res://assets/audio/characters/father-of-ultra/air_tech.wav` | `5.0347s` | `-21.2` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/air_tech.mp4` |
| `father_flow_air_throw` | `res://assets/audio/characters/father-of-ultra/air_throw.wav` | `5.0347s` | `-22.38` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/air_throw.mp4` |
| `father_flow_axe_kick` | `res://assets/audio/characters/father-of-ultra/axe_kick.wav` | `5.0347s` | `-20.87` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/axe_kick-cand-1.mp4` |
| `father_flow_back_counter` | `res://assets/audio/characters/father-of-ultra/back_counter.wav` | `5.0347s` | `-21.62` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/back_counter.mp4` |
| `father_flow_backstep` | `res://assets/audio/characters/father-of-ultra/backstep.wav` | `5.0347s` | `-19.73` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/backstep_air44.mp4` |
| `father_flow_burst` | `res://assets/audio/characters/father-of-ultra/burst.wav` | `5.0347s` | `-19.53` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/burst.mp4` |
| `father_flow_capture_pack` | `res://assets/audio/characters/father-of-ultra/capture_pack.wav` | `5.0347s` | `-21.41` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/capture_pack.mp4` |
| `father_flow_charge_pack` | `res://assets/audio/characters/father-of-ultra/charge_pack.wav` | `5.0347s` | `-15.7` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/charge_pack.mp4` |
| `father_flow_chase_end` | `res://assets/audio/characters/father-of-ultra/chase_end.wav` | `5.0347s` | `-21.41` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/chase_end.mp4` |
| `father_flow_chase_pack` | `res://assets/audio/characters/father-of-ultra/chase_pack.wav` | `5.0347s` | `-23.81` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/chase_pack.mp4` |
| `father_flow_chase_takeoff` | `res://assets/audio/characters/father-of-ultra/chase_takeoff.wav` | `5.0347s` | `-19.57` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/chase_air.mp4` |
| `father_flow_crouch_guard_pack` | `res://assets/audio/characters/father-of-ultra/crouch_guard_pack.wav` | `5.0347s` | `-21.58` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/crouch_guard_pack_v2.mp4` |
| `father_flow_crouch_light` | `res://assets/audio/characters/father-of-ultra/crouch_light.wav` | `5.0347s` | `-20.8` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/crouch_light.mp4` |
| `father_flow_crouch_light2` | `res://assets/audio/characters/father-of-ultra/crouch_light2.wav` | `5.0347s` | `-26.89` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/crouch_light2.mp4` |
| `father_flow_crouch_pack` | `res://assets/audio/characters/father-of-ultra/crouch_pack.wav` | `5.0347s` | `-22.65` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/crouch_pack.mp4` |
| `father_flow_crouch_turn` | `res://assets/audio/characters/father-of-ultra/crouch_turn.wav` | `5.0347s` | `-21.14` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/crouch_turn_v2.mp4` |
| `father_flow_crush` | `res://assets/audio/characters/father-of-ultra/crush.wav` | `5.0347s` | `-19.83` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/crush-cand-1.mp4` |
| `father_flow_dash_heavy` | `res://assets/audio/characters/father-of-ultra/dash_heavy.wav` | `5.0347s` | `-20.26` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/dash_heavy.mp4` |
| `father_flow_dash_light` | `res://assets/audio/characters/father-of-ultra/dash_light.wav` | `5.0347s` | `-21.14` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/dash_light.mp4` |
| `father_flow_dash_pack` | `res://assets/audio/characters/father-of-ultra/dash_pack.wav` | `5.0347s` | `-21.91` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/dash_pack.mp4` |
| `father_flow_dash_throw` | `res://assets/audio/characters/father-of-ultra/dash_throw.wav` | `5.0347s` | `-25.32` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/dash_throw_air44.mp4` |
| `father_flow_defeat` | `res://assets/audio/characters/father-of-ultra/defeat.wav` | `5.0347s` | `-26.28` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/defeat_air20.mp4` |
| `father_flow_diagonal_heavy` | `res://assets/audio/characters/father-of-ultra/diagonal_heavy.wav` | `5.0347s` | `-20.9` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/diagonal_heavy_v2.mp4` |
| `father_flow_diagonal_light` | `res://assets/audio/characters/father-of-ultra/diagonal_light.wav` | `5.0347s` | `-20.9` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/diagonal_light.mp4` |
| `father_flow_dive` | `res://assets/audio/characters/father-of-ultra/dive.wav` | `5.0347s` | `-20.07` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/dive.mp4` |
| `father_flow_dodge` | `res://assets/audio/characters/father-of-ultra/dodge.wav` | `5.0347s` | `-25.96` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/dodge.mp4` |
| `father_flow_dodge_counter` | `res://assets/audio/characters/father-of-ultra/dodge_counter.wav` | `5.0347s` | `-20.85` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/dodge_counter.mp4` |
| `father_flow_down_bounce` | `res://assets/audio/characters/father-of-ultra/down_bounce.wav` | `5.0347s` | `-25.44` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/down_bounce_omni.mp4` |
| `father_flow_flip_back` | `res://assets/audio/characters/father-of-ultra/flip_back.wav` | `5.0347s` | `-21.39` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/flip_back.mp4` |
| `father_flow_flip_forward` | `res://assets/audio/characters/father-of-ultra/flip_forward.wav` | `5.0347s` | `-22.24` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/flip_forward.mp4` |
| `father_flow_guard_counter` | `res://assets/audio/characters/father-of-ultra/guard_counter.wav` | `5.0347s` | `-22.56` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/guard_counter.mp4` |
| `father_flow_guard_pack` | `res://assets/audio/characters/father-of-ultra/guard_pack.wav` | `5.0347s` | `-21.86` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/guard_pack.mp4` |
| `father_flow_guardbreak` | `res://assets/audio/characters/father-of-ultra/guardbreak.wav` | `5.0347s` | `-20.99` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/guardbreak.mp4` |
| `father_flow_heavy` | `res://assets/audio/characters/father-of-ultra/heavy.wav` | `5.0347s` | `-22.16` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/heavy-cand-1.mp4` |
| `father_flow_heavy2` | `res://assets/audio/characters/father-of-ultra/heavy2.wav` | `5.0347s` | `-22.73` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/heavy2-cand-2.mp4` |
| `father_flow_heavy3` | `res://assets/audio/characters/father-of-ultra/heavy3.wav` | `5.0347s` | `-21.61` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/heavy3-cand-1.mp4` |
| `father_flow_hit_crouch` | `res://assets/audio/characters/father-of-ultra/hit_crouch.wav` | `5.0347s` | `-26.86` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/hit_crouch_v2.mp4` |
| `father_flow_hit_high` | `res://assets/audio/characters/father-of-ultra/hit_high.wav` | `5.0347s` | `-27.47` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/hit_high_air44.mp4` |
| `father_flow_hit_mid` | `res://assets/audio/characters/father-of-ultra/hit_mid.wav` | `5.0347s` | `-23.95` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/hit_mid_air44.mp4` |
| `father_flow_idle` | `res://assets/audio/characters/father-of-ultra/idle.wav` | `5.0347s` | `-15.9` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/idle.mp4` |
| `father_flow_intro` | `res://assets/audio/characters/father-of-ultra/intro.wav` | `5.0347s` | `-25.73` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/intro_air44.mp4` |
| `father_flow_jump_pack` | `res://assets/audio/characters/father-of-ultra/jump_pack.wav` | `5.0347s` | `-20.76` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/jump_pack.mp4` |
| `father_flow_launcher` | `res://assets/audio/characters/father-of-ultra/launcher.wav` | `5.0347s` | `-20.17` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/launcher-cand-1.mp4` |
| `father_flow_light1` | `res://assets/audio/characters/father-of-ultra/light1.wav` | `5.0347s` | `-27.28` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/light1-cand-1.mp4` |
| `father_flow_light2` | `res://assets/audio/characters/father-of-ultra/light2.wav` | `5.0347s` | `-23.23` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/light2-cand-2.mp4` |
| `father_flow_light3` | `res://assets/audio/characters/father-of-ultra/light3.wav` | `5.0347s` | `-22.26` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/light3-cand-1.mp4` |
| `father_flow_light4` | `res://assets/audio/characters/father-of-ultra/light4.wav` | `5.0347s` | `-22.8` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/light4-cand-1.mp4` |
| `father_flow_light5` | `res://assets/audio/characters/father-of-ultra/light5.wav` | `5.0347s` | `-22.93` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/light5-cand-1.mp4` |
| `father_flow_low_pulse` | `res://assets/audio/characters/father-of-ultra/low_pulse.wav` | `5.0347s` | `-18.66` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/low_pulse-cand-1.mp4` |
| `father_flow_motion_214` | `res://assets/audio/characters/father-of-ultra/motion_214.wav` | `5.0347s` | `-20.86` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/motion_214.mp4` |
| `father_flow_motion_22` | `res://assets/audio/characters/father-of-ultra/motion_22.wav` | `5.0347s` | `-22.41` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/motion_22.mp4` |
| `father_flow_motion_236` | `res://assets/audio/characters/father-of-ultra/motion_236.wav` | `5.0347s` | `-24.3` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/motion_236.mp4` |
| `father_flow_motion_41236` | `res://assets/audio/characters/father-of-ultra/motion_41236.wav` | `5.0347s` | `-20.48` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/special.mp4` |
| `father_flow_motion_623` | `res://assets/audio/characters/father-of-ultra/motion_623.wav` | `5.0347s` | `-22.41` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/motion_623-cand-1.mp4` |
| `father_flow_pulse` | `res://assets/audio/characters/father-of-ultra/pulse.wav` | `5.0347s` | `-20.95` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/pulse-cand-1.mp4` |
| `father_flow_ranged_back` | `res://assets/audio/characters/father-of-ultra/ranged_back.wav` | `5.0347s` | `-22.04` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/ranged_back-cand-1.mp4` |
| `father_flow_ranged_forward` | `res://assets/audio/characters/father-of-ultra/ranged_forward.wav` | `5.0347s` | `-22.0` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/ranged_forward-cand-1.mp4` |
| `father_flow_roll_back` | `res://assets/audio/characters/father-of-ultra/roll_back.wav` | `5.0347s` | `-22.71` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/roll_back.mp4` |
| `father_flow_roll_forward` | `res://assets/audio/characters/father-of-ultra/roll_forward.wav` | `5.0347s` | `-20.65` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/roll_forward_air44.mp4` |
| `father_flow_run` | `res://assets/audio/characters/father-of-ultra/run.wav` | `5.0347s` | `-26.9` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/run.mp4` |
| `father_flow_slide` | `res://assets/audio/characters/father-of-ultra/slide.wav` | `5.0347s` | `-22.62` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/slide.mp4` |
| `father_flow_special` | `res://assets/audio/characters/father-of-ultra/special.wav` | `5.0347s` | `-26.46` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/motion_41236.mp4` |
| `father_flow_special2` | `res://assets/audio/characters/father-of-ultra/special2.wav` | `5.0347s` | `-17.61` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/special2.mp4` |
| `father_flow_special3` | `res://assets/audio/characters/father-of-ultra/special3.wav` | `5.0347s` | `-23.48` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/special3_omni.mp4` |
| `father_flow_spin_heavy` | `res://assets/audio/characters/father-of-ultra/spin_heavy.wav` | `5.0347s` | `-22.27` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/spin_heavy-cand-1.mp4` |
| `father_flow_stun` | `res://assets/audio/characters/father-of-ultra/stun.wav` | `5.0347s` | `-20.25` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/stun.mp4` |
| `father_flow_sweep` | `res://assets/audio/characters/father-of-ultra/sweep.wav` | `5.0347s` | `-21.47` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/sweep.mp4` |
| `father_flow_tackle` | `res://assets/audio/characters/father-of-ultra/tackle.wav` | `5.0347s` | `-21.33` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/tackle.mp4` |
| `father_flow_taunt` | `res://assets/audio/characters/father-of-ultra/taunt.wav` | `5.0347s` | `-25.49` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/taunt.mp4` |
| `father_flow_throw_back` | `res://assets/audio/characters/father-of-ultra/throw_back.wav` | `5.0347s` | `-22.48` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/throw_back.mp4` |
| `father_flow_throw_forward` | `res://assets/audio/characters/father-of-ultra/throw_forward.wav` | `5.0347s` | `-24.3` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/throw_forward.mp4` |
| `father_flow_throw_tech` | `res://assets/audio/characters/father-of-ultra/throw_tech.wav` | `5.0347s` | `-22.55` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/throw_tech_air44.mp4` |
| `father_flow_thrown_pack` | `res://assets/audio/characters/father-of-ultra/thrown_pack.wav` | `5.0347s` | `-18.13` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/thrown_pack.mp4` |
| `father_flow_timeout` | `res://assets/audio/characters/father-of-ultra/timeout.wav` | `5.0347s` | `-25.59` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/timeout_omni.mp4` |
| `father_flow_turn` | `res://assets/audio/characters/father-of-ultra/turn.wav` | `5.0347s` | `-27.07` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/turn.mp4` |
| `father_flow_vertical_heavy` | `res://assets/audio/characters/father-of-ultra/vertical_heavy.wav` | `5.0347s` | `-20.68` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/vertical_heavy.mp4` |
| `father_flow_vertical_light` | `res://assets/audio/characters/father-of-ultra/vertical_light.wav` | `5.0347s` | `-21.03` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/vertical_light.mp4` |
| `father_flow_victory` | `res://assets/audio/characters/father-of-ultra/victory.wav` | `5.0347s` | `-17.85` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/victory.mp4` |
| `father_flow_wake_low` | `res://assets/audio/characters/father-of-ultra/wake_low.wav` | `5.0347s` | `-30.75` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/wake_low_omni.mp4` |
| `father_flow_wake_mid` | `res://assets/audio/characters/father-of-ultra/wake_mid.wav` | `5.0347s` | `-25.25` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/wake_mid_omni.mp4` |
| `father_flow_walk_back` | `res://assets/audio/characters/father-of-ultra/walk_back.wav` | `5.0347s` | `-27.22` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/walk_back.mp4` |
| `father_flow_walk_forward` | `res://assets/audio/characters/father-of-ultra/walk_forward.wav` | `5.0347s` | `-24.53` | `-2.4` | `art/fighters/father-of-ultra/flow-20261125/clips/walk_forward.mp4` |

</details>

## 4. 待完成与验收边界

- `listening_reviewed` 保持 `false`；全部语音角色归属与动作音效听感尚未经过人耳听审；无录屏。
- 逻辑与资源门禁（`fx_audio.py`、`audio_manifest.py`、`phase3_fx_audio.gd`）只证明路径、格式、峰值、相位接线通过，不代表听感通过。
