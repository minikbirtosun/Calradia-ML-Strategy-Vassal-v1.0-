# Paste these dialog tuples into `module_dialogs.py` inside Warband Module System.
# Uses troop slot `slot_troop_ml_profile` (define as 250 in `module_constants.py`):
#   0 = Aggressive, 1 = Balanced, 2 = Defensive

ML_VASSAL_DIALOGS = [
  [anyone | plyr, "lord_talk",
   [
     (eq, "$g_talk_troop_faction", "fac_player_supporters_faction"),
   ],
   "Let us review your strategic doctrine on the campaign map.",
   "ml_vassal_doctrine_menu",
   []],

  [anyone, "ml_vassal_doctrine_menu",
   [],
   "As you command, my liege. Which strategic doctrine shall guide my decisions?",
   "ml_vassal_doctrine_choice",
   []],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Be aggressive: hunt enemy warbands and besiege weak castles whenever possible.",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_profile, 0),
     (display_message, "@Vassal AI profile set to: AGGRESSIVE."),
   ]],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Stay balanced: weigh attack, defense, recruitment, and supply carefully.",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_profile, 1),
     (display_message, "@Vassal AI profile set to: BALANCED."),
   ]],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Focus on defense: protect our fiefs and stay ready to reinforce me.",
   "lord_pretalk",
   [
     (troop_set_slot, "$g_talk_troop", slot_troop_ml_profile, 2),
     (display_message, "@Vassal AI profile set to: DEFENSIVE."),
   ]],

  [anyone | plyr, "ml_vassal_doctrine_choice",
   [],
   "Never mind, keep your current strategy.",
   "lord_pretalk",
   []],
]
