"""Automated patcher, compiler, localizer, and auditor for ML_Strategy_Vassal (EN + TR)."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys

from warband_ai.constants import (
    ARTIFACTS_DIR_NAME,
    WARBAND_EXPORT_FILENAME,
)

MODULE_SYSTEM_SUBDIR: str = "module_system_raw/mb_warband_module_system_1174_for_-python3-main"
DIST_MOD_SUBDIR: str = "dist/ML_Strategy_Vassal"
PATCH_MARKER: str = "# === ML_STRATEGY_VASSAL_MOD_PATCH ==="
CSV_PATCH_MARKER: str = "#ML_VASSAL_TR_START"

# Custom troop slots for ML AI & Phase 2/3 systems
SLOT_TROOP_ML_PROFILE: int = 250
SLOT_TROOP_ML_SPECIALIZATION: int = 251
SLOT_TROOP_ML_PLAYER_SUGGESTION: int = 252
SLOT_TROOP_ML_TRADE_GOODS: int = 253
SLOT_TROOP_ML_LAST_TRADE_TOWN: int = 254
SLOT_TROOP_ML_ENABLED: int = 256
SLOT_TROOP_ML_LAST_SUPPORT_DAY: int = 257
SLOT_TROOP_ML_ADVICE_REQUESTED: int = 258

PLAYER_START_TOWN: str = "p_town_6"  # Praven
STAGGER_BUCKET_COUNT: int = 8

FRIENDLY_VASSAL_CONFIGS: tuple[dict[str, str | int], ...] = (
    {
        "troop_id": "trp_knight_1_20",
        "raw_id": "knight_1_20",
        "old_name": "Count Montewar",
        "old_short": "Montewar",
        "name": "Lord Kaelen",
        "short": "Kaelen",
    },
    {
        "troop_id": "trp_knight_1_19",
        "raw_id": "knight_1_19",
        "old_name": "Count Despin",
        "old_short": "Despin",
        "name": "Lord Varek",
        "short": "Varek",
    },
    {
        "troop_id": "trp_knight_1_18",
        "raw_id": "knight_1_18",
        "old_name": "Count Rochabarth",
        "old_short": "Rochabarth",
        "name": "Lord Orin",
        "short": "Orin",
    },
    {
        "troop_id": "trp_knight_1_17",
        "raw_id": "knight_1_17",
        "old_name": "Count Rafarch",
        "old_short": "Rafarch",
        "name": "Lord Aldric",
        "short": "Aldric",
    },
)

# Exact English -> Turkish translation map for all custom dialogs
DIALOG_EN_TO_TR: dict[str, str] = {
    "[ML AI] Request troop reinforcements for my warband (Combat Vassal).":
        "[ML AI] Orduma asker destegi gonder (Savas Derebeyi).",
    "[ML AI] Inspect your personal equipment & inventory.":
        "[ML AI] Kisisel ekipmanini ve envanterini incele.",
    "[ML AI] Suggest a specialization path (Combat / Strategy / Trade / Defense).":
        "[ML AI] Uzmanlasma alani oner (Savas / Strateji / Ticaret / Savunma).",
    "[ML AI] Let us review your strategic doctrine on the campaign map.":
        "[ML AI] Haritadaki stratejik doktrinini gozden gecirelim.",
    "As you command, my liege. Which ML strategic doctrine shall guide my campaign decisions?":
        "Emredersiniz efendim. Haritadaki kararlarima hangi ML stratejik doktrini yon versin?",
    "Aggressive: hunt weak targets and besiege enemy castles whenever possible.":
        "Agresif: Firsat buldukca dusman ordularini avla ve zayif kaleleri kusat.",
    "Balanced: weigh attacks, fief defense, recruitment, and supply carefully.":
        "Dengeli: Saldiri, kale savunmasi, asker toplama ve ikmali dengeli yonet.",
    "Defensive: prioritize defending our fiefs and reinforcing my army.":
        "Savunmaci: Topraklarimizi korumaya ve ordumu desteklemeye odaklan.",
    "Keep your current strategy for now.":
        "Simdilik mevcut stratejine devam et.",
    "I value your counsel, my liege. I will weigh your suggestion against my own skills and decide my path.":
        "Oneriniz benim icin degerli efendim. Tavsiyenizi kendi yetenek puanlarimla degerlendirip yoluma karar verecegim.",
    "I suggest focusing on Combat (warfare & martial prowess).":
        "Savas alanina odaklanmani oneririm (savascilik ve orduma asker destegi).",
    "I suggest focusing on Strategy (tactics, leadership & pathfinding).":
        "Strateji alanina odaklanmani oneririm (taktik, liderlik ve yon bulma).",
    "I suggest focusing on Trade (caravan commerce & 30% treasury tax).":
        "Ticaret alanina odaklanmani oneririm (sehirler arasi ticaret ve %30 hazine katkisi).",
    "I suggest focusing on Defense (engineering, surgery & fief garrisons).":
        "Savunma alanina odaklanmani oneririm (muhendislik, cerrahlik ve kale garnizonu yetistirme).",
    "Decide completely on your own.":
        "Tamamen kendi puanlarina gore kendin karar ver.",
}

GAME_MENU_TR_OVERRIDES: dict[str, str] = {
    "mno_ml_quickstart": "[ML AI] Hizli Baslangic: Praven Kralligi + 4 ML Derebeyi (Pusuyu Atla)...",
    "mno_ml_normal_start": "[Native + ML AI] Normal Baslangic: Sifirdan Basla (Tum Lordlar ML AI)...",
}

QUICK_STRING_EN_TO_TR: dict[str, str] = {
    "{s1} needs at least 2 days before sparing more troops.":
        "{s1}, yeniden asker destegi verebilmek icin en az 2 gun beklemeli.",
    "{s1}'s warband is too small right now to spare reinforcements.":
        "{s1} ordusu su an asker destegi verebilmek icin fazla kucuk.",
    "[ML AI] {s1} awaits your counsel on their specialization path! Talk to them on the map.":
        "[ML AI] {s1}, uzmanlasma alani konusunda senin onerini bekliyor! Haritada konusarak tavsiye verebilirsin.",
}

BUILD_PROCESS_SCRIPTS: tuple[str, ...] = (
    "process_init.py",
    "process_global_variables.py",
    "process_strings.py",
    "process_skills.py",
    "process_music.py",
    "process_animations.py",
    "process_meshes.py",
    "process_sounds.py",
    "process_skins.py",
    "process_factions.py",
    "process_particle_sys.py",
    "process_quests.py",
    "process_info_pages.py",
    "process_postfx.py",
    "process_map_icons.py",
    "process_items.py",
    "process_scenes.py",
    "process_troops.py",
    "process_scene_props.py",
    "process_tableau_materials.py",
    "process_presentations.py",
    "process_party_tmps.py",
    "process_parties.py",
    "process_scripts.py",
    "process_mission_tmps.py",
    "process_game_menus.py",
    "process_simple_triggers.py",
    "process_dialogs.py",
)

ID_MODULE_STUBS: tuple[str, ...] = (
    "ID_animations.py",
    "ID_factions.py",
    "ID_info_pages.py",
    "ID_items.py",
    "ID_map_icons.py",
    "ID_menus.py",
    "ID_meshes.py",
    "ID_mission_templates.py",
    "ID_music.py",
    "ID_particle_systems.py",
    "ID_parties.py",
    "ID_party_templates.py",
    "ID_postfx_params.py",
    "ID_presentations.py",
    "ID_quests.py",
    "ID_scene_props.py",
    "ID_scenes.py",
    "ID_scripts.py",
    "ID_skills.py",
    "ID_sounds.py",
    "ID_strings.py",
    "ID_tableau_materials.py",
    "ID_troops.py",
)


def _replace_or_append(file_path: Path, block: str) -> None:
    text = file_path.read_text(encoding="utf-8", errors="ignore")
    if PATCH_MARKER in text:
        text = text.split(PATCH_MARKER, 1)[0].rstrip()
    file_path.write_text(text + "\n\n" + PATCH_MARKER + "\n" + block + "\n", encoding="utf-8")


def _append_csv_block(csv_path: Path, entries: list[str]) -> None:
    if not csv_path.exists():
        return
    lines = csv_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    if CSV_PATCH_MARKER in lines:
        lines = lines[: lines.index(CSV_PATCH_MARKER)]
    lines.append(CSV_PATCH_MARKER)
    lines.extend(entries)
    csv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def patch_module_info(ms_dir: Path, dist_mod_dir: Path) -> None:
    export_str = dist_mod_dir.resolve().as_posix()
    if not export_str.endswith("/"):
        export_str += "/"
    (ms_dir / "module_info.py").write_text(
        f'export_dir = "{export_str}"\n',
        encoding="utf-8",
    )


def patch_module_constants(ms_dir: Path) -> None:
    block = (
        f"slot_troop_ml_profile           = {SLOT_TROOP_ML_PROFILE} # 0=Aggressive, 1=Balanced, 2=Defensive\n"
        f"slot_troop_ml_specialization    = {SLOT_TROOP_ML_SPECIALIZATION} # 0=Combat, 1=Strategy, 2=Trade, 3=Defense\n"
        f"slot_troop_ml_player_suggestion = {SLOT_TROOP_ML_PLAYER_SUGGESTION} # -1=None, 0..3=Suggested domain\n"
        f"slot_troop_ml_trade_goods       = {SLOT_TROOP_ML_TRADE_GOODS} # Carried trade cargo units\n"
        f"slot_troop_ml_last_trade_town   = {SLOT_TROOP_ML_LAST_TRADE_TOWN} # Last town bought from\n"
        f"slot_troop_ml_enabled           = {SLOT_TROOP_ML_ENABLED} # 1=AI controlled by ML brain\n"
        f"slot_troop_ml_last_support_day  = {SLOT_TROOP_ML_LAST_SUPPORT_DAY} # Cooldown day for Combat troop aid\n"
        f"slot_troop_ml_advice_requested  = {SLOT_TROOP_ML_ADVICE_REQUESTED} # 0=not asked, 1=awaiting player, 2=resolved\n"
    )
    _replace_or_append(ms_dir / "module_constants.py", block)


def patch_module_troops(ms_dir: Path) -> None:
    troops_path = ms_dir / "module_troops.py"
    text = troops_path.read_text(encoding="utf-8", errors="ignore")
    for cfg in FRIENDLY_VASSAL_CONFIGS:
        old_sig = f'["{cfg["raw_id"]}", "{cfg["old_name"]}", "{cfg["old_short"]}",'
        new_sig = f'["{cfg["raw_id"]}", "{cfg["name"]}", "{cfg["short"]}",'
        if old_sig in text:
            text = text.replace(old_sig, new_sig, 1)
    troops_path.write_text(text, encoding="utf-8")


def patch_module_scripts(ms_dir: Path, project_root: Path) -> None:
    src_ml_script = project_root / ARTIFACTS_DIR_NAME / WARBAND_EXPORT_FILENAME
    shutil.copy2(src_ml_script, ms_dir / WARBAND_EXPORT_FILENAME)

    scripts_path = ms_dir / "module_scripts.py"
    text = scripts_path.read_text(encoding="utf-8", errors="ignore")

    # Hook lightweight ML lord initializer at end of game_start (works for BOTH Normal & Quick-Start)
    if 'script_ml_vassal_quick_start_setup' in text:
        text = text.replace(
            '      (call_script, "script_ml_vassal_quick_start_setup"),\n',
            '      (call_script, "script_ml_vassal_init_all_lords"),\n',
            1,
        )
        scripts_path.write_text(text, encoding="utf-8")
    else:
        hook_anchor = (
            '      (try_for_range, ":party_no", centers_begin, centers_end),\n'
            '        (party_set_note_available, ":party_no", 1),\n'
            '      (try_end),\n'
            '    ]),'
        )
        hook_replacement = (
            '      (try_for_range, ":party_no", centers_begin, centers_end),\n'
            '        (party_set_note_available, ":party_no", 1),\n'
            '      (try_end),\n'
            '      (call_script, "script_ml_vassal_init_all_lords"),\n'
            '    ]),'
        )
        if 'script_ml_vassal_init_all_lords' not in text and hook_anchor in text:
            text = text.replace(hook_anchor, hook_replacement, 1)
            scripts_path.write_text(text, encoding="utf-8")

    extra_scripts = f'''
from warband_ml_vassal_script import ML_VASSAL_SCRIPTS

scripts.extend(ML_VASSAL_SCRIPTS)

scripts.extend([
  # Runs on EVERY new game (Normal Native start or Quick-Start): enables ML AI on all ~120 Calradia lords
  ("ml_vassal_init_all_lords",
   [
      (assign, "$g_ml_vassal_intro_done", 1),
      (assign, "$g_ml_stagger_bucket", 0),
      (try_for_range, ":any_lord", lords_begin, lords_end),
        (troop_set_slot, ":any_lord", slot_troop_ml_enabled, 1),
        (store_mod, ":init_prof", ":any_lord", 3),
        (troop_set_slot, ":any_lord", slot_troop_ml_profile, ":init_prof"),
        (store_mod, ":init_spec", ":any_lord", 4),
        (troop_set_slot, ":any_lord", slot_troop_ml_specialization, ":init_spec"),
        (troop_set_slot, ":any_lord", slot_troop_ml_player_suggestion, -1),
        (troop_set_slot, ":any_lord", slot_troop_ml_trade_goods, 0),
        (troop_set_slot, ":any_lord", slot_troop_ml_last_trade_town, -1),
        (troop_set_slot, ":any_lord", slot_troop_ml_last_support_day, -10),
        (troop_set_slot, ":any_lord", slot_troop_ml_advice_requested, 0),
      (try_end),
   ]),

  # Runs ONLY when player chooses Quick-Start in start_phase_2_5 menu
  ("ml_vassal_activate_praven_quickstart",
   [
      (faction_set_slot, "fac_player_supporters_faction", slot_faction_state, sfs_active),
      (faction_set_slot, "fac_player_supporters_faction", slot_faction_leader, "trp_player"),
      (faction_set_slot, "fac_player_supporters_faction", slot_faction_culture, "fac_culture_1"),
      (faction_set_color, "fac_player_supporters_faction", 0x3377FF),
      (faction_set_name, "fac_player_supporters_faction", "@Kingdom of Praven"),
      (faction_set_note_available, "fac_player_supporters_faction", 1),
      (assign, "$players_kingdom", "fac_player_supporters_faction"),
      (assign, "$g_player_court", "{PLAYER_START_TOWN}"),
      (assign, "$g_ml_vassal_intro_done", 0),

      (call_script, "script_give_center_to_lord", "{PLAYER_START_TOWN}", "trp_player", 0),
      (party_add_members, "{PLAYER_START_TOWN}", "trp_swadian_infantry", 45),
      (party_add_members, "{PLAYER_START_TOWN}", "trp_swadian_crossbowman", 35),
      (party_add_members, "{PLAYER_START_TOWN}", "trp_swadian_man_at_arms", 20),

      # Lord Kaelen (Balanced / Strategy) -> Haringoth Castle
      (call_script, "script_change_troop_faction", "trp_knight_1_20", "fac_player_supporters_faction"),
      (call_script, "script_give_center_to_lord", "p_castle_35", "trp_knight_1_20", 0),
      (party_add_members, "p_castle_35", "trp_swadian_infantry", 35),
      (party_add_members, "p_castle_35", "trp_swadian_crossbowman", 25),
      (troop_set_slot, "trp_knight_1_20", slot_troop_ml_profile, 1),
      (troop_set_slot, "trp_knight_1_20", slot_troop_ml_specialization, 1),
      (troop_set_slot, "trp_knight_1_20", slot_troop_wealth, 4500),
      (troop_raise_skill, "trp_knight_1_20", skl_tactics, 4),
      (troop_raise_skill, "trp_knight_1_20", skl_pathfinding, 3),
      (troop_raise_skill, "trp_knight_1_20", skl_leadership, 3),
      (call_script, "script_troop_change_relation_with_troop", "trp_knight_1_20", "trp_player", 45),

      # Lord Varek (Aggressive / Combat) -> Tevarin Castle
      (call_script, "script_change_troop_faction", "trp_knight_1_19", "fac_player_supporters_faction"),
      (call_script, "script_give_center_to_lord", "p_castle_23", "trp_knight_1_19", 0),
      (party_add_members, "p_castle_23", "trp_swadian_infantry", 35),
      (party_add_members, "p_castle_23", "trp_swadian_man_at_arms", 20),
      (troop_set_slot, "trp_knight_1_19", slot_troop_ml_profile, 0),
      (troop_set_slot, "trp_knight_1_19", slot_troop_ml_specialization, 0),
      (troop_set_slot, "trp_knight_1_19", slot_troop_wealth, 5000),
      (troop_raise_skill, "trp_knight_1_19", skl_power_strike, 4),
      (troop_raise_skill, "trp_knight_1_19", skl_ironflesh, 4),
      (troop_raise_skill, "trp_knight_1_19", skl_weapon_master, 3),
      (call_script, "script_troop_change_relation_with_troop", "trp_knight_1_19", "trp_player", 40),

      # Lord Orin (Defensive / Trade) -> Ryibelet Castle
      (call_script, "script_change_troop_faction", "trp_knight_1_18", "fac_player_supporters_faction"),
      (call_script, "script_give_center_to_lord", "p_castle_25", "trp_knight_1_18", 0),
      (party_add_members, "p_castle_25", "trp_swadian_crossbowman", 35),
      (party_add_members, "p_castle_25", "trp_swadian_infantry", 25),
      (troop_set_slot, "trp_knight_1_18", slot_troop_ml_profile, 2),
      (troop_set_slot, "trp_knight_1_18", slot_troop_ml_specialization, 2),
      (troop_set_slot, "trp_knight_1_18", slot_troop_wealth, 7500),
      (troop_raise_skill, "trp_knight_1_18", skl_trade, 5),
      (troop_raise_skill, "trp_knight_1_18", skl_inventory_management, 4),
      (troop_raise_skill, "trp_knight_1_18", skl_surgery, 2),
      (call_script, "script_troop_change_relation_with_troop", "trp_knight_1_18", "trp_player", 45),

      # Lord Aldric (Defensive / Defense) -> Vyincourd Castle
      (call_script, "script_change_troop_faction", "trp_knight_1_17", "fac_player_supporters_faction"),
      (call_script, "script_give_center_to_lord", "p_castle_31", "trp_knight_1_17", 0),
      (party_add_members, "p_castle_31", "trp_swadian_infantry", 40),
      (party_add_members, "p_castle_31", "trp_swadian_crossbowman", 30),
      (troop_set_slot, "trp_knight_1_17", slot_troop_ml_profile, 2),
      (troop_set_slot, "trp_knight_1_17", slot_troop_ml_specialization, 3),
      (troop_set_slot, "trp_knight_1_17", slot_troop_wealth, 5500),
      (troop_raise_skill, "trp_knight_1_17", skl_engineer, 4),
      (troop_raise_skill, "trp_knight_1_17", skl_surgery, 4),
      (troop_raise_skill, "trp_knight_1_17", skl_wound_treatment, 3),
      (call_script, "script_troop_change_relation_with_troop", "trp_knight_1_17", "trp_player", 45),

      (call_script, "script_diplomacy_start_war_between_kingdoms", "fac_player_supporters_faction", "fac_kingdom_1", 1),

      # Refresh all Kingdom / Troop / Center notes so Q->Notes shows everything immediately
      (call_script, "script_update_faction_notes", "fac_player_supporters_faction"),
      (call_script, "script_update_faction_notes", "fac_kingdom_1"),
      (call_script, "script_update_troop_notes", "trp_knight_1_20"),
      (call_script, "script_update_troop_notes", "trp_knight_1_19"),
      (call_script, "script_update_troop_notes", "trp_knight_1_18"),
      (call_script, "script_update_troop_notes", "trp_knight_1_17"),
      (call_script, "script_update_center_notes", "p_town_6"),
      (call_script, "script_update_center_notes", "p_castle_35"),
      (call_script, "script_update_center_notes", "p_castle_23"),
      (call_script, "script_update_center_notes", "p_castle_25"),
      (call_script, "script_update_center_notes", "p_castle_31"),
   ]),

  # Perk 1 (COMBAT): Donate +10 soldiers to player's party on request (2-day cooldown)
  ("ml_vassal_donate_troops_to_player",
   [
      (store_script_param, ":lord", 1),
      (store_current_day, ":cur_day"),
      (troop_get_slot, ":last_day", ":lord", slot_troop_ml_last_support_day),
      (store_sub, ":days_passed", ":cur_day", ":last_day"),
      (troop_get_slot, ":vassal_party", ":lord", slot_troop_leaded_party),
      (assign, ":party_size", 0),
      (try_begin),
        (gt, ":vassal_party", 0),
        (party_is_active, ":vassal_party"),
        (party_get_num_companions, ":party_size", ":vassal_party"),
      (try_end),

      (str_store_troop_name, s1, ":lord"),
      (try_begin),
        (lt, ":days_passed", 2),
        (display_message, "@{{s1}} needs at least 2 days before sparing more troops.", 0xFFAA44),
      (else_try),
        (le, ":party_size", 30),
        (display_message, "@{{s1}}'s warband is too small right now to spare reinforcements.", 0xFFAA44),
      (else_try),
        (troop_set_slot, ":lord", slot_troop_ml_last_support_day, ":cur_day"),
        (party_add_members, "p_main_party", "trp_swadian_infantry", 6),
        (party_add_members, "p_main_party", "trp_swadian_man_at_arms", 4),
        (party_remove_members, ":vassal_party", "trp_swadian_infantry", 6),
        (party_remove_members, ":vassal_party", "trp_swadian_man_at_arms", 4),
        (display_log_message, "@[ML_SUPPORT] lord={{s1}} reinforced_player=10", 0x66FF99),
      (try_end),
   ]),

  # Perk 2 (DEFENSE): Train +8 garrison troops daily for weakest friendly castle/town
  ("ml_vassal_train_fief_garrison",
   [
      (store_script_param, ":lord", 1),
      (store_faction_of_troop, ":lord_fac", ":lord"),
      (troop_get_slot, ":spec", ":lord", slot_troop_ml_specialization),
      (troop_get_slot, ":wealth", ":lord", slot_troop_wealth),
      (try_begin),
        (eq, ":spec", 3),
        (ge, ":wealth", 300),
        (assign, ":weakest_center", -1),
        (assign, ":min_garrison", 99999),
        (try_for_range, ":center", walled_centers_begin, walled_centers_end),
          (store_faction_of_party, ":c_fac", ":center"),
          (eq, ":c_fac", ":lord_fac"),
          (party_get_num_companions, ":gar", ":center"),
          (lt, ":gar", ":min_garrison"),
          (assign, ":min_garrison", ":gar"),
          (assign, ":weakest_center", ":center"),
        (try_end),
        (try_begin),
          (gt, ":weakest_center", 0),
          (lt, ":min_garrison", 220),
          (val_sub, ":wealth", 300),
          (troop_set_slot, ":lord", slot_troop_wealth, ":wealth"),
          (party_add_members, ":weakest_center", "trp_swadian_crossbowman", 5),
          (party_add_members, ":weakest_center", "trp_swadian_infantry", 3),
          (try_begin),
            (this_or_next|eq, ":lord_fac", "fac_player_supporters_faction"),
            (eq, "$cheat_mode", 1),
            (str_store_troop_name, s1, ":lord"),
            (str_store_party_name, s2, ":weakest_center"),
            (display_log_message, "@[ML_GARRISON] lord={{s1}} center={{s2}} trained=8", 0x66DDFF),
          (try_end),
        (try_end),
      (try_end),
   ]),

  # Buy troops with personal wealth when recruiting near target village
  ("ml_vassal_perform_recruitment",
   [
      (store_script_param, ":lord", 1),
      (store_script_param, ":vassal_party", 2),
      (store_script_param, ":target_village", 3),

      (party_get_num_companions, ":cur_size", ":vassal_party"),
      (troop_get_slot, ":wealth", ":lord", slot_troop_wealth),
      (store_distance_to_party_from_party, ":dist_v", ":vassal_party", ":target_village"),
      (try_begin),
        (lt, ":cur_size", 95),
        (ge, ":wealth", 250),
        (le, ":dist_v", 12),
        (val_sub, ":wealth", 250),
        (troop_set_slot, ":lord", slot_troop_wealth, ":wealth"),
        (party_add_members, ":vassal_party", "trp_swadian_footman", 4),
        (party_add_members, ":vassal_party", "trp_swadian_crossbowman", 2),
        (store_faction_of_troop, ":lord_fac", ":lord"),
        (try_begin),
          (this_or_next|eq, ":lord_fac", "fac_player_supporters_faction"),
          (eq, "$cheat_mode", 1),
          (str_store_troop_name, s1, ":lord"),
          (assign, reg30, ":wealth"),
          (display_log_message, "@[ML_RECRUIT] lord={{s1}} hired=6 cost=250 gold_left={{reg30}}", 0x99FF99),
        (try_end),
      (try_end),
   ]),

  # Perk 3 (TRADE): Dedicated to TRADE specialists (+ 30% profit tax to player treasury)
  ("ml_vassal_run_trade_ai",
   [
      (store_script_param, ":lord", 1),
      (store_script_param, ":vassal_party", 2),
      (store_script_param, ":lord_faction", 3),
      (store_script_param, ":threat_count", 4),
      (assign, reg0, 0),

      (try_begin),
        (eq, ":threat_count", 0),
        (troop_get_slot, ":spec", ":lord", slot_troop_ml_specialization),
        (troop_get_slot, ":wealth", ":lord", slot_troop_wealth),
        (troop_get_slot, ":cargo", ":lord", slot_troop_ml_trade_goods),

        (assign, ":wants_trade", 0),
        (try_begin),
          (eq, ":spec", 2),
          (assign, ":wants_trade", 1),
        (else_try),
          (gt, ":cargo", 0),
          (assign, ":wants_trade", 1),
        (try_end),

        (try_begin),
          (eq, ":wants_trade", 1),
          (troop_get_slot, ":last_town", ":lord", slot_troop_ml_last_trade_town),
          (assign, ":best_town", -1),
          (assign, ":best_dist", 9999),
          (try_for_range, ":town_no", towns_begin, towns_end),
            (store_faction_of_party, ":town_fac", ":town_no"),
            (store_relation, ":rel", ":lord_faction", ":town_fac"),
            (ge, ":rel", 0),
            (try_begin),
              (gt, ":cargo", 0),
              (neq, ":town_no", ":last_town"),
              (store_distance_to_party_from_party, ":tdist", ":vassal_party", ":town_no"),
              (lt, ":tdist", ":best_dist"),
              (assign, ":best_dist", ":tdist"),
              (assign, ":best_town", ":town_no"),
            (else_try),
              (eq, ":cargo", 0),
              (store_distance_to_party_from_party, ":tdist", ":vassal_party", ":town_no"),
              (lt, ":tdist", ":best_dist"),
              (assign, ":best_dist", ":tdist"),
              (assign, ":best_town", ":town_no"),
            (try_end),
          (try_end),

          (try_begin),
            (gt, ":best_town", 0),
            (party_set_ai_behavior, ":vassal_party", ai_bhvr_travel_to_party),
            (party_set_ai_object, ":vassal_party", ":best_town"),
            (assign, reg0, 1),

            (try_begin),
              (le, ":best_dist", 8),
              (store_skill_level, ":trade_skl", skl_trade, ":lord"),
              (try_begin),
                (eq, ":cargo", 0),
                (ge, ":wealth", 500),
                (val_sub, ":wealth", 500),
                (troop_set_slot, ":lord", slot_troop_wealth, ":wealth"),
                (troop_set_slot, ":lord", slot_troop_ml_trade_goods, 10),
                (troop_set_slot, ":lord", slot_troop_ml_last_trade_town, ":best_town"),
                (try_begin),
                  (this_or_next|eq, ":lord_faction", "fac_player_supporters_faction"),
                  (eq, "$cheat_mode", 1),
                  (str_store_troop_name, s1, ":lord"),
                  (str_store_party_name, s2, ":best_town"),
                  (assign, reg31, ":wealth"),
                  (display_log_message, "@[ML_TRADE] lord={{s1}} op=BUY town={{s2}} cost=500 gold={{reg31}}", 0xFFDD66),
                (try_end),
              (else_try),
                (gt, ":cargo", 0),
                (store_mul, ":skl_bonus", ":trade_skl", 60),
                (store_add, ":revenue", 640, ":skl_bonus"),
                (store_sub, ":profit", ":revenue", 500),
                (assign, ":player_tax", 0),
                (try_begin),
                  (eq, ":lord_faction", "fac_player_supporters_faction"),
                  (gt, ":profit", 0),
                  (store_mul, ":player_tax", ":profit", 30),
                  (val_div, ":player_tax", 100),
                  (troop_add_gold, "trp_player", ":player_tax"),
                  (val_sub, ":revenue", ":player_tax"),
                (try_end),
                (val_add, ":wealth", ":revenue"),
                (troop_set_slot, ":lord", slot_troop_wealth, ":wealth"),
                (troop_set_slot, ":lord", slot_troop_ml_trade_goods, 0),
                (troop_set_slot, ":lord", slot_troop_ml_last_trade_town, ":best_town"),
                (try_begin),
                  (this_or_next|eq, ":lord_faction", "fac_player_supporters_faction"),
                  (eq, "$cheat_mode", 1),
                  (str_store_troop_name, s1, ":lord"),
                  (str_store_party_name, s2, ":best_town"),
                  (assign, reg31, ":profit"),
                  (assign, reg32, ":wealth"),
                  (assign, reg35, ":player_tax"),
                  (display_log_message, "@[ML_TRADE] lord={{s1}} op=SELL town={{s2}} profit={{reg31}} tax={{reg35}} gold={{reg32}}", 0xFFDD66),
                (try_end),
              (try_end),
            (try_end),
          (try_end),
        (try_end),
      (try_end),
   ]),

  # Phase 3: Interactive advice check for player's vassals; autonomous for non-player lords
  ("ml_vassal_autonomous_specialization",
   [
      (store_script_param, ":lord", 1),
      (store_faction_of_troop, ":lord_fac", ":lord"),
      (troop_get_slot, ":advice_state", ":lord", slot_troop_ml_advice_requested),
      (troop_get_slot, ":suggestion", ":lord", slot_troop_ml_player_suggestion),

      (assign, ":can_decide", 1),
      (try_begin),
        (eq, ":lord_fac", "fac_player_supporters_faction"),
        (eq, ":advice_state", 0),
        (eq, ":suggestion", -1),
        (troop_set_slot, ":lord", slot_troop_ml_advice_requested, 1),
        (str_store_troop_name, s1, ":lord"),
        (display_message, "@[ML AI] {{s1}} awaits your counsel on their specialization path! Talk to them on the map.", 0xFFCC66),
        (assign, ":can_decide", 0),
      (else_try),
        (eq, ":lord_fac", "fac_player_supporters_faction"),
        (eq, ":advice_state", 1),
        (eq, ":suggestion", -1),
        (assign, ":can_decide", 0),
      (try_end),

      (try_begin),
        (eq, ":can_decide", 1),
        (troop_get_slot, ":profile", ":lord", slot_troop_ml_profile),
        (troop_get_slot, ":wealth", ":lord", slot_troop_wealth),

        (store_skill_level, ":s_ps", skl_power_strike, ":lord"),
        (store_skill_level, ":s_if", skl_ironflesh, ":lord"),
        (store_skill_level, ":s_wm", skl_weapon_master, ":lord"),
        (store_mul, ":sc_combat", ":s_ps", 2),
        (val_add, ":sc_combat", ":s_if"),
        (val_add, ":sc_combat", ":s_wm"),
        (try_begin),
          (eq, ":profile", 0),
          (val_add, ":sc_combat", 3),
        (try_end),
        (try_begin),
          (eq, ":suggestion", 0),
          (val_add, ":sc_combat", 5),
        (try_end),

        (store_skill_level, ":s_tac", skl_tactics, ":lord"),
        (store_skill_level, ":s_pf", skl_pathfinding, ":lord"),
        (store_skill_level, ":s_ldr", skl_leadership, ":lord"),
        (store_mul, ":sc_strategy", ":s_tac", 2),
        (val_add, ":sc_strategy", ":s_pf"),
        (val_add, ":sc_strategy", ":s_ldr"),
        (try_begin),
          (eq, ":profile", 1),
          (val_add, ":sc_strategy", 3),
        (try_end),
        (try_begin),
          (eq, ":suggestion", 1),
          (val_add, ":sc_strategy", 5),
        (try_end),

        (store_skill_level, ":s_trd", skl_trade, ":lord"),
        (store_skill_level, ":s_inv", skl_inventory_management, ":lord"),
        (store_mul, ":sc_trade", ":s_trd", 3),
        (val_add, ":sc_trade", ":s_inv"),
        (try_begin),
          (lt, ":wealth", 1200),
          (val_add, ":sc_trade", 3),
        (try_end),
        (try_begin),
          (eq, ":suggestion", 2),
          (val_add, ":sc_trade", 5),
        (try_end),

        (store_skill_level, ":s_eng", skl_engineer, ":lord"),
        (store_skill_level, ":s_srg", skl_surgery, ":lord"),
        (store_skill_level, ":s_wt", skl_wound_treatment, ":lord"),
        (store_mul, ":sc_defense", ":s_eng", 2),
        (val_add, ":sc_defense", ":s_srg"),
        (val_add, ":sc_defense", ":s_wt"),
        (try_begin),
          (eq, ":profile", 2),
          (val_add, ":sc_defense", 3),
        (try_end),
        (try_begin),
          (eq, ":suggestion", 3),
          (val_add, ":sc_defense", 5),
        (try_end),

        (assign, ":best_spec", 0),
        (assign, ":best_sc", ":sc_combat"),
        (try_begin),
          (gt, ":sc_strategy", ":best_sc"),
          (assign, ":best_sc", ":sc_strategy"),
          (assign, ":best_spec", 1),
        (try_end),
        (try_begin),
          (gt, ":sc_trade", ":best_sc"),
          (assign, ":best_sc", ":sc_trade"),
          (assign, ":best_spec", 2),
        (try_end),
        (try_begin),
          (gt, ":sc_defense", ":best_sc"),
          (assign, ":best_sc", ":sc_defense"),
          (assign, ":best_spec", 3),
        (try_end),

        (troop_set_slot, ":lord", slot_troop_ml_specialization, ":best_spec"),

        (try_begin),
          (eq, ":best_spec", 0),
          (lt, ":s_ps", 10),
          (troop_raise_skill, ":lord", skl_power_strike, 1),
        (else_try),
          (eq, ":best_spec", 1),
          (lt, ":s_tac", 10),
          (troop_raise_skill, ":lord", skl_tactics, 1),
        (else_try),
          (eq, ":best_spec", 2),
          (lt, ":s_trd", 10),
          (troop_raise_skill, ":lord", skl_trade, 1),
        (else_try),
          (eq, ":best_spec", 3),
          (lt, ":s_srg", 10),
          (troop_raise_skill, ":lord", skl_surgery, 1),
        (try_end),

        (try_begin),
          (this_or_next|eq, ":lord_fac", "fac_player_supporters_faction"),
          (eq, "$cheat_mode", 1),
          (str_store_troop_name, s1, ":lord"),
          (assign, reg33, ":best_spec"),
          (assign, reg34, ":suggestion"),
          (display_log_message, "@[ML_SPEC] lord={{s1}} chosen={{reg33}} suggested={{reg34}}", 0xCC99FF),
        (try_end),
      (try_end),
   ]),
])
'''
    _replace_or_append(scripts_path, extra_scripts)


def patch_module_dialogs(ms_dir: Path) -> None:
    dialogs_block = '''
dialogs.insert(0, [anyone | plyr, "lord_talk",
  [
    (eq, "$g_talk_troop_faction", "fac_player_supporters_faction"),
    (troop_slot_eq, "$g_talk_troop", slot_troop_ml_specialization, 0),
  ],
  "[ML AI] Request troop reinforcements for my warband (Combat Vassal).",
  "lord_pretalk",
  [
    (call_script, "script_ml_vassal_donate_troops_to_player", "$g_talk_troop"),
  ]])

dialogs.insert(1, [anyone | plyr, "lord_talk",
  [
    (eq, "$g_talk_troop_faction", "fac_player_supporters_faction"),
  ],
  "[ML AI] Inspect your personal equipment & inventory.",
  "lord_pretalk",
  [
    (change_screen_equip_other, "$g_talk_troop"),
  ]])

dialogs.insert(2, [anyone | plyr, "lord_talk",
  [
    (eq, "$g_talk_troop_faction", "fac_player_supporters_faction"),
  ],
  "[ML AI] Suggest a specialization path (Combat / Strategy / Trade / Defense).",
  "ml_vassal_spec_menu",
  []])

dialogs.insert(3, [anyone | plyr, "lord_talk",
  [
    (eq, "$g_talk_troop_faction", "fac_player_supporters_faction"),
  ],
  "[ML AI] Let us review your strategic doctrine on the campaign map.",
  "ml_vassal_doctrine_menu",
  []])

dialogs.extend([
  [anyone, "ml_vassal_doctrine_menu",
   [],
   "As you command, my liege. Which ML strategic doctrine shall guide my campaign decisions?",
   "ml_vassal_doctrine_choice",
   []],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Aggressive: hunt weak targets and besiege enemy castles whenever possible.",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_profile, 0),
     (display_log_message, "@[ML_VASSAL] Doctrine changed by player to AGGRESSIVE (0).", 0xFF6644),
   ]],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Balanced: weigh attacks, fief defense, recruitment, and supply carefully.",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_profile, 1),
     (display_log_message, "@[ML_VASSAL] Doctrine changed by player to BALANCED (1).", 0x44CCFF),
   ]],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Defensive: prioritize defending our fiefs and reinforcing my army.",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_profile, 2),
     (display_log_message, "@[ML_VASSAL] Doctrine changed by player to DEFENSIVE (2).", 0x44FF88),
   ]],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Keep your current strategy for now.",
   "lord_pretalk",
   []],

  [anyone, "ml_vassal_spec_menu",
   [],
   "I value your counsel, my liege. I will weigh your suggestion against my own skills and decide my path.",
   "ml_vassal_spec_choice",
   []],

  [anyone | plyr, "ml_vassal_spec_choice",
   [],
   "I suggest focusing on Combat (warfare & martial prowess).",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_player_suggestion, 0),
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_advice_requested, 2),
     (call_script, "script_ml_vassal_autonomous_specialization", "$g_talk_troop"),
   ]],

  [anyone | plyr, "ml_vassal_spec_choice",
   [],
   "I suggest focusing on Strategy (tactics, leadership & pathfinding).",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_player_suggestion, 1),
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_advice_requested, 2),
     (call_script, "script_ml_vassal_autonomous_specialization", "$g_talk_troop"),
   ]],

  [anyone | plyr, "ml_vassal_spec_choice",
   [],
   "I suggest focusing on Trade (caravan commerce & 30% treasury tax).",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_player_suggestion, 2),
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_advice_requested, 2),
     (call_script, "script_ml_vassal_autonomous_specialization", "$g_talk_troop"),
   ]],

  [anyone | plyr, "ml_vassal_spec_choice",
   [],
   "I suggest focusing on Defense (engineering, surgery & fief garrisons).",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_player_suggestion, 3),
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_advice_requested, 2),
     (call_script, "script_ml_vassal_autonomous_specialization", "$g_talk_troop"),
   ]],

  [anyone | plyr, "ml_vassal_spec_choice",
   [],
   "Decide completely on your own.",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_player_suggestion, -1),
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_advice_requested, 2),
     (call_script, "script_ml_vassal_autonomous_specialization", "$g_talk_troop"),
   ]],
])
'''
    _replace_or_append(ms_dir / "module_dialogs.py", dialogs_block)


def patch_module_simple_triggers(ms_dir: Path) -> None:
    trigger_block = f'''
simple_triggers.extend([
  # One-shot spawn for Quick-Start mode ONLY ($g_ml_vassal_intro_done == 0)
  (0.1,
   [
      (eq, "$g_ml_vassal_intro_done", 0),
      (assign, "$g_ml_vassal_intro_done", 1),
      (party_relocate_near_party, "p_main_party", "{PLAYER_START_TOWN}", 2),
      (party_add_members, "p_main_party", "trp_swadian_footman", 20),
      (party_add_members, "p_main_party", "trp_swadian_man_at_arms", 10),
      (party_add_members, "p_main_party", "trp_swadian_crossbowman", 10),
      (troop_add_gold, "trp_player", 5000),

      # Lord Kaelen (Strategy) @ Haringoth Castle
      (troop_get_slot, ":p1", "trp_knight_1_20", slot_troop_leaded_party),
      (try_begin),
        (this_or_next|le, ":p1", 0),
        (neg|party_is_active, ":p1"),
        (call_script, "script_create_kingdom_hero_party", "trp_knight_1_20", "p_castle_35"),
        (troop_get_slot, ":p1", "trp_knight_1_20", slot_troop_leaded_party),
      (try_end),
      (try_begin),
        (gt, ":p1", 0),
        (party_is_active, ":p1"),
        (party_relocate_near_party, ":p1", "p_castle_35", 2),
        (party_add_members, ":p1", "trp_swadian_infantry", 25),
        (party_add_members, ":p1", "trp_swadian_crossbowman", 15),
        (party_add_members, ":p1", "trp_swadian_man_at_arms", 15),
      (try_end),

      # Lord Varek (Combat) @ Tevarin Castle
      (troop_get_slot, ":p2", "trp_knight_1_19", slot_troop_leaded_party),
      (try_begin),
        (this_or_next|le, ":p2", 0),
        (neg|party_is_active, ":p2"),
        (call_script, "script_create_kingdom_hero_party", "trp_knight_1_19", "p_castle_23"),
        (troop_get_slot, ":p2", "trp_knight_1_19", slot_troop_leaded_party),
      (try_end),
      (try_begin),
        (gt, ":p2", 0),
        (party_is_active, ":p2"),
        (party_relocate_near_party, ":p2", "p_castle_23", 2),
        (party_add_members, ":p2", "trp_swadian_man_at_arms", 25),
        (party_add_members, ":p2", "trp_swadian_knight", 10),
        (party_add_members, ":p2", "trp_swadian_infantry", 20),
      (try_end),

      # Lord Orin (Trade) @ Ryibelet Castle
      (troop_get_slot, ":p3", "trp_knight_1_18", slot_troop_leaded_party),
      (try_begin),
        (this_or_next|le, ":p3", 0),
        (neg|party_is_active, ":p3"),
        (call_script, "script_create_kingdom_hero_party", "trp_knight_1_18", "p_castle_25"),
        (troop_get_slot, ":p3", "trp_knight_1_18", slot_troop_leaded_party),
      (try_end),
      (try_begin),
        (gt, ":p3", 0),
        (party_is_active, ":p3"),
        (party_relocate_near_party, ":p3", "p_castle_25", 2),
        (party_add_members, ":p3", "trp_swadian_crossbowman", 25),
        (party_add_members, ":p3", "trp_swadian_infantry", 20),
        (party_add_members, ":p3", "trp_swadian_man_at_arms", 10),
      (try_end),

      # Lord Aldric (Defense) @ Vyincourd Castle
      (troop_get_slot, ":p4", "trp_knight_1_17", slot_troop_leaded_party),
      (try_begin),
        (this_or_next|le, ":p4", 0),
        (neg|party_is_active, ":p4"),
        (call_script, "script_create_kingdom_hero_party", "trp_knight_1_17", "p_castle_31"),
        (troop_get_slot, ":p4", "trp_knight_1_17", slot_troop_leaded_party),
      (try_end),
      (try_begin),
        (gt, ":p4", 0),
        (party_is_active, ":p4"),
        (party_relocate_near_party, ":p4", "p_castle_31", 2),
        (party_add_members, ":p4", "trp_swadian_infantry", 30),
        (party_add_members, ":p4", "trp_swadian_crossbowman", 25),
      (try_end),

      (display_log_message, "@[ML_VASSAL] Full Calradia ML v2 Active! All ~120 lords run staggered ML AI + Kingdom Perks.", 0x44FF88),
   ]),

  # Every 24 hours: specialization / advice check + Defense garrison training
  (24,
   [
      (try_for_range, ":lord", lords_begin, lords_end),
        (troop_slot_eq, ":lord", slot_troop_ml_enabled, 1),
        (call_script, "script_ml_vassal_autonomous_specialization", ":lord"),
        (call_script, "script_ml_vassal_train_fief_garrison", ":lord"),
      (try_end),
   ]),

  # Every 1 in-game hour: Staggered (1/8 of Calradia lords per hour -> 0 FPS drop)
  (1,
   [
      (store_current_day, ":cur_day"),
      (val_add, "$g_ml_stagger_bucket", 1),
      (val_mod, "$g_ml_stagger_bucket", {STAGGER_BUCKET_COUNT}),

      (try_for_range, ":lord", lords_begin, lords_end),
        (store_mod, ":lord_bucket", ":lord", {STAGGER_BUCKET_COUNT}),
        (eq, ":lord_bucket", "$g_ml_stagger_bucket"),
        (troop_slot_eq, ":lord", slot_troop_ml_enabled, 1),
        (store_faction_of_troop, ":lord_faction", ":lord"),
        (troop_get_slot, ":vassal_party", ":lord", slot_troop_leaded_party),
        (gt, ":vassal_party", 0),
        (party_is_active, ":vassal_party"),
        (party_get_battle_opponent, ":in_battle", ":vassal_party"),
        (lt, ":in_battle", 0),

        (party_get_num_companions, ":total_troops", ":vassal_party"),
        (assign, ":wounded_troops", 0),
        (party_get_num_companion_stacks, ":num_stacks", ":vassal_party"),
        (try_for_range, ":stack_idx", 0, ":num_stacks"),
          (party_stack_get_num_wounded, ":stack_wounded", ":vassal_party", ":stack_idx"),
          (val_add, ":wounded_troops", ":stack_wounded"),
        (try_end),
        (store_sub, ":healthy_troops", ":total_troops", ":wounded_troops"),
        (val_max, ":healthy_troops", 1),

        (store_mul, reg1, ":healthy_troops", 1000),
        (val_div, reg1, 120),
        (val_clamp, reg1, 0, 1000),

        (store_mul, reg2, ":wounded_troops", 1000),
        (assign, ":denom_troops", ":total_troops"),
        (val_max, ":denom_troops", 1),
        (val_div, reg2, ":denom_troops"),
        (val_clamp, reg2, 0, 1000),

        (assign, reg3, 750),

        (troop_get_slot, ":wealth", ":lord", slot_troop_wealth),
        (store_div, reg4, ":wealth", 10),
        (val_clamp, reg4, 0, 1000),

        (party_get_morale, ":morale", ":vassal_party"),
        (store_mul, reg5, ":morale", 10),
        (val_clamp, reg5, 0, 1000),

        (assign, ":leader_party", "p_main_party"),
        (try_begin),
          (neq, ":lord_faction", "fac_player_supporters_faction"),
          (faction_get_slot, ":fac_leader", ":lord_faction", slot_faction_leader),
          (try_begin),
            (gt, ":fac_leader", 0),
            (troop_get_slot, ":lp", ":fac_leader", slot_troop_leaded_party),
            (gt, ":lp", 0),
            (party_is_active, ":lp"),
            (assign, ":leader_party", ":lp"),
          (try_end),
        (try_end),

        (store_distance_to_party_from_party, ":dist_leader", ":vassal_party", ":leader_party"),
        (store_mul, reg6, ":dist_leader", 1000),
        (val_div, reg6, 140),
        (val_clamp, reg6, 0, 1000),

        (party_get_battle_opponent, ":leader_opp", ":leader_party"),
        (try_begin),
          (ge, ":leader_opp", 0),
          (assign, reg7, 1000),
        (else_try),
          (assign, reg7, 0),
        (try_end),

        (assign, ":target_enemy_castle", "p_castle_31"),
        (assign, ":target_friendly_fief", "{PLAYER_START_TOWN}"),
        (assign, ":target_enemy_party", ":leader_party"),
        (assign, ":target_village", "p_village_3"),
        (assign, ":rest_town", "{PLAYER_START_TOWN}"),
        (assign, ":best_castle_str", 99999),
        (assign, ":best_castle_dist", 140),
        (assign, ":threat_count", 0),
        (assign, ":fief_count", 0),

        (assign, ":best_castle_score", 99999),
        (try_for_range, ":center", walled_centers_begin, walled_centers_end),
          (store_faction_of_party, ":center_fac", ":center"),
          (try_begin),
            (eq, ":center_fac", ":lord_faction"),
            (val_add, ":fief_count", 1),
            (assign, ":rest_town", ":center"),
            (party_get_slot, ":besieger", ":center", slot_center_is_besieged_by),
            (try_begin),
              (ge, ":besieger", 0),
              (val_add, ":threat_count", 1),
              (assign, ":target_friendly_fief", ":center"),
            (try_end),
          (else_try),
            (store_relation, ":rel", ":lord_faction", ":center_fac"),
            (lt, ":rel", 0),
            (party_get_num_companions, ":garrison", ":center"),
            (store_distance_to_party_from_party, ":cdist", ":vassal_party", ":center"),
            (store_mul, ":dist_pen", ":cdist", 2),
            (store_add, ":cscore", ":garrison", ":dist_pen"),
            (try_begin),
              (lt, ":cscore", ":best_castle_score"),
              (assign, ":best_castle_score", ":cscore"),
              (assign, ":best_castle_str", ":garrison"),
              (assign, ":target_enemy_castle", ":center"),
              (assign, ":best_castle_dist", ":cdist"),
            (try_end),
          (try_end),
        (try_end),

        (assign, ":nearest_enemy_dist", 140),
        (assign, ":nearest_enemy_str", 60),
        (store_mul, ":max_winnable_str", ":healthy_troops", 115),
        (val_div, ":max_winnable_str", 100),
        (assign, ":found_winnable", 0),
        (try_for_range, ":other_lord", lords_begin, lords_end),
          (store_faction_of_troop, ":other_fac", ":other_lord"),
          (store_relation, ":rel_enemy", ":lord_faction", ":other_fac"),
          (lt, ":rel_enemy", 0),
          (troop_get_slot, ":enemy_party", ":other_lord", slot_troop_leaded_party),
          (gt, ":enemy_party", 0),
          (party_is_active, ":enemy_party"),
          (store_distance_to_party_from_party, ":edist", ":vassal_party", ":enemy_party"),
          (party_get_num_companions, ":estr", ":enemy_party"),
          (try_begin),
            (le, ":estr", ":max_winnable_str"),
            (try_begin),
              (this_or_next|eq, ":found_winnable", 0),
              (lt, ":edist", ":nearest_enemy_dist"),
              (assign, ":found_winnable", 1),
              (assign, ":nearest_enemy_dist", ":edist"),
              (assign, ":target_enemy_party", ":enemy_party"),
              (assign, ":nearest_enemy_str", ":estr"),
            (try_end),
          (else_try),
            (eq, ":found_winnable", 0),
            (lt, ":edist", ":nearest_enemy_dist"),
            (assign, ":nearest_enemy_dist", ":edist"),
            (assign, ":target_enemy_party", ":enemy_party"),
            (assign, ":nearest_enemy_str", ":estr"),
          (try_end),
        (try_end),

        (val_max, ":fief_count", 1),
        (store_mul, reg8, ":threat_count", 1000),
        (val_div, reg8, ":fief_count"),
        (val_clamp, reg8, 0, 1000),

        (store_mul, reg9, ":nearest_enemy_str", 500),
        (val_div, reg9, ":healthy_troops"),
        (val_clamp, reg9, 0, 1000),

        (store_mul, reg10, ":nearest_enemy_dist", 1000),
        (val_div, reg10, 140),
        (val_clamp, reg10, 0, 1000),

        (store_mul, reg11, ":best_castle_str", 500),
        (val_div, reg11, ":healthy_troops"),
        (val_clamp, reg11, 0, 1000),

        (store_mul, reg12, ":best_castle_dist", 1000),
        (val_div, reg12, 140),
        (val_clamp, reg12, 0, 1000),

        (call_script, "script_ml_vassal_run_trade_ai", ":lord", ":vassal_party", ":lord_faction", ":threat_count"),
        (assign, ":did_trade", reg0),

        (troop_get_slot, ":profile_id", ":lord", slot_troop_ml_profile),
        (assign, ":chosen_action", 5),
        (try_begin),
          (eq, ":did_trade", 0),
          (call_script, "script_ml_vassal_apply_strategy_decision",
            ":vassal_party", ":profile_id",
            ":target_enemy_castle", ":target_friendly_fief",
            ":target_enemy_party", ":target_village", ":rest_town"),
          (assign, ":chosen_action", reg0),
          (store_mul, ":danger_str", ":healthy_troops", 135),
          (val_div, ":danger_str", 100),
          (try_begin),
            (eq, ":chosen_action", 3),
            (gt, ":nearest_enemy_str", ":danger_str"),
            (assign, ":chosen_action", 5),
            (party_set_ai_behavior, ":vassal_party", ai_bhvr_travel_to_party),
            (party_set_ai_object, ":vassal_party", ":rest_town"),
          (try_end),
          (try_begin),
            (eq, ":chosen_action", 4),
            (call_script, "script_ml_vassal_perform_recruitment", ":lord", ":vassal_party", ":target_village"),
          (try_end),
        (try_end),

        (try_begin),
          (this_or_next|eq, ":lord_faction", "fac_player_supporters_faction"),
          (eq, "$cheat_mode", 1),
          (str_store_troop_name, s1, ":lord"),
          (assign, reg20, ":cur_day"),
          (assign, reg21, ":profile_id"),
          (assign, reg22, ":healthy_troops"),
          (assign, reg23, ":total_troops"),
          (assign, reg24, ":wealth"),
          (assign, reg25, ":morale"),
          (assign, reg26, ":chosen_action"),
          (display_log_message, "@[ML_VASSAL] lord={{s1}} day={{reg20}} profile={{reg21}} healthy={{reg22}} total={{reg23}} gold={{reg24}} morale={{reg25}} action={{reg26}}", 0x88CCFF),
        (try_end),
      (try_end),
   ]),
])
'''
    _replace_or_append(ms_dir / "module_simple_triggers.py", trigger_block)


def patch_module_game_menus(ms_dir: Path) -> None:
    menus_path = ms_dir / "module_game_menus.py"
    text = menus_path.read_text(encoding="utf-8", errors="ignore")

    start_marker = '  ("start_phase_2_5",mnf_disable_all_keys,'
    end_marker = '  ("start_phase_3",mnf_disable_all_keys,'
    if start_marker in text and end_marker in text:
        before, rest = text.split(start_marker, 1)
        _, after = rest.split(end_marker, 1)
        new_menu = (
            '  ("start_phase_2_5",mnf_disable_all_keys,\n'
            '    "{!}{s16}",\n'
            '    "none",\n'
            '    [\n'
            '      (str_store_party_name, s1, "$g_starting_town"),\n'
            '      (str_store_string, s16, "$g_journey_string"),\n'
            '    ],\n'
            '    [\n'
            '      ("ml_quickstart",[], "[ML AI] Quick-Start: Rule Praven with 4 ML Vassals (Skip Ambush)...",\n'
            '       [\n'
            '         (call_script, "script_ml_vassal_activate_praven_quickstart"),\n'
            f'         (assign, "$current_town", "{PLAYER_START_TOWN}"),\n'
            f'         (assign, "$g_starting_town", "{PLAYER_START_TOWN}"),\n'
            f'         (party_relocate_near_party, "p_main_party", "{PLAYER_START_TOWN}", 2),\n'
            '         (change_screen_return),\n'
            '       ]),\n'
            '      ("ml_normal_start",[], "[Native + ML AI] Normal Start: Begin from scratch (All Lords use ML AI)...",\n'
            '       [\n'
            '         (jump_to_menu, "mnu_start_phase_3"),\n'
            '       ]),\n'
            '    ]\n'
            '  ),\n\n\n'
        )
        menus_path.write_text(before + new_menu + end_marker + after, encoding="utf-8")


def patch_tr_localization(dist_mod_dir: Path) -> dict[str, int]:
    """Generate official Turkish CSV overrides while keeping English as default."""
    tr_dir = dist_mod_dir / "languages" / "tr"
    counts = {"troops": 0, "dialogs": 0, "menus": 0, "quick_strings": 0}

    # 1) troops.csv
    tr_troops = tr_dir / "troops.csv"
    if tr_troops.exists():
        lines = tr_troops.read_text(encoding="utf-8", errors="ignore").splitlines()
        overrides: dict[str, str] = {}
        for cfg in FRIENDLY_VASSAL_CONFIGS:
            tid = str(cfg["troop_id"])
            overrides[f"{tid}|"] = f'{tid}|{cfg["name"]}'
            overrides[f"{tid}_pl|"] = f'{tid}_pl|{cfg["short"]}'
        updated = []
        for line in lines:
            rep = line
            for pref, new_line in overrides.items():
                if line.startswith(pref):
                    rep = new_line
                    counts["troops"] += 1
                    break
            updated.append(rep)
        tr_troops.write_text("\n".join(updated) + "\n", encoding="utf-8")

    # 2) dialogs.csv (match exact compiled dlga_ IDs from conversation.txt)
    conv_path = dist_mod_dir / "conversation.txt"
    dialog_entries: list[str] = []
    if conv_path.exists():
        for line in conv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = line.split(" ")
            if not parts or not parts[0].startswith("dlga_"):
                continue
            dlga_id = parts[0]
            for en_text, tr_text in DIALOG_EN_TO_TR.items():
                en_encoded = en_text.replace(" ", "_")
                if en_encoded in line:
                    dialog_entries.append(f"{dlga_id}|{tr_text}")
                    counts["dialogs"] += 1
                    break
    _append_csv_block(tr_dir / "dialogs.csv", dialog_entries)

    # 3) game_menus.csv
    menu_entries = [f"{k}|{v}" for k, v in GAME_MENU_TR_OVERRIDES.items()]
    counts["menus"] = len(menu_entries)
    _append_csv_block(tr_dir / "game_menus.csv", menu_entries)

    # 4) quick_strings.csv (match exact qstr_ IDs from quick_strings.txt)
    qs_path = dist_mod_dir / "quick_strings.txt"
    qs_entries: list[str] = []
    if qs_path.exists():
        for line in qs_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = line.split(" ", 1)
            if len(parts) < 2 or not parts[0].startswith("qstr_"):
                continue
            q_id, q_val = parts[0], parts[1].replace("_", " ").strip()
            for en_text, tr_text in QUICK_STRING_EN_TO_TR.items():
                if q_val == en_text:
                    qs_entries.append(f"{q_id}|{tr_text}")
                    counts["quick_strings"] += 1
                    break
    _append_csv_block(tr_dir / "quick_strings.csv", qs_entries)
    return counts


def _ensure_id_stubs(ms_dir: Path) -> None:
    for stub in ID_MODULE_STUBS:
        p = ms_dir / stub
        if not p.exists():
            p.write_text("", encoding="utf-8")


def compile_module(ms_dir: Path) -> list[str]:
    """Run two-pass Module System compilation and collect all pass-2 warnings."""
    _ensure_id_stubs(ms_dir)
    warnings: list[str] = []
    for pass_idx in (1, 2):
        for script_name in BUILD_PROCESS_SCRIPTS:
            res = subprocess.run(
                [sys.executable, script_name],
                cwd=str(ms_dir),
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode != 0 and pass_idx == 2:
                raise RuntimeError(
                    f"Failed running {script_name} (pass {pass_idx}): {res.stderr or res.stdout}"
                )
            if pass_idx == 2:
                combined = (res.stdout + "\n" + res.stderr).splitlines()
                for line in combined:
                    low = line.lower()
                    if any(tok in low for tok in ("warning", "error", "unrecognized", "unable")):
                        warnings.append(f"[{script_name}] {line.strip()}")
    return warnings


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    ms_dir = project_root / MODULE_SYSTEM_SUBDIR
    dist_mod_dir = project_root / DIST_MOD_SUBDIR

    patch_module_info(ms_dir, dist_mod_dir)
    patch_module_constants(ms_dir)
    patch_module_troops(ms_dir)
    patch_module_scripts(ms_dir, project_root)
    patch_module_dialogs(ms_dir)
    patch_module_simple_triggers(ms_dir)
    patch_module_game_menus(ms_dir)
    warnings = compile_module(ms_dir)
    tr_counts = patch_tr_localization(dist_mod_dir)

    print(f"Compiled ML_Strategy_Vassal (EN + TR) into: {dist_mod_dir}")
    print(f"Turkish localization synced: {tr_counts}")
    print(f"Pass-2 compiler warnings/errors found: {len(warnings)}")
    for w in warnings[:20]:
        print(" ", w)


if __name__ == "__main__":
    main()
