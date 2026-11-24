# 宇宙恐龙杰顿（KEEP_ANCHOR · Track 2）声音卡

截至 2026-11-24，杰顿已保留 5 条第 39 话原剧电子音保留语音，并完整装机 35 条 Google Flow 带声视频提取的原创动作音效；已核对 [runtime.json](../../audio/runtime.json)、[sources.json](../../audio/sources.json)、[state_events.json](../../audio/state_events.json)、[manifest.json](../../../assets/fighters/zetton/animations/manifest.json) 与本机文件路径及 SHA256。所有新增 `zetton_flow_*` 记录均如实标注 `runtime_status="installed"`、`purpose="sfx"`、`source_kind="original"`、`listening_reviewed=false`（`root_delegated_by_user`；工具与格式校验通过不等于人耳听审或听感签收）。

## 已安装语音槽与来源边界

| 事件槽 | 运行 ID | 来源类型 | 用途与说明 |
|---|---|---|---|
| 轻击 / 攻击 `attack` / `light` | `zetton_attack` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/zetton_attack.wav`，保留既有 `voice` 台账 |
| 必杀 `super` | `zetton_super` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/zetton_super.wav` |
| 受击 `hit` | `zetton_hit` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/zetton_hit.wav` |
| 倒地 `down` | `zetton_down` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/zetton_down.wav` |
| 胜利 `victory` | `zetton_victory` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/zetton_victory.wav` |
| 挑衅 `taunt` | `zetton_attack` | `episode`（历史原剧保留） | 沿用第 39 话电子叫声 |
| 登场 `intro` | `zetton_flow_intro` | `original`（Flow 带声视频提取） | 装机于 `res://assets/audio/characters/zetton/intro.wav`（供对局登场与 `parity_matrix` 校验；因非原剧电子咆哮且 `listening_reviewed: false`，已列入 `NON_SELF_INTRO`，图鉴试听继续走 `PICK_SOUND`） |
| 重击 `heavy` | `zetton_flow_heavy` | `original`（Flow 带声视频提取） | 装机于 `res://assets/audio/characters/zetton/heavy.wav` |
| 超时 `timeout` | `zetton_flow_timeout` | `original`（Flow 带声视频提取） | 装机于 `res://assets/audio/characters/zetton/timeout.wav` |

- 全数 35 条新增 `zetton_flow_*` 均来自 `art/fighters/zetton/flow-20261124/` 下选定带声 `.mp4` 视频（原始 `.wav` / `.mp4` 路径与 SHA256、裁剪窗及增益参数均完整登记在 [sources.json](../../audio/sources.json)）。严格按仓库守则标注 `purpose="sfx"`、`source_kind="original"`，不冒标为圆谷原剧人声。

## 当前声音接线与音频规格

- **35 条独立 WAV 全部装机且零孤立文件**：落盘于 `assets/audio/characters/zetton/*.wav`，统一规格为 `48000 Hz / 1ch / 16-bit PCM`；经主发声段修剪与线性响度对齐后，真实真峰值区间 `true_peak_dbfs <= -2.20`（低于 `-1.8 dBFS` 硬门）、RMS 区间 `-24.93` 至 `-21.50 dBFS`（通过 `audio_manifest.py` 全仓 `sfx` 极差 `<= 12.0 dB` 检查，`0` 静音、`0` 削波）。
- **状态事件（[state_events.json](../../audio/state_events.json)）**：登记全部 71 个状态键（覆齐基线 53 状态与新增别名/衍生状态），均采用 `[{"kind": "sound", "id": ...}]` 结构；`walk` / `walk_forward` / `walk_back` 状态入口留空以走脚步周期控制。
- **脚步周期（`footsteps.zetton`）**：`walk_forward` 周期 `56 tick`（`ticks=[7]*8`，接触点 `[0, 28]`）绑定 `zetton_flow_walk_forward_step`（0.350s）；`walk_back` 周期 `52 tick`（`ticks=[13]*4`，接触点 `[0, 26]`）绑定 `zetton_flow_walk_back_step`（0.350s）。
- **帧声音（`frame_sounds.zetton`）与 `manifest.json` `audio_events`**：覆盖 `dash`（帧 `1, 3`）、`hit_*` 与全套 51 招 / 117 剪辑。

## 待完成与验收边界

- 全部 35 条 `zetton_flow_*` 与 5 条既有 `episode` 电子音均保持 `listening_reviewed=false`，待用户或后续人工实听复核音色与动作节奏贴合度。
- 无录屏；脚本通过只证明路径、格式、SHA 与响度离散度合规，不代表听感通过。
