# 赛文奥特曼声音卡

截至 2026-11-25 Track 2 装机，赛文共有 **119 条**登记音频：保留 **9 条**原剧转载候选语音（`source_kind=episode`）、保留 **22 条**旧专项合成拟音（`source_kind=original`，服务头镖/楔形/合掌/念力/集束/艾梅利姆既有事件）、新增 **88 条** Google Flow 带声视频提取原创动作音效（`seven_flow_*`，`source_kind=original`）。全部 `listening_reviewed` 均为 `false`（未经人耳听审；逻辑与文件校验通过不代表听感通过，`root_delegated_by_user`，无录屏）。

## 1. 保留原剧候选语音（9 条，未改动文件与波形）

| 触发槽 | 运行 ID | 集数与源视频位置 | 来源 URL | 时长 / 峰值 | 听审状态 |
| --- | --- | --- | --- | --- | --- |
| `intro` | `seven_voice_intro_v2` | 第 3 集 `1331.235s–1331.835s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=3` | `0.6s` / `-10.66 dBFS` | `listening_reviewed=false` |
| `victory` | `seven_voice_victory_v2` | 第 3 集 `1320.965s–1321.565s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=3` | `0.6s` / `-8.13 dBFS` | `listening_reviewed=false` |
| `taunt` | `seven_voice_taunt_v2` | 第 4 集 `1085.345s–1085.745s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=4` | `0.4s` / `-4.73 dBFS` | `listening_reviewed=false` |
| `attack, light` | `seven_voice_light_v2` | 第 3 集 `1332.815s–1333.085s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=3` | `0.27s` / `-8.49 dBFS` | `listening_reviewed=false` |
| `heavy` | `seven_voice_heavy_v2` | 第 4 集 `1088.065s–1088.575s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=4` | `0.51s` / `-7.72 dBFS` | `listening_reviewed=false` |
| `super` | `seven_voice_super_v2` | 第 3 集 `1284.675s–1285.535s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=3` | `0.86s` / `-4.71 dBFS` | `listening_reviewed=false` |
| `` | `seven_voice_hit_v2` | 第 4 集 `1116.915s–1117.255s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=4` | `0.34s` / `-7.55 dBFS` | `listening_reviewed=false` |
| `down` | `seven_voice_down_v2` | 第 3 集 `1291.145s–1291.995s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=3` | `0.85s` / `-7.88 dBFS` | `listening_reviewed=false` |
| `timeout` | `seven_voice_timeout_v2` | 第 4 集 `1131.445s–1132.015s` | `https://www.bilibili.com/video/BV1aS6oB2Ehw?p=4` | `0.57s` / `-4.95 dBFS` | `listening_reviewed=false` |

- 归属说明与完整 `episode_cue` / SHA-256 见 [sources.json](../../audio/sources.json)；仍标「依据集数及战斗区间推断；未作人耳声纹确认」，`listening_reviewed=false`。

## 2. 保留旧技能合成拟音（22 条）

- 保留 `seven_wedge_*`、`seven_elbow_*`、`seven_shake_*`、`seven_beam_hit`、`seven_psychic_*`、`seven_throw_*`、`seven_wide_*`、`seven_emerium_*` 共 22 条记录与 WAV，继续供 `motion_214/22/236/41236/623`、`special/special2/special3`、`crush` 内部事件及命中/格挡索引引用。

## 3. 新增 Flow 带声动作音效（88 条，`original`）

- 统一采样格式：`48000 Hz`、单声道、16-bit PCM WAV；安装位置 `assets/audio/characters/ultraseven/<stem>.wav`。
- 时长范围：`0.36s`–`3.40s`；RMS 范围：`-21.96` 至 `-20.50 dBFS`（融入全仓 `sfx` `-25.6` 至 `-16.4 dBFS` 区间，全仓 `sfx` 极差保持 `<= 12.0 dB`）；真峰值：`-8.65` 至 `-2.20 dBFS`（全数满足 `<= -1.8 dBFS`）。
- 台账字段：每条均登记原 WAV `source`/`source_sha256`、来源视频 `video_source`/`video_sha256`、`trim_window_seconds`、`gain_db`、`runtime_status="installed"`、`listening_reviewed=false`、`metadata_reviewed=true`。

## 4. 运行时接线（[runtime.json](../../audio/runtime.json) / [state_events.json](../../audio/state_events.json)）

- `voices.ultraseven`：10 槽映射 9 条 `seven_voice_*_v2`（`attack` 与 `light` 共用 `seven_voice_light_v2`）。
- `footsteps.ultraseven`：`walk_forward` 与 `walk_back` 均为 `cycle_ticks=48`、`contacts=[0, 24]`，分别播放 `seven_flow_walk_forward` / `seven_flow_walk_back`。
- `state_events.ultraseven`：共 `70` 个状态键；`walk`、`walk_forward`、`walk_back` 显式留空由脚步调度器驱动，`down/bounce/defeat/victory/timeout` 等状态兼具对应 `seven_flow_*` 与既有 `seven_voice_*_v2`。
- `frame_sounds.ultraseven`：覆盖全 52 招起手帧 `0`（`chase_light1/2` 复用 `seven_flow_chase_pack`，`heavy`/`taunt` 并联保留 `seven_voice_heavy_v2`/`seven_voice_taunt_v2`）、`dash` sprite `1/3`（`seven_flow_dash_pack`）、`hit_*` sprite `0`（`seven_voice_hit_v2`）与 `capture_enclosed`。

<details>
<summary>88 条新增 Flow 音效清单（点击展开）</summary>

| 运行 ID | 运行路径 | 裁剪窗 | 时长 | RMS (dBFS) | 峰值 (dBFS) | 源视频 |
| --- | --- | --- | --- | --- | --- | --- |
| `seven_flow_air_crush` | `res://assets/audio/characters/ultraseven/air_crush.wav` | `1.95–3.32s` | `1.374s` | `-20.5` | `-5.26` | `art/fighters/ultraseven/flow-20261124/clips/air_crush/reroll-1.mp4` |
| `seven_flow_air_pulse` | `res://assets/audio/characters/ultraseven/air_pulse.wav` | `1.72–3.33s` | `1.614s` | `-20.5` | `-6.78` | `art/fighters/ultraseven/flow-20261124/clips/air_pulse/reroll3-1.mp4` |
| `seven_flow_air_special` | `res://assets/audio/characters/ultraseven/air_special.wav` | `1.5–3.3s` | `1.8s` | `-20.52` | `-2.43` | `art/fighters/ultraseven/flow-20261124/clips/air_special/omni-2.mp4` |
| `seven_flow_air_tech` | `res://assets/audio/characters/ultraseven/air_tech.wav` | `2.54–3.65s` | `1.108s` | `-20.5` | `-4.64` | `art/fighters/ultraseven/flow-20261124/clips/air_tech/omni-1.mp4` |
| `seven_flow_air_throw` | `res://assets/audio/characters/ultraseven/air_throw.wav` | `0.58–2.38s` | `1.8s` | `-20.5` | `-4.98` | `art/fighters/ultraseven/flow-20261124/clips/air_throw/reroll-2.mp4` |
| `seven_flow_axe_kick` | `res://assets/audio/characters/ultraseven/axe_kick.wav` | `0.62–2.77s` | `2.15s` | `-20.5` | `-5.03` | `art/fighters/ultraseven/flow-20261124/clips/axe_kick/reroll-2.mp4` |
| `seven_flow_back_counter` | `res://assets/audio/characters/ultraseven/back_counter.wav` | `1.81–3.01s` | `1.199s` | `-20.5` | `-7.2` | `art/fighters/ultraseven/flow-20261124/clips/back_counter/reroll-2.mp4` |
| `seven_flow_backstep` | `res://assets/audio/characters/ultraseven/backstep.wav` | `0.98–3.13s` | `2.15s` | `-20.5` | `-3.07` | `art/fighters/ultraseven/flow-20261124/clips/backstep/omni-1.mp4` |
| `seven_flow_burst` | `res://assets/audio/characters/ultraseven/burst.wav` | `0.62–2.77s` | `2.15s` | `-20.5` | `-6.98` | `art/fighters/ultraseven/flow-20261124/clips/burst/omni-2.mp4` |
| `seven_flow_capture_pack` | `res://assets/audio/characters/ultraseven/capture_pack.wav` | `0.83–2.63s` | `1.8s` | `-20.5` | `-5.59` | `art/fighters/ultraseven/flow-20261124/clips/capture_pack/omni-1.mp4` |
| `seven_flow_charge_pack` | `res://assets/audio/characters/ultraseven/charge_pack.wav` | `0.02–3.42s` | `3.4s` | `-20.5` | `-6.79` | `art/fighters/ultraseven/flow-20261124/clips/charge_pack/omni-2.mp4` |
| `seven_flow_chase_air` | `res://assets/audio/characters/ultraseven/chase_air.wav` | `2.62–3.91s` | `1.29s` | `-20.5` | `-5.43` | `art/fighters/ultraseven/flow-20261124/clips/chase_air/reroll-1.mp4` |
| `seven_flow_chase_end` | `res://assets/audio/characters/ultraseven/chase_end.wav` | `1.15–2.95s` | `1.8s` | `-20.5` | `-5.91` | `art/fighters/ultraseven/flow-20261124/clips/chase_end/omni-2.mp4` |
| `seven_flow_chase_pack` | `res://assets/audio/characters/ultraseven/chase_pack.wav` | `0.44–2.24s` | `1.8s` | `-20.5` | `-2.37` | `art/fighters/ultraseven/flow-20261124/clips/chase_pack/reroll2-1.mp4` |
| `seven_flow_crouch_guard_pack` | `res://assets/audio/characters/ultraseven/crouch_guard_pack.wav` | `0.83–2.63s` | `1.8s` | `-20.5` | `-3.89` | `art/fighters/ultraseven/flow-20261124/clips/crouch_guard_pack/omni-2.mp4` |
| `seven_flow_crouch_light` | `res://assets/audio/characters/ultraseven/crouch_light.wav` | `0.96–1.56s` | `0.6s` | `-20.5` | `-5.88` | `art/fighters/ultraseven/flow-20261124/clips/crouch_light/omni-1.mp4` |
| `seven_flow_crouch_light2` | `res://assets/audio/characters/ultraseven/crouch_light2.wav` | `2.04–3.09s` | `1.05s` | `-20.8` | `-2.24` | `art/fighters/ultraseven/flow-20261124/clips/crouch_light2/omni-1.mp4` |
| `seven_flow_crouch_pack` | `res://assets/audio/characters/ultraseven/crouch_pack.wav` | `0.87–2.67s` | `1.8s` | `-20.5` | `-3.91` | `art/fighters/ultraseven/flow-20261124/clips/crouch_pack/omni-1.mp4` |
| `seven_flow_crouch_turn` | `res://assets/audio/characters/ultraseven/crouch_turn.wav` | `2.33–3.38s` | `1.05s` | `-20.55` | `-2.24` | `art/fighters/ultraseven/flow-20261124/clips/crouch_turn/reroll2-1.mp4` |
| `seven_flow_crush` | `res://assets/audio/characters/ultraseven/crush.wav` | `1.54–2.62s` | `1.08s` | `-20.5` | `-7.9` | `art/fighters/ultraseven/flow-20261124/clips/crush/reroll-1.mp4` |
| `seven_flow_dash_heavy` | `res://assets/audio/characters/ultraseven/dash_heavy.wav` | `0.96–3.11s` | `2.15s` | `-20.5` | `-2.87` | `art/fighters/ultraseven/flow-20261124/clips/dash_heavy/omni-1.mp4` |
| `seven_flow_dash_light` | `res://assets/audio/characters/ultraseven/dash_light.wav` | `1.13–3.28s` | `2.15s` | `-20.51` | `-2.64` | `art/fighters/ultraseven/flow-20261124/clips/dash_light/omni-1.mp4` |
| `seven_flow_dash_pack` | `res://assets/audio/characters/ultraseven/dash_pack.wav` | `0.77–2.57s` | `1.8s` | `-20.5` | `-4.8` | `art/fighters/ultraseven/flow-20261124/clips/dash_pack/omni-1.mp4` |
| `seven_flow_dash_throw` | `res://assets/audio/characters/ultraseven/dash_throw.wav` | `1.8–3.17s` | `1.365s` | `-20.5` | `-5.08` | `art/fighters/ultraseven/flow-20261124/clips/dash_throw/omni-1.mp4` |
| `seven_flow_defeat` | `res://assets/audio/characters/ultraseven/defeat.wav` | `0.99–4.39s` | `3.4s` | `-20.5` | `-5.13` | `art/fighters/ultraseven/flow-20261124/clips/defeat/reroll-2.mp4` |
| `seven_flow_diagonal_heavy` | `res://assets/audio/characters/ultraseven/diagonal_heavy.wav` | `1.2–3.0s` | `1.8s` | `-20.5` | `-6.06` | `art/fighters/ultraseven/flow-20261124/clips/diagonal_heavy/reroll-2.mp4` |
| `seven_flow_diagonal_light` | `res://assets/audio/characters/ultraseven/diagonal_light.wav` | `1.14–2.59s` | `1.45s` | `-20.5` | `-6.18` | `art/fighters/ultraseven/flow-20261124/clips/diagonal_light/reroll-1.mp4` |
| `seven_flow_dive` | `res://assets/audio/characters/ultraseven/dive.wav` | `3.29–4.34s` | `1.05s` | `-20.53` | `-2.22` | `art/fighters/ultraseven/flow-20261124/clips/dive/reroll-1.mp4` |
| `seven_flow_dodge` | `res://assets/audio/characters/ultraseven/dodge.wav` | `0.54–2.69s` | `2.15s` | `-21.07` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/dodge/omni-1.mp4` |
| `seven_flow_dodge_counter` | `res://assets/audio/characters/ultraseven/dodge_counter.wav` | `0.96–3.11s` | `2.15s` | `-20.5` | `-3.47` | `art/fighters/ultraseven/flow-20261124/clips/dodge_counter/omni-1.mp4` |
| `seven_flow_flip_back` | `res://assets/audio/characters/ultraseven/flip_back.wav` | `2.29–3.34s` | `1.05s` | `-20.58` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/flip_back/omni-1.mp4` |
| `seven_flow_flip_forward` | `res://assets/audio/characters/ultraseven/flip_forward.wav` | `2.57–3.66s` | `1.091s` | `-20.5` | `-4.5` | `art/fighters/ultraseven/flow-20261124/clips/flip_forward/omni-1.mp4` |
| `seven_flow_grabbed` | `res://assets/audio/characters/ultraseven/grabbed.wav` | `0.01–3.41s` | `3.4s` | `-20.57` | `-2.21` | `art/fighters/ultraseven/flow-20261124/clips/grabbed/reroll3-2.mp4` |
| `seven_flow_guard_counter` | `res://assets/audio/characters/ultraseven/guard_counter.wav` | `0.0–2.15s` | `2.15s` | `-20.5` | `-4.05` | `art/fighters/ultraseven/flow-20261124/clips/guard_counter/omni-2.mp4` |
| `seven_flow_guard_pack` | `res://assets/audio/characters/ultraseven/guard_pack.wav` | `1.06–1.93s` | `0.87s` | `-20.5` | `-7.84` | `art/fighters/ultraseven/flow-20261124/clips/guard_pack/omni-2.mp4` |
| `seven_flow_guardbreak` | `res://assets/audio/characters/ultraseven/guardbreak.wav` | `0.68–2.83s` | `2.15s` | `-20.5` | `-2.66` | `art/fighters/ultraseven/flow-20261124/clips/guardbreak/omni-2.mp4` |
| `seven_flow_heavy` | `res://assets/audio/characters/ultraseven/heavy.wav` | `0.0–2.15s` | `2.15s` | `-20.5` | `-7.37` | `art/fighters/ultraseven/flow-20261124/clips/heavy/omni-1.mp4` |
| `seven_flow_heavy2` | `res://assets/audio/characters/ultraseven/heavy2.wav` | `0.0–2.15s` | `2.15s` | `-20.92` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/heavy2/omni-1.mp4` |
| `seven_flow_heavy3` | `res://assets/audio/characters/ultraseven/heavy3.wav` | `0.62–2.77s` | `2.15s` | `-20.5` | `-6.46` | `art/fighters/ultraseven/flow-20261124/clips/heavy3/reroll-2.mp4` |
| `seven_flow_hit_air` | `res://assets/audio/characters/ultraseven/hit_air.wav` | `0.24–2.04s` | `1.8s` | `-20.5` | `-3.2` | `art/fighters/ultraseven/flow-20261124/clips/hit_air/omni-2.mp4` |
| `seven_flow_hit_crouch` | `res://assets/audio/characters/ultraseven/hit_crouch.wav` | `0.39–2.0s` | `1.615s` | `-20.5` | `-4.2` | `art/fighters/ultraseven/flow-20261124/clips/hit_crouch/omni-2.mp4` |
| `seven_flow_hit_high` | `res://assets/audio/characters/ultraseven/hit_high.wav` | `0.48–1.64s` | `1.16s` | `-20.5` | `-7.75` | `art/fighters/ultraseven/flow-20261124/clips/hit_high/omni-1.mp4` |
| `seven_flow_hit_mid` | `res://assets/audio/characters/ultraseven/hit_mid.wav` | `0.46–1.06s` | `0.6s` | `-20.5` | `-5.74` | `art/fighters/ultraseven/flow-20261124/clips/hit_mid/omni-1.mp4` |
| `seven_flow_idle` | `res://assets/audio/characters/ultraseven/idle.wav` | `0.0–3.4s` | `3.4s` | `-20.5` | `-2.54` | `art/fighters/ultraseven/flow-20261124/clips/idle/omni-1.mp4` |
| `seven_flow_intro` | `res://assets/audio/characters/ultraseven/intro.wav` | `0.04–3.44s` | `3.4s` | `-20.68` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/intro/reroll-1.mp4` |
| `seven_flow_jump_pack` | `res://assets/audio/characters/ultraseven/jump_pack.wav` | `0.82–2.62s` | `1.8s` | `-20.5` | `-5.5` | `art/fighters/ultraseven/flow-20261124/clips/jump_pack/omni-2.mp4` |
| `seven_flow_knockdown_pack` | `res://assets/audio/characters/ultraseven/knockdown_pack.wav` | `0.58–2.38s` | `1.8s` | `-20.52` | `-2.3` | `art/fighters/ultraseven/flow-20261124/clips/knockdown_pack/reroll-1.mp4` |
| `seven_flow_launcher` | `res://assets/audio/characters/ultraseven/launcher.wav` | `0.38–2.52s` | `2.15s` | `-20.5` | `-3.97` | `art/fighters/ultraseven/flow-20261124/clips/launcher/reroll-2.mp4` |
| `seven_flow_light1` | `res://assets/audio/characters/ultraseven/light1.wav` | `0.0–2.15s` | `2.15s` | `-20.91` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/light1/omni-2.mp4` |
| `seven_flow_light2` | `res://assets/audio/characters/ultraseven/light2.wav` | `0.0–2.15s` | `2.15s` | `-20.52` | `-2.72` | `art/fighters/ultraseven/flow-20261124/clips/light2/omni-2.mp4` |
| `seven_flow_light3` | `res://assets/audio/characters/ultraseven/light3.wav` | `1.75–2.8s` | `1.05s` | `-21.57` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/light3/reroll2-1.mp4` |
| `seven_flow_light4` | `res://assets/audio/characters/ultraseven/light4.wav` | `0.0–2.15s` | `2.15s` | `-20.56` | `-2.23` | `art/fighters/ultraseven/flow-20261124/clips/light4/omni-2.mp4` |
| `seven_flow_light5` | `res://assets/audio/characters/ultraseven/light5.wav` | `0.46–2.61s` | `2.15s` | `-20.53` | `-2.25` | `art/fighters/ultraseven/flow-20261124/clips/light5/reroll-2.mp4` |
| `seven_flow_low_pulse` | `res://assets/audio/characters/ultraseven/low_pulse.wav` | `0.61–2.41s` | `1.8s` | `-20.57` | `-2.29` | `art/fighters/ultraseven/flow-20261124/clips/low_pulse/reroll-1.mp4` |
| `seven_flow_motion_214` | `res://assets/audio/characters/ultraseven/motion_214.wav` | `0.0–2.15s` | `2.15s` | `-20.51` | `-2.38` | `art/fighters/ultraseven/flow-20261124/clips/motion_214/omni-2.mp4` |
| `seven_flow_motion_22` | `res://assets/audio/characters/ultraseven/motion_22.wav` | `0.0–2.15s` | `2.15s` | `-20.5` | `-4.69` | `art/fighters/ultraseven/flow-20261124/clips/motion_22/omni-2.mp4` |
| `seven_flow_motion_236` | `res://assets/audio/characters/ultraseven/motion_236.wav` | `1.65–2.91s` | `1.257s` | `-20.5` | `-5.78` | `art/fighters/ultraseven/flow-20261124/clips/motion_236/omni-2.mp4` |
| `seven_flow_motion_41236` | `res://assets/audio/characters/ultraseven/motion_41236.wav` | `0.0–2.15s` | `2.15s` | `-20.57` | `-2.22` | `art/fighters/ultraseven/flow-20261124/clips/motion_41236/omni-2.mp4` |
| `seven_flow_motion_623` | `res://assets/audio/characters/ultraseven/motion_623.wav` | `0.41–2.21s` | `1.8s` | `-20.62` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/motion_623/reroll-2.mp4` |
| `seven_flow_pulse` | `res://assets/audio/characters/ultraseven/pulse.wav` | `1.05–2.85s` | `1.8s` | `-20.5` | `-7.41` | `art/fighters/ultraseven/flow-20261124/clips/pulse/omni-1.mp4` |
| `seven_flow_ranged_back` | `res://assets/audio/characters/ultraseven/ranged_back.wav` | `0.38–2.52s` | `2.15s` | `-20.5` | `-5.38` | `art/fighters/ultraseven/flow-20261124/clips/ranged_back/reroll-1.mp4` |
| `seven_flow_ranged_forward` | `res://assets/audio/characters/ultraseven/ranged_forward.wav` | `1.4–3.2s` | `1.8s` | `-20.56` | `-2.26` | `art/fighters/ultraseven/flow-20261124/clips/ranged_forward/omni-1.mp4` |
| `seven_flow_roll_back` | `res://assets/audio/characters/ultraseven/roll_back.wav` | `1.1–2.15s` | `1.05s` | `-20.5` | `-5.09` | `art/fighters/ultraseven/flow-20261124/clips/roll_back/reroll-2.mp4` |
| `seven_flow_roll_forward` | `res://assets/audio/characters/ultraseven/roll_forward.wav` | `1.7–2.75s` | `1.05s` | `-20.51` | `-2.46` | `art/fighters/ultraseven/flow-20261124/clips/roll_forward/omni-2.mp4` |
| `seven_flow_run` | `res://assets/audio/characters/ultraseven/run.wav` | `0.92–3.07s` | `2.15s` | `-21.84` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/run/omni-1.mp4` |
| `seven_flow_slide` | `res://assets/audio/characters/ultraseven/slide.wav` | `0.94–2.24s` | `1.297s` | `-20.5` | `-4.99` | `art/fighters/ultraseven/flow-20261124/clips/slide/reroll-2.mp4` |
| `seven_flow_special` | `res://assets/audio/characters/ultraseven/special.wav` | `0.0–2.15s` | `2.15s` | `-20.5` | `-5.8` | `art/fighters/ultraseven/flow-20261124/clips/special/omni-2.mp4` |
| `seven_flow_special2` | `res://assets/audio/characters/ultraseven/special2.wav` | `0.0–2.15s` | `2.15s` | `-20.53` | `-2.26` | `art/fighters/ultraseven/flow-20261124/clips/special2/omni-1.mp4` |
| `seven_flow_special3` | `res://assets/audio/characters/ultraseven/special3.wav` | `0.0–2.15s` | `2.15s` | `-20.5` | `-5.01` | `art/fighters/ultraseven/flow-20261124/clips/special3/omni-2.mp4` |
| `seven_flow_spin_heavy` | `res://assets/audio/characters/ultraseven/spin_heavy.wav` | `0.89–2.54s` | `1.65s` | `-20.5` | `-2.84` | `art/fighters/ultraseven/flow-20261124/clips/spin_heavy/reroll2-1.mp4` |
| `seven_flow_stun` | `res://assets/audio/characters/ultraseven/stun.wav` | `0.45–3.85s` | `3.4s` | `-20.5` | `-8.65` | `art/fighters/ultraseven/flow-20261124/clips/stun/omni-2.mp4` |
| `seven_flow_sweep` | `res://assets/audio/characters/ultraseven/sweep.wav` | `1.04–3.19s` | `2.15s` | `-20.5` | `-5.13` | `art/fighters/ultraseven/flow-20261124/clips/sweep/omni-1.mp4` |
| `seven_flow_tackle` | `res://assets/audio/characters/ultraseven/tackle.wav` | `1.76–2.45s` | `0.687s` | `-20.5` | `-5.37` | `art/fighters/ultraseven/flow-20261124/clips/tackle/reroll-1.mp4` |
| `seven_flow_taunt` | `res://assets/audio/characters/ultraseven/taunt.wav` | `0.54–2.69s` | `2.15s` | `-20.5` | `-3.18` | `art/fighters/ultraseven/flow-20261124/clips/taunt/omni-1.mp4` |
| `seven_flow_throw_back` | `res://assets/audio/characters/ultraseven/throw_back.wav` | `1.81–3.61s` | `1.8s` | `-20.5` | `-2.71` | `art/fighters/ultraseven/flow-20261124/clips/throw_back/omni-1.mp4` |
| `seven_flow_throw_forward` | `res://assets/audio/characters/ultraseven/throw_forward.wav` | `1.82–3.62s` | `1.8s` | `-20.5` | `-2.77` | `art/fighters/ultraseven/flow-20261124/clips/throw_forward/omni-1.mp4` |
| `seven_flow_throw_tech` | `res://assets/audio/characters/ultraseven/throw_tech.wav` | `0.81–2.61s` | `1.8s` | `-20.5` | `-6.28` | `art/fighters/ultraseven/flow-20261124/clips/throw_tech/omni-1.mp4` |
| `seven_flow_thrown_pack` | `res://assets/audio/characters/ultraseven/thrown_pack.wav` | `0.56–2.36s` | `1.8s` | `-20.5` | `-6.5` | `art/fighters/ultraseven/flow-20261124/clips/thrown_pack/omni-2.mp4` |
| `seven_flow_timeout` | `res://assets/audio/characters/ultraseven/timeout.wav` | `0.01–3.41s` | `3.4s` | `-20.5` | `-3.5` | `art/fighters/ultraseven/flow-20261124/clips/timeout/omni-1.mp4` |
| `seven_flow_turn` | `res://assets/audio/characters/ultraseven/turn.wav` | `0.92–2.72s` | `1.8s` | `-20.51` | `-2.8` | `art/fighters/ultraseven/flow-20261124/clips/turn/omni-1.mp4` |
| `seven_flow_vertical_heavy` | `res://assets/audio/characters/ultraseven/vertical_heavy.wav` | `2.49–3.95s` | `1.458s` | `-20.5` | `-6.19` | `art/fighters/ultraseven/flow-20261124/clips/vertical_heavy/reroll-2.mp4` |
| `seven_flow_vertical_jump` | `res://assets/audio/characters/ultraseven/vertical_jump.wav` | `1.08–2.88s` | `1.8s` | `-20.5` | `-4.62` | `art/fighters/ultraseven/flow-20261124/clips/vertical_jump/omni-2.mp4` |
| `seven_flow_vertical_light` | `res://assets/audio/characters/ultraseven/vertical_light.wav` | `0.85–2.65s` | `1.8s` | `-20.5` | `-5.81` | `art/fighters/ultraseven/flow-20261124/clips/vertical_light/omni-1.mp4` |
| `seven_flow_victory` | `res://assets/audio/characters/ultraseven/victory.wav` | `0.01–3.41s` | `3.4s` | `-20.5` | `-3.34` | `art/fighters/ultraseven/flow-20261124/clips/victory/reroll-1.mp4` |
| `seven_flow_wake_low` | `res://assets/audio/characters/ultraseven/wake_low.wav` | `0.43–1.48s` | `1.05s` | `-20.5` | `-2.49` | `art/fighters/ultraseven/flow-20261124/clips/wake_low/reroll2-1.mp4` |
| `seven_flow_wake_mid` | `res://assets/audio/characters/ultraseven/wake_mid.wav` | `1.41–3.2s` | `1.789s` | `-20.5` | `-6.27` | `art/fighters/ultraseven/flow-20261124/clips/wake_mid/reroll2-1.mp4` |
| `seven_flow_walk_back` | `res://assets/audio/characters/ultraseven/walk_back.wav` | `0.64–1.0s` | `0.36s` | `-21.43` | `-2.21` | `art/fighters/ultraseven/flow-20261124/clips/walk_back/omni-1.mp4` |
| `seven_flow_walk_forward` | `res://assets/audio/characters/ultraseven/walk_forward.wav` | `2.4–2.76s` | `0.36s` | `-21.96` | `-2.2` | `art/fighters/ultraseven/flow-20261124/clips/walk_forward/omni-1.mp4` |

</details>
