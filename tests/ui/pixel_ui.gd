extends SceneTree
## 只验证正式资源、菜单状态和像素倍率；画面质量交给审片。
func _initialize() -> void: call_deferred("run")
func require(value: bool, message: String) -> void:
	if not value:
		push_error(message)
		quit(1)
func run() -> void:
	var hud:=UfeBattleHUD.new()
	root.add_child(hud)
	await process_frame
	require(not hud.menu.visible and not hud.debug_label.visible,"默认HUD应隐藏暂停及调试文字")
	hud.show_pause(true)
	require(hud.menu.visible,"暂停菜单必须可显示")
	var sim:=UfeContentDatabase.match_for("ultraman","zetton")
	hud.show_commands(sim.fighters[0].definition)
	require(hud.commands.visible and not hud.menu.visible,"招式/提示页互斥显示")
	hud.show_commands(sim.fighters[0].definition)
	require(not hud.commands.visible,"提示页可以关闭")
	hud.close_overlays()
	hud.update_match(sim,"",0,false)
	for i in range(2):
		require(hud.portraits[i].picture.texture!=null,"头像资源应接入")
	var zoffy_portrait:=UfeFighterDisplay.portrait("zoffy")
	require(zoffy_portrait.resource_path=="res://assets/fighters/zoffy/portraits/hud.png","佐菲头像应使用本人正式资源，不回退占位图")
	require(zoffy_portrait.get_size()==UfeFighterDisplay.portrait("ultraman").get_size(),"佐菲头肩头像应与初代保持同一画布规格")
	var zoffy_portrait_bounds:=zoffy_portrait.get_image().get_used_rect()
	require(zoffy_portrait_bounds.position.y==4,"佐菲头像顶部保留与现用头肩像一致的4px空隙")
	require(zoffy_portrait_bounds.position.x>=2 and zoffy_portrait_bounds.end.x<=38,"佐菲专绘头像两侧应留空，不再用举拳战斗帧撑满画布")
	hud.portraits[0].set_fighter("zoffy")
	require(hud.portraits[0].picture.texture==zoffy_portrait,"正式HUD应接入佐菲头肩像")
	sim.fighters[0].stats.hp=700
	sim.fighters[1].stats.hp=1
	sim.fighters[1].stats.energy=1500
	hud.update_match(sim,"",0,false)
	require(hud.health_labels[0].text=="1P  70%" and hud.health_labels[1].text=="1%  2P","血量镜像显示，濒危时不误报零血")
	require(hud.energy[1][0].bar.value==1.0 and hud.energy[1][1].bar.value==0.5 and hud.energy[1][2].bar.value==0.0,"2P 各槽能量与余量一致")
	require(hud.energy[1][0].get_index()>hud.energy[1][1].get_index() and hud.energy[1][1].bar.fill_mode==TextureProgressBar.FILL_RIGHT_TO_LEFT,"2P 槽位和单格填充都从右向左")
	require(hud.health[0].delayed>hud.health[0].bar.value,"受伤先留白色残影")
	var trail := hud.health[0].delayed
	for tick in range(90):hud.update_match(sim,"",0,false,true)
	require(hud.health[0].delayed==trail,"暂停不吞掉受击白色残影")
	for i in range(90):hud.update_match(sim,"",0,false)
	require(absf(hud.health[0].delayed-0.7)<0.001,"白色残影应回落到当前生命值")
	sim.events=[{"kind":"move_denied","reason":"energy","player":0},{"kind":"move_denied","reason":"stamina","player":1}]
	hud.record_denials(sim,false)
	hud.update_match(sim,"",0,false)
	require(hud.status_badges[0].text=="能量不足" and not hud.status_badges[1].visible,"电脑对战只提示玩家一方的出招失败原因")
	hud.record_denials(sim,true)
	hud.update_match(sim,"",0,false)
	require(hud.status_badges[1].visible and hud.status_badges[1].text=="体力不足","本地双人按出招方独立提示")
	sim.tick+=60
	hud.update_match(sim,"",0,false)
	require(not hud.status_badges[0].visible and not hud.status_badges[1].visible,"提示在 60 个模拟 tick 后清除")
	hud.reset_display()
	for player in range(2):
		require(not hud.health[player].ghost.visible and hud.health[player].hold==0 and hud.health[player].bar.value==1,"再战时清空受击残影")
		for gauge in hud.energy[player]:require(gauge.bar.value==0 and not gauge.glow.visible,"再战时清空能量和高亮")
	print("像素HUD资源和菜单状态验证完成")
	quit()
