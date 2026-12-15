class_name UfeReplayMatch
extends RefCounted

const LAST_PATH := "user://last_replay.json"

var recording: UfeReplayRecorder
var simulation: UfeMatchDirector


static func load_last(current: UfeReplayRecorder, build_match: Callable) -> UfeReplayMatch:
	if current != null and not current.frames.is_empty() and current.save_file(LAST_PATH) != OK:
		UfeReplayRecorder.last_error = "无法保存当前回放"
		return null
	var candidate := UfeReplayRecorder.read_candidate(LAST_PATH)
	if candidate == null:
		return null
	for fighter_id in candidate.fighter_ids:
		if not UfeRosterModel.implemented(fighter_id):
			UfeReplayRecorder.last_error = "回放角色不存在或尚不可用：" + fighter_id
			return null
	var next_match := build_match.call(candidate.fighter_ids, candidate.forms, true) as UfeMatchDirector
	if next_match == null:
		UfeReplayRecorder.last_error = "无法建立回放对局"
		return null
	if not candidate.matches_content(next_match.content_fingerprint):
		return null
	var result := UfeReplayMatch.new()
	result.recording = candidate
	result.simulation = next_match
	return result
