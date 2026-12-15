class_name UfePixelPagesReview
extends UfePixelHudReview
var app: Node
var checks: Dictionary={}
var screenshots: Array=[]
var original_settings: Dictionary={}
var output_dir := "res://reports/review"
func _init() -> void:profile="phase3_pixel_pages"
func length_frames() -> int:return 2700
func section(_frame: int) -> int:return 0
func boxes(_frame: int) -> bool:return false
func key(code: Key) -> void:
	UfeReviewUIEvents.tap(app, code)
func click_button(text: String) -> void:
	if not UfeReviewUIEvents.click_button(app, text): checks["missing_button_"+text]=false
func snapshot(name: String) -> void:
	await RenderingServer.frame_post_draw
	app.get_viewport().get_texture().get_image().save_png(output_dir.path_join(name+".png"))
	screenshots.append(name)
func drive_controls(frame: int, root: Node) -> void:
	app=root
	match frame:
		0:original_settings=UfePlayerSettings.values().duplicate()
		25:key(KEY_D)
		30:checks["title_d_moves_right"]=app.viewport.gui_get_focus_owner().text=="本地双人"
		35:key(KEY_A)
		40:checks["title_a_moves_left"]=app.viewport.gui_get_focus_owner().text=="对战电脑"
		50:snapshot("flow-title")
		90:click_button("训练")
		120:checks["title_to_shared_grid"]=app.front.page=="select";snapshot("flow-select")
		123:
			var choice: PixelChoice=app.front.form_choices[0]
			UfeReviewUIEvents.click(app,choice.arrow.get_global_rect().get_center())
		126:
			checks["choice_arrow_opens"]=app.front.form_choices[0].popup.visible
			UfeReviewUIEvents.click(app,app.front.form_choices[1].get_global_rect().get_center())
		132:
			checks["choice_side_switch"]=not app.front.form_choices[0].popup.visible and app.front.form_choices[1].popup.visible
			key(KEY_ESCAPE)
		136:checks["choice_cancel_stays_on_select"]=app.front.page=="select" and PixelChoice.active_choice==null
		137:UfeReviewUIEvents.click(app,app.front.form_choices[0].get_global_rect().get_center())
		138:UfeReviewUIEvents.click(app,app.front.grid.cells[8].get_global_rect().get_center())
		139:checks["choice_outside_no_pick"]=PixelChoice.active_choice==null and app.front.selections[0]=="ultraman"
		140:key(KEY_D)
		155:key(KEY_A)
		170:key(KEY_LEFT)
		185:key(KEY_RIGHT)
		189:UfeReviewUIEvents.click(app,app.front.form_choices[0].get_global_rect().get_center())
		193:
			var choice: PixelChoice=app.front.form_choices[0]
			UfeReviewUIEvents.click(app,choice.options.get_child(choice.selected).get_global_rect().get_center())
		197:checks["choice_mouse_accept"]=PixelChoice.active_choice==null and app.front.active_player==0 and app.front.confirmed==[false,false]
		200:key(KEY_J)
		225:key(KEY_KP_1)
		240:checks["both_confirm_to_stage"]=app.front.page=="stage"
		250:click_button("开始对战")
		270:checks["stage_to_vs"]=app.front.page=="vs";snapshot("flow-vs")
		400:checks["vs_to_training_match"]=not app.front.visible and app.training;snapshot("flow-training")
		960:key(KEY_F2)
		985:checks["f2_commands"]=app.hud.commands.visible;snapshot("flow-commands")
		990:key(KEY_E)
		995:checks["next_command_tab"]=app.hud.commands.page==1
		1000:key(KEY_Q)
		1005:checks["previous_command_tab"]=app.hud.commands.page==0
		1010:click_button("跳跃")
		1040:click_button("专属")
		1070:click_button("必杀")
		1100:key(KEY_F2)
		1140:key(KEY_ENTER)
		1145:click_button("招式表 / 操作提示")
		1150:click_button("返回")
		1160:checks["mouse_commands_restore_pause"]=app.paused and app.hud.menu.visible and app.viewport.gui_get_focus_owner().text=="招式表 / 操作提示"
		1170:click_button("训练设置")
		1200:click_button("对手行为：站立")
		1220:click_button("对手行为：下蹲")
		1240:click_button("对手行为：跳跃")
		1260:click_button("录制陪练（2P）")
		1280:checks["dummy_record_started"]=app.dummy_recording
		1380:key(KEY_ENTER)
		1410:click_button("训练设置")
		1440:click_button("循环播放陪练录制")
		1480:checks["dummy_tape_replays"]=not app.dummy_recording and app.dummy_tape.size()>60 and app.dummy_cursor>0;snapshot("flow-dummy-replay")
		1560:key(KEY_ENTER)
		1590:click_button("返回主菜单")
		1630:click_button("档案")
		1670:checks["archive_open"]=app.front.page=="archive";snapshot("flow-archive")
		1675:app.front.archive_view.search.grab_focus()
		1680:key(KEY_W);key(KEY_S);key(KEY_J)
		1685:checks["archive_search_owns_typing"]=app.front.page=="archive" and app.front.archive_view.search.has_focus()
		1690:
			if app.front.archive_view != null:
				app.front.archive_view.search.text="杰顿"
				app.front.archive_view.search.text_changed.emit("杰顿")
		1710:
			checks["archive_search"]=false
			if app.front.archive_view != null:
				for button in app.front.archive_view.buttons:
					if button.get_meta("fighter_id")=="zetton":
						checks["archive_search"]=true
						UfeReviewUIEvents.click(app, button.get_global_rect().get_center())
		1750:
			checks["archive_select"]=app.front.archive_view != null and app.front.archive_view.selected_id=="zetton"
			snapshot("flow-archive-zetton")
		1755:
			var archive: UfeArchivePanel=app.front.archive_view
			archive.search.clear()
			UfeReviewUIEvents.click(app,archive.category_choice.arrow.get_global_rect().get_center())
		1760:key(KEY_DOWN)
		1765:key(KEY_J)
		1770:
			var archive: UfeArchivePanel=app.front.archive_view
			checks["archive_category"]=archive.category_choice.selected==1 and PixelChoice.active_choice==null and archive.catalog.row_for(archive.selected_id).kind=="hero"
			archive.search.text="no-match-ufeneo"
			archive.search.text_changed.emit(archive.search.text)
		1775:
			var archive: UfeArchivePanel=app.front.archive_view
			checks["archive_empty"]=archive.empty.is_visible_in_tree() and archive.buttons.is_empty() and not archive.art_center.visible and not archive.description_panel.visible and not archive.info_button.visible
			archive.jump_to("zetton")
		1780:
			var archive: UfeArchivePanel=app.front.archive_view
			checks["archive_restore"]=archive.category_choice.selected==0 and archive.search.text.is_empty() and archive.selected_id=="zetton" and archive.art.is_visible_in_tree() and archive.info_button.visible
		1800:click_button("返回")
		1830:click_button("设置")
		1880:checks["settings_open"]=app.front.page=="settings";snapshot("flow-settings")
		1910:
			var sliders: Array=app.front.find_children("*","HSlider",true,false)
			if not sliders.is_empty():UfeReviewUIEvents.click(app,sliders[0].get_global_rect().get_center())
		1960:checks["volume_persisted"]=absf(float(UfePlayerSettings.values().sfx)-0.5)<0.02 and absf(float(UfePlayerSettings.values().sfx)-float(app.front.settings_values.sfx))<0.01
		1970:UfePlayerSettings.apply(original_settings)
		2000:click_button("返回")
		2040:click_button("本地双人")
		2090:app.front.long_names=true;app.front._preview();snapshot("flow-select-long")
		2110:click_button("全部")
		2140:
			app.front.grid.scroll_vertical=100000
		2180:
			checks["grid_bottom_virtualized"]=app.front.grid.first_row>0 and app.front.grid.loaded_cells<=50
			snapshot("flow-select-bottom")
		2220:click_button("宇宙人")
		2260:checks["alien_tab_separate"]=app.front.model.filtered.all(func(e):return e.selection_category=="alien");snapshot("flow-select-aliens")
		2300:click_button("返回")
		2340:click_button("对战电脑")
		2350:UfeReviewUIEvents.click(app,app.front.grid.cells[0].get_global_rect().get_center())
		2355:UfeReviewUIEvents.hover(app,app.front.grid.cells[1].get_global_rect().get_center())
		2360:checks["clicked_fighter_survives_hover"]=app.front.selections[0]=="ultraman"
		2380:click_button("确认 1P")
		2390:checks["mouse_select_switches_to_p2"]=app.front.confirmed==[true,false] and app.front.active_player==1
		2400:click_button("确认 2P")
		2410:checks["mouse_both_confirm_to_stage"]=app.front.page=="stage"
		2420:click_button("开始对战")
		2550:checks["cpu_mode_starts"]=not app.front.visible and not app.training and not app.local
		2650:
			var file:=FileAccess.open(output_dir.path_join("navigation-evidence.json"),FileAccess.WRITE)
			file.store_string(JSON.stringify({"checks":checks,"all_passed":not checks.values().has(false),"screenshots":screenshots,"tape_frames":app.dummy_tape.size()},"\t"))
	if frame >= 1441 and frame < 1560:
		var index := frame - 1441
		var matches: bool = app.dummy_cursor == index + 1 and app.dummy_tape.size() > index and app.recorder.frames.back()[1] == app.dummy_tape[index]
		checks["dummy_one_sample_per_tick"] = checks.get("dummy_one_sample_per_tick", true) and matches
func sample(frame: int,_sim: UfeMatchDirector) -> UfeInputFrame:
	var a:=UfeInputFrame.make();passive=UfeInputFrame.make()
	if frame in [420,434,448]:a=UfeInputFrame.make(0,0,UfeInputFrame.LIGHT)
	if frame==620:a=UfeInputFrame.make(0,0,UfeInputFrame.SPECIAL)
	if frame in [1290,1330]:passive=UfeInputFrame.make(0,0,UfeInputFrame.LIGHT)
	if frame>=1280 and frame<1290:passive=UfeInputFrame.make(-1,0)
	return a
func observe_walk(frame: int,sim: UfeMatchDirector,view: UfeSideView) -> void:
	trace.append({"frame":frame,"tick":sim.tick,"page":app.front.page if app!=null and app.front.visible else "battle","flash":view.feedback.flash.duplicate(),"finished":sim.finished,"states":[sim.fighters[0].state,sim.fighters[1].state],"animations":[view._animation(sim.fighters[0],view.manifests[0]),view._animation(sim.fighters[1],view.manifests[1])]})
