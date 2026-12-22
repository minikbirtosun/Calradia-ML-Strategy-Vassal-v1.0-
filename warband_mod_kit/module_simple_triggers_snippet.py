# Paste this trigger into `simple_triggers = [...]` in `module_simple_triggers.py`.
# Runs every 4 in-game hours for every vassal serving the player's kingdom.
# Requires `slot_troop_ml_profile = 250` in `module_constants.py` and
# `ML_VASSAL_SCRIPTS` appended to `module_scripts.py`.

ML_VASSAL_SIMPLE_TRIGGER = (
  4,
  [
    (try_for_range, ":lord", active_npcs_begin, active_npcs_end),
      (store_faction_of_troop, ":lord_faction", ":lord"),
      (eq, ":lord_faction", "fac_player_supporters_faction"),
      (troop_get_slot, ":vassal_party", ":lord", slot_troop_leaded_party),
      (gt, ":vassal_party", 0),
      (party_is_active, ":vassal_party"),
      (party_get_battle_opponent, ":in_battle", ":vassal_party"),
      (lt, ":in_battle", 0),

      # --- 1) Extract 12 fixed-point (0..1000) campaign features into reg1..reg12 ---
      (party_get_num_companions, ":total_troops", ":vassal_party"),
      (party_get_num_wounded, ":wounded_troops", ":vassal_party"),
      (store_sub, ":healthy_troops", ":total_troops", ":wounded_troops"),
      (val_max, ":healthy_troops", 1),

      # reg1: healthy_troops / 120 * 1000
      (store_mul, reg1, ":healthy_troops", 1000),
      (val_div, reg1, 120),
      (val_clamp, reg1, 0, 1000),

      # reg2: wounded_ratio * 1000
      (store_mul, reg2, ":wounded_troops", 1000),
      (val_max, ":total_troops", 1),
      (val_div, reg2, ":total_troops"),
      (val_clamp, reg2, 0, 1000),

      # reg3: food_ratio (placeholder proxy from party wealth/morale in Native)
      (assign, reg3, 750),

      # reg4: gold_ratio (troop_slot_wealth / 10000 * 1000)
      (troop_get_slot, ":wealth", ":lord", slot_troop_wealth),
      (store_div, reg4, ":wealth", 10),
      (val_clamp, reg4, 0, 1000),

      # reg5: morale_ratio (party_get_morale is 0..100 -> *10)
      (party_get_morale, ":morale", ":vassal_party"),
      (store_mul, reg5, ":morale", 10),
      (val_clamp, reg5, 0, 1000),

      # reg6: dist_to_player / 140 * 1000
      (store_distance_to_party_from_party, ":dist_player", ":vassal_party", "p_main_party"),
      (store_mul, reg6, ":dist_player", 1000),
      (val_div, reg6, 140),
      (val_clamp, reg6, 0, 1000),

      # reg7: player_needs_help (1000 if player is in battle, else 0)
      (party_get_battle_opponent, ":player_opp", "p_main_party"),
      (try_begin),
        (ge, ":player_opp", 0),
        (assign, reg7, 1000),
      (else_try),
        (assign, reg7, 0),
      (try_end),

      # Defaults for nearest targets
      (assign, ":target_enemy_castle", "p_castle_1"),
      (assign, ":target_friendly_fief", "p_town_1"),
      (assign, ":target_enemy_party", "p_main_party"),
      (assign, ":target_village", "p_village_1"),
      (assign, ":rest_town", "p_town_1"),
      (assign, ":best_castle_strength", 99999),
      (assign, ":best_castle_dist", 140),
      (assign, ":threat_count", 0),
      (assign, ":fief_count", 0),

      # Scan walled centers for weakest enemy castle and threatened friendly fief
      (try_for_range, ":center", walled_centers_begin, walled_centers_end),
        (store_faction_of_party, ":center_fac", ":center"),
        (try_begin),
          (eq, ":center_fac", "fac_player_supporters_faction"),
          (val_add, ":fief_count", 1),
          (assign, ":rest_town", ":center"),
          (party_get_slot, ":besieger", ":center", slot_center_is_besieged_by),
          (try_begin),
            (ge, ":besieger", 0),
            (val_add, ":threat_count", 1),
            (assign, ":target_friendly_fief", ":center"),
          (try_end),
        (else_try),
          (store_relation, ":rel", "fac_player_supporters_faction", ":center_fac"),
          (lt, ":rel", 0),
          (party_get_num_companions, ":garrison", ":center"),
          (try_begin),
            (lt, ":garrison", ":best_castle_strength"),
            (assign, ":best_castle_strength", ":garrison"),
            (assign, ":target_enemy_castle", ":center"),
            (store_distance_to_party_from_party, ":best_castle_dist", ":vassal_party", ":center"),
          (try_end),
        (try_end),
      (try_end),

      # reg8: friendly_fief_threat_ratio
      (val_max, ":fief_count", 1),
      (store_mul, reg8, ":threat_count", 1000),
      (val_div, reg8, ":fief_count"),
      (val_clamp, reg8, 0, 1000),

      # reg9 & reg10: nearest enemy party (simplified fallback values)
      (assign, reg9, 500),
      (assign, reg10, 500),

      # reg11: weakest_enemy_castle_ratio (clamped 2.0 -> 0..1000)
      (store_mul, reg11, ":best_castle_strength", 500),
      (val_div, reg11, ":healthy_troops"),
      (val_clamp, reg11, 0, 1000),

      # reg12: weakest_enemy_castle_dist / 140 * 1000
      (store_mul, reg12, ":best_castle_dist", 1000),
      (val_div, reg12, 140),
      (val_clamp, reg12, 0, 1000),

      # --- 2) Run embedded ML policy & apply strategic AI behavior ---
      (troop_get_slot, ":profile_id", ":lord", slot_troop_ml_profile),
      (call_script, "script_ml_vassal_apply_strategy_decision",
        ":vassal_party", ":profile_id",
        ":target_enemy_castle", ":target_friendly_fief",
        ":target_enemy_party", ":target_village", ":rest_town"),
    (try_end),
  ]
)
