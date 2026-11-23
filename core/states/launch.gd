extends UfeState
func step(f: UfeFighter, input: UfeInputFrame, _command: Dictionary) -> void:
	if input.held(UfeInputFrame.GUARD) and f.vy < 0 and f.state_tick > 12:
		f.combat.invulnerable = UfeFeelRules.AIR_TECH_INVULNERABLE_TICKS
		f.enter("air_tech", 12)
