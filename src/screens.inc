; Symbols shared by the menu/screen code (bank $81) and the events

.global title_tiles, title_bg1, title_bg2, title_pal, title_lit, spr_title, spr_title_pal
.global txt_tiles, txt_pal, menu_tiles, menu_bg2, badges_bg1, menu_pal, spr_menu, spr_menu_pal, jerseys
.global logo_tiles, logo_tiles_end, logo_bg1, logo_pal
LOGO_TILE = 512                 ; (tools/art_menu.py)
.global sign_table, sign_pal, big_tiles, fire_gap

; game.s
.global game_main, load_text_gfx, load_menu_gfx, player_palette, player_offset
.global print_player_name, print_sponsor_name, sponsor_names, sponsor_tags
.global ev_names, ev_places, records_load, records_save, wait_button, menu_backdrop_tick
.global clear_scores, award_medals

; screens
.global title_screen, main_menu, pick_events, records_screen
.global register_players
.global cast_load, cast_put, cast_shrug, metal, stand_palette, stand_put, gang_who
.global event_card, score_card, event_standings, ceremony, event_countdown, event_popup, event_popup_clear

; events
.global ev_badm, ev_arch, ev_fire, ev_kite, ev_penny, ev_dive, ev_sun

; photo album (gallery.s)
.global photo_album, event_plate

; event_card / score_card helpers read these
.global card_stat_labels

; menu.s helpers shared with register.s / cards.s (same bank, jsr/rts)
.global menu_setup, draw_list, list_nav, m_sel, m_count
.global rank_order, rank_medal

; ceremony
.global final_sort, final_table
.global cer_tiles, cer_bg1, cer_bg2, cer_pal, cer_spr, cer_spr_pal, cer_sky
