# 杰克奥特曼声音卡（Track 2 Flow 装机）

截至 2026-12-04 Track 2 装机，杰克奥特曼保留既有 **104 条**角色语音/特效/接触音效（含 `jack_voice_*` 9 槽语音与光束/手镯投影循环音效），并新增 **88 条** Google Flow 带声视频提取原创动作音效（`jack_flow_*`，`source_kind=original`），全角色登记音频共 **192 条**。全部记录保持 `listening_reviewed=false`（未经人耳听审；逻辑与文件校验通过不代表听感通过，`root_delegated_by_user`，无录屏）。

## 1. 新增 Flow 带声动作音效（88 条，`original`）

- 统一采样格式：`48000 Hz`、单声道、16-bit PCM WAV；安装位置 `assets/audio/characters/ultraman-jack/<stem>.wav`（其中与旧有 `jack_burst`/`jack_dodge`/`jack_land` 同名冲突的 3 条落为 `flow_burst.wav`、`flow_dodge.wav`、`flow_land.wav`，不覆盖既有引用校验哈希）。
- 实测范围：时长 `1.550s`–`5.035s`；RMS `-32.90` 至 `-15.43 dBFS`；真峰值 `-2.40` 至 `-2.40 dBFS`（全数满足 `<= -1.8 dBFS`）。
- 台账字段：在 [sources.json](../../audio/sources.json) 逐条登记原 WAV 路径与 SHA-256、FFmpeg 波形相关唯一溯源之源视频 `video_source` 与 `video_sha256`、`runtime_status="installed"`、`listening_reviewed=false`、`metadata_reviewed=true`。

## 2. 运行时接线（[runtime.json](../../audio/runtime.json) / [state_events.json](../../audio/state_events.json)）

- `voices.ultraman-jack`：保留原有 `jack_voice_*_v2` 9 槽位（`light` 与 `attack` 共用 `jack_voice_light_v2`）。
- `footsteps.ultraman-jack`：`walk_forward` 为 `cycle_ticks=48`、`contacts=[0, 24]` 播放 `jack_flow_walk_forward`；`walk_back` 为 `cycle_ticks=40`、`contacts=[0, 20]` 播放 `jack_flow_walk_back`。
- `frame_sounds.ultraman-jack`：覆盖全部 **51 招** + `capture_enclosed` + `dash` + 4 档受击共 **57 键**，对应 `jack_flow_*` 并叠加 `heavy` / `taunt` / `hit_*` 语音。
- `state_events.ultraman-jack`：覆盖全部 **70 个状态键**（含 `ko`/`getup`/`win`/`walk*` 与空中受身/弹地）。

<details>
<summary>88 条新增 jack_flow_* WAV 明细</summary>

| ID | 路径 | 时长 | RMS (dBFS) | 峰值 (dBFS) | 源视频 (`video_source`) |
| --- | --- | --- | --- | --- | --- |
| `jack_flow_air_crush` | `res://assets/audio/characters/ultraman-jack/air_crush.wav` | `5.0347s` | `-20.53` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/air_crush_reroll1-cand-2.mp4` |
| `jack_flow_air_pulse` | `res://assets/audio/characters/ultraman-jack/air_pulse.wav` | `5.0347s` | `-23.7` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/air_pulse_reroll1-cand-2.mp4` |
| `jack_flow_air_tech` | `res://assets/audio/characters/ultraman-jack/air_tech.wav` | `5.0347s` | `-19.13` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/air_tech_reroll1-cand-2.mp4` |
| `jack_flow_air_throw` | `res://assets/audio/characters/ultraman-jack/air_throw.wav` | `5.0347s` | `-19.7` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/air_throw_reroll1-cand-1.mp4` |
| `jack_flow_axe_kick` | `res://assets/audio/characters/ultraman-jack/axe_kick.wav` | `5.0347s` | `-24.43` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/axe_kick/cand-1.mp4` |
| `jack_flow_back_counter` | `res://assets/audio/characters/ultraman-jack/back_counter.wav` | `5.0347s` | `-22.49` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/back_counter/cand-1.mp4` |
| `jack_flow_backstep` | `res://assets/audio/characters/ultraman-jack/backstep.wav` | `5.0347s` | `-24.33` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/backstep/cand-2.mp4` |
| `jack_flow_burst` | `res://assets/audio/characters/ultraman-jack/flow_burst.wav` | `5.0347s` | `-20.29` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/burst/cand-1.mp4` |
| `jack_flow_capture_pack` | `res://assets/audio/characters/ultraman-jack/capture_pack.wav` | `5.0347s` | `-21.12` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/capture_pack/cand-1.mp4` |
| `jack_flow_charge_pack` | `res://assets/audio/characters/ultraman-jack/charge_pack.wav` | `5.0347s` | `-15.43` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/charge_pack/cand-1.mp4` |
| `jack_flow_chase_air` | `res://assets/audio/characters/ultraman-jack/chase_air.wav` | `5.0347s` | `-17.06` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/chase_air_reroll1-cand-1.mp4` |
| `jack_flow_chase_end` | `res://assets/audio/characters/ultraman-jack/chase_end.wav` | `5.0347s` | `-22.6` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/chase_end_reroll1-cand-1.mp4` |
| `jack_flow_chase_light1` | `res://assets/audio/characters/ultraman-jack/chase_light1.wav` | `1.55s` | `-22.35` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/chase_pack_omni.mp4` |
| `jack_flow_chase_light2` | `res://assets/audio/characters/ultraman-jack/chase_light2.wav` | `1.75s` | `-17.47` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/chase_pack_omni.mp4` |
| `jack_flow_crouch_guard_pack` | `res://assets/audio/characters/ultraman-jack/crouch_guard_pack.wav` | `5.0347s` | `-23.69` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/crouch_guard_pack/cand-1.mp4` |
| `jack_flow_crouch_light` | `res://assets/audio/characters/ultraman-jack/crouch_light.wav` | `5.0347s` | `-26.36` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/crouch_light/cand-1.mp4` |
| `jack_flow_crouch_light2` | `res://assets/audio/characters/ultraman-jack/crouch_light2.wav` | `5.0347s` | `-25.34` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/crouch_light2/cand-1.mp4` |
| `jack_flow_crouch_pack` | `res://assets/audio/characters/ultraman-jack/crouch_pack.wav` | `5.0347s` | `-22.24` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/crouch_pack/cand-1.mp4` |
| `jack_flow_crouch_turn` | `res://assets/audio/characters/ultraman-jack/crouch_turn.wav` | `5.0347s` | `-32.9` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/crouch_turn_omni.mp4` |
| `jack_flow_crush` | `res://assets/audio/characters/ultraman-jack/crush.wav` | `5.0347s` | `-19.85` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/crush/cand-1.mp4` |
| `jack_flow_dash_heavy` | `res://assets/audio/characters/ultraman-jack/dash_heavy.wav` | `5.0347s` | `-20.79` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/dash_heavy/cand-1.mp4` |
| `jack_flow_dash_light` | `res://assets/audio/characters/ultraman-jack/dash_light.wav` | `5.0347s` | `-21.41` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/dash_light/cand-2.mp4` |
| `jack_flow_dash_pack` | `res://assets/audio/characters/ultraman-jack/dash_pack.wav` | `5.0347s` | `-21.17` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/dash_pack/cand-2.mp4` |
| `jack_flow_dash_throw` | `res://assets/audio/characters/ultraman-jack/dash_throw.wav` | `5.0347s` | `-24.67` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/dash_throw/cand-2.mp4` |
| `jack_flow_defeat` | `res://assets/audio/characters/ultraman-jack/defeat.wav` | `5.0347s` | `-18.78` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/defeat/cand-1.mp4` |
| `jack_flow_diagonal_heavy` | `res://assets/audio/characters/ultraman-jack/diagonal_heavy.wav` | `5.0347s` | `-20.8` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/diagonal_heavy_v2_omni.mp4` |
| `jack_flow_diagonal_light` | `res://assets/audio/characters/ultraman-jack/diagonal_light.wav` | `5.0347s` | `-27.73` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/diagonal_light_v2_omni.mp4` |
| `jack_flow_dive` | `res://assets/audio/characters/ultraman-jack/dive.wav` | `5.0347s` | `-21.95` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/dive_v2_omni.mp4` |
| `jack_flow_dodge` | `res://assets/audio/characters/ultraman-jack/flow_dodge.wav` | `5.0347s` | `-24.31` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/dodge/cand-1.mp4` |
| `jack_flow_dodge_counter` | `res://assets/audio/characters/ultraman-jack/dodge_counter.wav` | `5.0347s` | `-21.68` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/dodge_counter/cand-1.mp4` |
| `jack_flow_flip_back` | `res://assets/audio/characters/ultraman-jack/flip_back.wav` | `5.0347s` | `-21.59` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/flip_back_reroll2-cand-1.mp4` |
| `jack_flow_flip_forward` | `res://assets/audio/characters/ultraman-jack/flip_forward.wav` | `5.0347s` | `-21.28` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/flip_forward/reroll1-1.mp4` |
| `jack_flow_guard_counter` | `res://assets/audio/characters/ultraman-jack/guard_counter.wav` | `5.0347s` | `-20.59` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/guard_counter/cand-2.mp4` |
| `jack_flow_guard_pack` | `res://assets/audio/characters/ultraman-jack/guard_pack.wav` | `5.0347s` | `-21.72` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/guard_pack/cand-1.mp4` |
| `jack_flow_guardbreak` | `res://assets/audio/characters/ultraman-jack/guardbreak.wav` | `5.0347s` | `-20.92` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/guardbreak/cand-2.mp4` |
| `jack_flow_heavy` | `res://assets/audio/characters/ultraman-jack/heavy.wav` | `5.0347s` | `-20.74` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/heavy/cand-1.mp4` |
| `jack_flow_heavy2` | `res://assets/audio/characters/ultraman-jack/heavy2.wav` | `5.0347s` | `-23.17` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/heavy2/reroll1-1.mp4` |
| `jack_flow_heavy3` | `res://assets/audio/characters/ultraman-jack/heavy3.wav` | `5.0347s` | `-24.77` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/heavy3/cand-1.mp4` |
| `jack_flow_hit_air` | `res://assets/audio/characters/ultraman-jack/hit_air.wav` | `5.0347s` | `-20.24` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/hit_air/reroll2-1.mp4` |
| `jack_flow_hit_crouch` | `res://assets/audio/characters/ultraman-jack/hit_crouch.wav` | `5.0347s` | `-23.62` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/hit_crouch/cand-2.mp4` |
| `jack_flow_hit_high` | `res://assets/audio/characters/ultraman-jack/hit_high.wav` | `5.0347s` | `-22.1` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/hit_high/cand-2.mp4` |
| `jack_flow_hit_mid` | `res://assets/audio/characters/ultraman-jack/hit_mid.wav` | `5.0347s` | `-25.06` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/hit_mid/cand-2.mp4` |
| `jack_flow_idle` | `res://assets/audio/characters/ultraman-jack/idle.wav` | `5.0347s` | `-20.06` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/idle/cand-1.mp4` |
| `jack_flow_intro` | `res://assets/audio/characters/ultraman-jack/intro.wav` | `5.0347s` | `-21.49` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/intro/cand-2.mp4` |
| `jack_flow_jump_pack` | `res://assets/audio/characters/ultraman-jack/jump_pack.wav` | `5.0347s` | `-19.3` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/jump_pack_reroll2-cand-1.mp4` |
| `jack_flow_land` | `res://assets/audio/characters/ultraman-jack/flow_land.wav` | `5.0347s` | `-19.91` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/jump_pack/cand-2.mp4` |
| `jack_flow_launcher` | `res://assets/audio/characters/ultraman-jack/launcher.wav` | `5.0347s` | `-23.51` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/launcher/cand-1.mp4` |
| `jack_flow_light1` | `res://assets/audio/characters/ultraman-jack/light1.wav` | `5.0347s` | `-21.17` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/light1/cand-1.mp4` |
| `jack_flow_light2` | `res://assets/audio/characters/ultraman-jack/light2.wav` | `5.0347s` | `-20.66` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/light2/cand-2.mp4` |
| `jack_flow_light3` | `res://assets/audio/characters/ultraman-jack/light3.wav` | `5.0347s` | `-22.92` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/light3/cand-1.mp4` |
| `jack_flow_light4` | `res://assets/audio/characters/ultraman-jack/light4.wav` | `5.0347s` | `-22.51` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/light4/cand-1.mp4` |
| `jack_flow_light5` | `res://assets/audio/characters/ultraman-jack/light5.wav` | `5.0347s` | `-25.01` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/light5/cand-1.mp4` |
| `jack_flow_low_pulse` | `res://assets/audio/characters/ultraman-jack/low_pulse.wav` | `5.0347s` | `-20.56` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/low_pulse/cand-2.mp4` |
| `jack_flow_motion_214` | `res://assets/audio/characters/ultraman-jack/motion_214.wav` | `5.0347s` | `-25.85` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/motion_214/cand-2.mp4` |
| `jack_flow_motion_22` | `res://assets/audio/characters/ultraman-jack/motion_22.wav` | `5.0347s` | `-21.15` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/motion_22/cand-2.mp4` |
| `jack_flow_motion_236` | `res://assets/audio/characters/ultraman-jack/motion_236.wav` | `5.0347s` | `-22.11` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/motion_236/cand-1.mp4` |
| `jack_flow_motion_41236` | `res://assets/audio/characters/ultraman-jack/motion_41236.wav` | `5.0347s` | `-20.61` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/motion_41236/cand-1.mp4` |
| `jack_flow_motion_623` | `res://assets/audio/characters/ultraman-jack/motion_623.wav` | `5.0347s` | `-21.02` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/motion_623/cand-1.mp4` |
| `jack_flow_pulse` | `res://assets/audio/characters/ultraman-jack/pulse.wav` | `5.0347s` | `-22.1` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/pulse/cand-2.mp4` |
| `jack_flow_ranged_back` | `res://assets/audio/characters/ultraman-jack/ranged_back.wav` | `5.0347s` | `-21.76` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/ranged_back/cand-1.mp4` |
| `jack_flow_ranged_forward` | `res://assets/audio/characters/ultraman-jack/ranged_forward.wav` | `5.0347s` | `-24.66` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/ranged_forward/cand-2.mp4` |
| `jack_flow_roll_back` | `res://assets/audio/characters/ultraman-jack/roll_back.wav` | `5.0347s` | `-27.02` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/roll_back/cand-1.mp4` |
| `jack_flow_roll_forward` | `res://assets/audio/characters/ultraman-jack/roll_forward.wav` | `5.0347s` | `-21.65` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/roll_forward/cand-2.mp4` |
| `jack_flow_run` | `res://assets/audio/characters/ultraman-jack/run.wav` | `5.0347s` | `-25.97` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/run/cand-1.mp4` |
| `jack_flow_slide` | `res://assets/audio/characters/ultraman-jack/slide.wav` | `5.0347s` | `-21.08` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/slide/cand-1.mp4` |
| `jack_flow_special` | `res://assets/audio/characters/ultraman-jack/special.wav` | `5.0347s` | `-21.36` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/special/cand-2.mp4` |
| `jack_flow_special2` | `res://assets/audio/characters/ultraman-jack/special2.wav` | `5.0347s` | `-20.01` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/special2/cand-1.mp4` |
| `jack_flow_special3` | `res://assets/audio/characters/ultraman-jack/special3.wav` | `5.0347s` | `-22.5` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/special3/cand-2.mp4` |
| `jack_flow_spin_heavy` | `res://assets/audio/characters/ultraman-jack/spin_heavy.wav` | `5.0347s` | `-21.65` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/spin_heavy/cand-2.mp4` |
| `jack_flow_stun` | `res://assets/audio/characters/ultraman-jack/stun.wav` | `5.0347s` | `-17.13` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/stun/cand-1.mp4` |
| `jack_flow_sweep` | `res://assets/audio/characters/ultraman-jack/sweep.wav` | `5.0347s` | `-26.21` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/sweep/cand-1.mp4` |
| `jack_flow_tackle` | `res://assets/audio/characters/ultraman-jack/tackle.wav` | `5.0347s` | `-24.09` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/tackle/cand-2.mp4` |
| `jack_flow_takeoff` | `res://assets/audio/characters/ultraman-jack/takeoff.wav` | `5.0347s` | `-21.08` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/vertical_jump/cand-1.mp4` |
| `jack_flow_taunt` | `res://assets/audio/characters/ultraman-jack/taunt.wav` | `5.0347s` | `-20.92` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/taunt/cand-1.mp4` |
| `jack_flow_throw_back` | `res://assets/audio/characters/ultraman-jack/throw_back.wav` | `5.0347s` | `-21.87` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/throw_back/cand-1.mp4` |
| `jack_flow_throw_forward` | `res://assets/audio/characters/ultraman-jack/throw_forward.wav` | `5.0347s` | `-27.54` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/throw_forward/cand-1.mp4` |
| `jack_flow_throw_tech` | `res://assets/audio/characters/ultraman-jack/throw_tech.wav` | `5.0347s` | `-20.11` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/throw_tech/cand-1.mp4` |
| `jack_flow_thrown_pack` | `res://assets/audio/characters/ultraman-jack/thrown_pack.wav` | `5.0347s` | `-18.58` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/thrown_pack/reroll1-2.mp4` |
| `jack_flow_timeout` | `res://assets/audio/characters/ultraman-jack/timeout.wav` | `5.0347s` | `-18.81` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/timeout/cand-2.mp4` |
| `jack_flow_turn` | `res://assets/audio/characters/ultraman-jack/turn.wav` | `5.0347s` | `-26.24` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/turn/reroll1-2.mp4` |
| `jack_flow_vertical_heavy` | `res://assets/audio/characters/ultraman-jack/vertical_heavy.wav` | `5.0347s` | `-23.63` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/vertical_heavy_omni.mp4` |
| `jack_flow_vertical_jump` | `res://assets/audio/characters/ultraman-jack/vertical_jump.wav` | `5.0347s` | `-19.47` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/vertical_jump_reroll2-cand-2.mp4` |
| `jack_flow_vertical_light` | `res://assets/audio/characters/ultraman-jack/vertical_light.wav` | `5.0347s` | `-21.97` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/vertical_light_reroll1-cand-1.mp4` |
| `jack_flow_victory` | `res://assets/audio/characters/ultraman-jack/victory.wav` | `5.0347s` | `-22.14` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/victory/cand-1.mp4` |
| `jack_flow_wake_low` | `res://assets/audio/characters/ultraman-jack/wake_low.wav` | `5.0347s` | `-23.37` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/wake_low/reroll1-1.mp4` |
| `jack_flow_wake_mid` | `res://assets/audio/characters/ultraman-jack/wake_mid.wav` | `5.0347s` | `-19.6` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/wake_mid/reroll1-2.mp4` |
| `jack_flow_walk_back` | `res://assets/audio/characters/ultraman-jack/walk_back.wav` | `5.0347s` | `-31.22` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/walk_back/cand-1.mp4` |
| `jack_flow_walk_forward` | `res://assets/audio/characters/ultraman-jack/walk_forward.wav` | `5.0347s` | `-32.08` | `-2.4` | `art/fighters/ultraman-jack/flow-20261125/clips/walk_forward/cand-1.mp4` |

</details>

## 3. 待完成与验收边界

- `listening_reviewed` 保持 `false`；全部语音与动作音效听感尚未经过人耳听审；无录屏。
