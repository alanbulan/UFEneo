extends UfeState
func step(f: UfeFighter, _input: UfeInputFrame, _command: Dictionary) -> void:
	if f.state_tick >= int(f.motion.duration):
		f.combat.invulnerable = maxi(f.combat.invulnerable, UfeFeelRules.WAKE_INVULNERABLE_TICKS)
		f.enter("wake", 20)
