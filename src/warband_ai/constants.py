"""Core constants and enums for the Warband Strategy AI project."""

from enum import IntEnum, StrEnum


class StrategyAction(IntEnum):
    """Discrete strategic actions available to the AI vassal on the campaign map."""

    FOLLOW_PLAYER = 0
    SIEGE_ENEMY_CASTLE = 1
    DEFEND_FRIENDLY_FIEF = 2
    ENGAGE_ENEMY_PARTY = 3
    RECRUIT_AT_VILLAGE = 4
    REST_AND_RESUPPLY = 5


class SpecializationDomain(StrEnum):
    """Future Phase 2 specialization paths for the autonomous vassal."""

    COMBAT = "combat"
    STRATEGY = "strategy"
    TRADE = "trade"
    DEFENSE = "defense"


class VassalProfile(StrEnum):
    """Distinct strategic personalities trained with tailored reward weights."""

    AGGRESSIVE = "aggressive"
    BALANCED = "balanced"
    DEFENSIVE = "defensive"


ALL_PROFILES: tuple[VassalProfile, ...] = (
    VassalProfile.AGGRESSIVE,
    VassalProfile.BALANCED,
    VassalProfile.DEFENSIVE,
)

# Profile-specific reward multipliers: (siege, battle, defend, follow)
PROFILE_REWARD_WEIGHTS: dict[VassalProfile, tuple[float, float, float, float]] = {
    VassalProfile.AGGRESSIVE: (1.50, 1.75, 0.70, 0.85),
    VassalProfile.BALANCED: (1.15, 1.45, 1.20, 1.30),
    VassalProfile.DEFENSIVE: (0.70, 1.05, 1.65, 1.65),
}


# Action space metadata
NUM_ACTIONS: int = len(StrategyAction)
NUM_STATE_FEATURES: int = 12

# Campaign map geometry and simulation limits
MAP_WIDTH: float = 100.0
MAP_HEIGHT: float = 100.0
MAX_EPISODE_STEPS: int = 120
DEFAULT_RANDOM_SEED: int = 42

# Vassal starting stats and caps
INITIAL_ARMY_SIZE: int = 55
MIN_ARMY_SIZE: int = 5
MAX_ARMY_SIZE: int = 120
INITIAL_FOOD: float = 80.0
MAX_FOOD: float = 100.0
INITIAL_GOLD: float = 2500.0
MAX_GOLD_NORM: float = 10000.0
INITIAL_MORALE: float = 75.0
MAX_MORALE: float = 100.0
INITIAL_WOUNDED_RATIO: float = 0.05

# Gameplay mechanics thresholds
FOOD_CONSUMPTION_PER_STEP: float = 1.8
FOOD_LOW_THRESHOLD: float = 20.0
STARVATION_DESERTION_COUNT: int = 3
RECRUIT_BASE_COUNT: int = 12
RECRUIT_GOLD_COST_PER_TROOP: float = 20.0
REST_FOOD_GAIN: float = 45.0
REST_MORALE_GAIN: float = 18.0
REST_WOUNDED_HEAL: float = 0.25
REST_GOLD_COST: float = 180.0
PATROL_PASSIVE_INCOME: float = 65.0
SIEGE_MIN_ADVANTAGE_RATIO: float = 1.15
BATTLE_WIN_BASE_RATIO: float = 1.05
THREAT_DISTANCE_THRESHOLD: float = 25.0
FOLLOW_CLOSE_DISTANCE: float = 15.0

# Entity counts in the surrogate campaign map
NUM_FRIENDLY_FIEFS: int = 3
NUM_ENEMY_CASTLES: int = 3
NUM_VILLAGES: int = 4
NUM_ENEMY_PARTIES: int = 4

# Reward shaping values
REWARD_BATTLE_WIN: float = 9.5
REWARD_BATTLE_LOSS: float = -5.5
REWARD_SIEGE_SUCCESS: float = 12.0
REWARD_SIEGE_FAIL: float = -6.5
REWARD_DEFEND_SUCCESS: float = 8.5
REWARD_PLAYER_SUPPORT: float = 2.2
REWARD_APPROACH_FAVORABLE: float = 0.65
REWARD_SMART_RECRUIT: float = 1.2
REWARD_SMART_REST: float = 1.6
REWARD_WASTED_ACTION: float = -1.1
REWARD_STARVATION_PENALTY: float = -2.5
REWARD_FIEF_LOST_PENALTY: float = -5.0
REWARD_STEP_SURVIVAL: float = 0.05

# Neural network architecture (compact MLP for Warband fixed-point export)
HIDDEN_LAYER_1_SIZE: int = 24
HIDDEN_LAYER_2_SIZE: int = 16

# Training hyperparameters (PPO-lite / Actor-Critic)
DEFAULT_EPISODES: int = 1200
GAMMA: float = 0.96
GAE_LAMBDA: float = 0.92
LEARNING_RATE: float = 0.003
ENTROPY_COEF: float = 0.025
VALUE_LOSS_COEF: float = 0.5
CLIP_GRAD_NORM: float = 1.0
LOG_INTERVAL_EPISODES: int = 100

# Warband Module System fixed-point export settings
WARBAND_FIXED_POINT_SCALE: int = 1000
WARBAND_SCRIPT_NAME: str = "ml_vassal_choose_strategy_action"
WARBAND_SLOT_OFFSET_BASE: int = 500
WARBAND_REG_INPUT_START: int = 1
WARBAND_REG_OUTPUT_ACTION: int = 0

# File output paths (relative to project root)
ARTIFACTS_DIR_NAME: str = "outputs"
MODEL_WEIGHTS_FILENAME: str = "vassal_policy_weights.npz"
TRAINING_PLOT_FILENAME: str = "training_progress.png"
WARBAND_EXPORT_FILENAME: str = "warband_ml_vassal_script.py"
