# 初代奥特曼（C型 · anchor-v2）声音卡

截至 2026-11-24，初代奥特曼已有 5 条原剧历史语音与 75 条 `anchor-v2` Flow 原创动作音效完整装机；已逐项核对 [runtime.json](../../audio/runtime.json)、[sources.json](../../audio/sources.json)、[state_events.json](../../audio/state_events.json)、[manifest.json](../../../assets/fighters/ultraman/animations/manifest.json) 与本机文件路径及输出 SHA。所有新装 `ultraman_flow_*` 记录均标注 `runtime_status="installed"`、`purpose="sfx"`、`source_kind="original"`、`listening_reviewed=false`（`root_delegated_by_user`；逻辑与资源一致性检查通过不代表人耳听审或听感通过）。

## 已安装语音槽与来源边界

| 事件槽 | 运行 ID | 来源类型 | 用途与说明 |
|---|---|---|---|
| 轻击 / 攻击 `attack` / `light` | `ultraman_attack` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/ultraman_attack.wav`，保持既有 `voice` 台账不变 |
| 必杀 `super` | `ultraman_super` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/ultraman_super.wav` |
| 受击 `hit` | `ultraman_hit` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/ultraman_hit.wav`（同步绑定 `hit_mid`/`hit_high`/`hit_crouch`/`hit_air`） |
| 倒地 `down` | `ultraman_down` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/ultraman_down.wav` |
| 胜利 `victory` | `ultraman_victory` | `episode`（历史原剧保留） | 复用 `assets/audio/production/v1/ultraman_victory.wav` |
| 登场 `intro` | `ultraman_flow_intro` | `original`（Flow 带声视频提取） | 装机于 `res://assets/audio/characters/ultraman/intro.wav`（同步供图鉴试听 `PixelCatalogueSound` 使用） |
| 重击 `heavy` | `ultraman_flow_heavy` | `original`（Flow 带声视频提取） | 装机于 `res://assets/audio/characters/ultraman/heavy.wav` |
| 挑衅 `taunt` | `ultraman_flow_taunt` | `original`（Flow 带声视频提取） | 装机于 `res://assets/audio/characters/ultraman/taunt.wav` |
| 超时 `timeout` | `ultraman_flow_timeout` | `original`（Flow 带声视频提取） | 装机于 `res://assets/audio/characters/ultraman/timeout.wav` |

- 以上新增 `ultraman_flow_*` 全部提取自 `art/fighters/ultraman/flow-20261124/` 下对应带声生成的 `.mp4` 动作视频（原始 `.wav` / `.mp4` 路径、SHA256、裁剪时间窗与线性增益参数完整保留于 [sources.json](../../audio/sources.json)）。按仓库与 `phase3_fx_audio` 硬门规范，所有 Flow 自制动作音效均如实标 `purpose="sfx"` 与 `source_kind="original"`，不将自制或生成音频冒标为圆谷原剧人声。

## 当前声音接线与音频规格

- **75 条独立 WAV 全部装机且零孤立文件**：落盘于 `assets/audio/characters/ultraman/*.wav`，统一规格为 `48000 Hz / 1ch / 16-bit PCM`；经主发声段无失真窗口修剪与线性响度对齐后，75 条真峰值区间 `true_peak_dbfs <= -2.20`（严格低于 `-1.8 dBFS` 硬门）、RMS 区间 `-25.57` 至 `-21.50 dBFS`（全仓 `sfx` 类响度极差 `8.4 dB <= 12.0 dB`，`0` 静音、`0` 削波）。
- **状态事件（[state_events.json](../../audio/state_events.json)）**：登记全部 71 个状态键（含 53 项泰罗基线状态与全套新增 `chase_air`、`crouch_block`、`crouch_hit`、`crush_charge`、`dash*`、`diagonal_air`、`flip_*`、`ranged_back`、`vertical_jump` 等）；`walk_forward` / `walk_back` / `walk` 状态入口按规范留空。
- **脚步周期（`footsteps.ultraman`）**：`walk_forward` 与 `walk_back` 均为 `cycle_ticks=32`、触地接触点 `[0, 16]`，分别绑定裁剪后的短步态音 `ultraman_flow_walk_forward` / `ultraman_flow_walk_back`（`<= 0.42s`），与 8 帧等距行走（`ticks=[4]*8`）同相位触发。
- **帧声音（`frame_sounds.ultraman`）与 `manifest.json` `audio_events`** 已覆盖 `dash`（帧 `1, 3`）、`heavy`、`taunt`、`hit_*` 以及全部 51 招与 118 个动作剪辑。各招式 JSON 的 `frames[*].events` 保留基准事件 ID（`light`/`heavy`/`launcher`/`sweep`/`pulse`/`beam_start`）。`phase3_standing` 按游戏的音效解析逻辑核对 [runtime.json](../../audio/runtime.json) 的 `sounds` 和 `aliases`。

## 待完成与验收边界

- 全套 75 条 `ultraman_flow_*` 与 5 条既有 `episode` 语音均保持 `listening_reviewed=false`，待用户或听审阶段实听确认动作与音色贴合度（尤其是三段必杀 `special`/`special2`/`special3` 与原剧声效差异）。
- 无录屏；音频清单与测试检查通过仅代表文件格式、路径、SHA 与响度离散度合规，不代表听感签收。
