"""Surrogate Mount & Blade: Warband campaign map environment for RL training."""

from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

from warband_ai.constants import (
    BATTLE_WIN_BASE_RATIO,
    DEFAULT_RANDOM_SEED,
    FOLLOW_CLOSE_DISTANCE,
    FOOD_CONSUMPTION_PER_STEP,
    FOOD_LOW_THRESHOLD,
    INITIAL_ARMY_SIZE,
    INITIAL_FOOD,
    INITIAL_GOLD,
    INITIAL_MORALE,
    INITIAL_WOUNDED_RATIO,
    MAP_HEIGHT,
    MAP_WIDTH,
    MAX_ARMY_SIZE,
    MAX_EPISODE_STEPS,
    MAX_FOOD,
    MAX_GOLD_NORM,
    MAX_MORALE,
    MIN_ARMY_SIZE,
    NUM_ENEMY_CASTLES,
    NUM_ENEMY_PARTIES,
    NUM_FRIENDLY_FIEFS,
    NUM_STATE_FEATURES,
    NUM_VILLAGES,
    PATROL_PASSIVE_INCOME,
    PROFILE_REWARD_WEIGHTS,
    RECRUIT_BASE_COUNT,
    RECRUIT_GOLD_COST_PER_TROOP,
    REST_FOOD_GAIN,
    REST_GOLD_COST,
    REST_MORALE_GAIN,
    REST_WOUNDED_HEAL,
    REWARD_APPROACH_FAVORABLE,
    REWARD_BATTLE_LOSS,
    REWARD_BATTLE_WIN,
    REWARD_DEFEND_SUCCESS,
    REWARD_FIEF_LOST_PENALTY,
    REWARD_PLAYER_SUPPORT,
    REWARD_SIEGE_FAIL,
    REWARD_SIEGE_SUCCESS,
    REWARD_SMART_RECRUIT,
    REWARD_SMART_REST,
    REWARD_STARVATION_PENALTY,
    REWARD_STEP_SURVIVAL,
    REWARD_WASTED_ACTION,
    SIEGE_MIN_ADVANTAGE_RATIO,
    STARVATION_DESERTION_COUNT,
    StrategyAction,
    THREAT_DISTANCE_THRESHOLD,
    VassalProfile,
)

MAP_DIAGONAL: float = math.hypot(MAP_WIDTH, MAP_HEIGHT)
MAX_STRENGTH_RATIO_CLAMP: float = 2.0
VASSAL_MOVE_SPEED: float = 18.0
ENEMY_MOVE_SPEED: float = 9.0
PLAYER_MOVE_SPEED: float = 10.0
PLAYER_HELP_RADIUS: float = 18.0
LOW_ARMY_RECRUIT_THRESHOLD: int = 60
HIGH_WOUNDED_REST_THRESHOLD: float = 0.25
LOW_MORALE_REST_THRESHOLD: float = 45.0
LOW_FOOD_REST_THRESHOLD: float = 35.0


@dataclass
class MapEntity:
    """Represents a party, castle, or village on the campaign map."""

    x: float
    y: float
    strength: int
    under_threat: bool = False


class WarbandCampaignEnv:
    """Lightweight campaign-map simulator whose 12 features map 1:1 to Warband Module System."""

    def __init__(
        self,
        seed: int = DEFAULT_RANDOM_SEED,
        profile: VassalProfile = VassalProfile.BALANCED,
    ) -> None:
        self._rng = np.random.default_rng(seed)
        self.profile = profile
        (
            self._w_siege,
            self._w_battle,
            self._w_defend,
            self._w_follow,
        ) = PROFILE_REWARD_WEIGHTS[profile]
        self.step_count: int = 0
        self.vassal_x: float = 0.0
        self.vassal_y: float = 0.0
        self.army_size: int = INITIAL_ARMY_SIZE
        self.wounded_ratio: float = INITIAL_WOUNDED_RATIO
        self.food: float = INITIAL_FOOD
        self.gold: float = INITIAL_GOLD
        self.morale: float = INITIAL_MORALE

        self.player: MapEntity = MapEntity(50.0, 50.0, 75)
        self.friendly_fiefs: list[MapEntity] = []
        self.enemy_castles: list[MapEntity] = []
        self.villages: list[MapEntity] = []
        self.enemy_parties: list[MapEntity] = []

        self.reset()

    def _random_pos(self) -> tuple[float, float]:
        return (
            float(self._rng.uniform(5.0, MAP_WIDTH - 5.0)),
            float(self._rng.uniform(5.0, MAP_HEIGHT - 5.0)),
        )

    @staticmethod
    def _distance(x1: float, y1: float, x2: float, y2: float) -> float:
        return math.hypot(x2 - x1, y2 - y1)

    def _move_towards(
        self, x: float, y: float, target_x: float, target_y: float, speed: float
    ) -> tuple[float, float]:
        dist = self._distance(x, y, target_x, target_y)
        if dist <= speed or dist == 0.0:
            return target_x, target_y
        ratio = speed / dist
        return x + (target_x - x) * ratio, y + (target_y - y) * ratio

    @property
    def healthy_troops(self) -> int:
        return max(1, int(round(self.army_size * (1.0 - self.wounded_ratio))))

    def reset(self) -> np.ndarray:
        """Reset the campaign map to a fresh episode."""
        self.step_count = 0
        self.vassal_x, self.vassal_y = 45.0, 45.0
        self.army_size = int(self._rng.integers(INITIAL_ARMY_SIZE - 15, INITIAL_ARMY_SIZE + 20))
        self.wounded_ratio = float(self._rng.uniform(0.0, 0.15))
        self.food = float(self._rng.uniform(55.0, MAX_FOOD))
        self.gold = float(self._rng.uniform(1200.0, 4000.0))
        self.morale = float(self._rng.uniform(60.0, 90.0))

        px, py = self._random_pos()
        self.player = MapEntity(px, py, int(self._rng.integers(55, 110)))

        self.friendly_fiefs = [
            MapEntity(*self._random_pos(), int(self._rng.integers(35, 75)))
            for _ in range(NUM_FRIENDLY_FIEFS)
        ]
        self.enemy_castles = [
            MapEntity(*self._random_pos(), int(self._rng.integers(35, 95)))
            for _ in range(NUM_ENEMY_CASTLES)
        ]
        self.villages = [
            MapEntity(*self._random_pos(), 0)
            for _ in range(NUM_VILLAGES)
        ]
        self.enemy_parties = [
            MapEntity(*self._random_pos(), int(self._rng.integers(25, 105)))
            for _ in range(NUM_ENEMY_PARTIES)
        ]
        self._update_threat_flags()
        return self.get_state()

    def _update_threat_flags(self) -> None:
        for fief in self.friendly_fiefs:
            fief.under_threat = any(
                self._distance(fief.x, fief.y, ep.x, ep.y) <= THREAT_DISTANCE_THRESHOLD
                for ep in self.enemy_parties
            )

    def _player_needs_help(self) -> float:
        for ep in self.enemy_parties:
            if self._distance(self.player.x, self.player.y, ep.x, ep.y) <= PLAYER_HELP_RADIUS:
                return 1.0
        return 0.0

    def _find_nearest(self, entities: list[MapEntity]) -> tuple[MapEntity, float]:
        best_entity = entities[0]
        best_dist = self._distance(self.vassal_x, self.vassal_y, best_entity.x, best_entity.y)
        for entity in entities[1:]:
            dist = self._distance(self.vassal_x, self.vassal_y, entity.x, entity.y)
            if dist < best_dist:
                best_entity = entity
                best_dist = dist
        return best_entity, best_dist

    def _find_weakest_castle(self) -> tuple[MapEntity, float]:
        weakest = min(self.enemy_castles, key=lambda c: c.strength)
        dist = self._distance(self.vassal_x, self.vassal_y, weakest.x, weakest.y)
        return weakest, dist

    def get_state(self) -> np.ndarray:
        """Return normalized 12-feature state vector in [0.0, 1.0]."""
        healthy = float(self.healthy_troops)
        nearest_enemy, enemy_dist = self._find_nearest(self.enemy_parties)
        weakest_castle, castle_dist = self._find_weakest_castle()

        threat_ratio = sum(1 for f in self.friendly_fiefs if f.under_threat) / max(
            1, len(self.friendly_fiefs)
        )
        enemy_strength_ratio = min(
            MAX_STRENGTH_RATIO_CLAMP, nearest_enemy.strength / healthy
        ) / MAX_STRENGTH_RATIO_CLAMP
        castle_strength_ratio = min(
            MAX_STRENGTH_RATIO_CLAMP, weakest_castle.strength / healthy
        ) / MAX_STRENGTH_RATIO_CLAMP

        state = np.array(
            [
                min(1.0, healthy / float(MAX_ARMY_SIZE)),
                min(1.0, max(0.0, self.wounded_ratio)),
                min(1.0, max(0.0, self.food / MAX_FOOD)),
                min(1.0, max(0.0, self.gold / MAX_GOLD_NORM)),
                min(1.0, max(0.0, self.morale / MAX_MORALE)),
                min(1.0, self._distance(self.vassal_x, self.vassal_y, self.player.x, self.player.y) / MAP_DIAGONAL),
                self._player_needs_help(),
                threat_ratio,
                enemy_strength_ratio,
                min(1.0, enemy_dist / MAP_DIAGONAL),
                castle_strength_ratio,
                min(1.0, castle_dist / MAP_DIAGONAL),
            ],
            dtype=np.float32,
        )
        assert state.shape == (NUM_STATE_FEATURES,)
        return state

    def step(self, action_id: int) -> tuple[np.ndarray, float, bool, dict[str, float]]:
        """Advance the campaign simulation by one strategic tick."""
        action = StrategyAction(action_id)
        self.step_count += 1
        reward = REWARD_STEP_SURVIVAL
        info: dict[str, float] = {
            "battles_won": 0.0,
            "battles_lost": 0.0,
            "sieges_won": 0.0,
            "defends_won": 0.0,
        }

        # Upkeep & passive fief tax
        self.food = max(0.0, self.food - FOOD_CONSUMPTION_PER_STEP)
        self.gold = min(MAX_GOLD_NORM * 1.5, self.gold + PATROL_PASSIVE_INCOME)
        if self.food < FOOD_LOW_THRESHOLD:
            reward += REWARD_STARVATION_PENALTY
            self.morale = max(0.0, self.morale - 6.0)
            self.army_size = max(MIN_ARMY_SIZE, self.army_size - STARVATION_DESERTION_COUNT)

        if action == StrategyAction.FOLLOW_PLAYER:
            reward += self._do_follow_player()
        elif action == StrategyAction.SIEGE_ENEMY_CASTLE:
            r, won = self._do_siege_castle()
            reward += r
            info["sieges_won"] = 1.0 if won else 0.0
        elif action == StrategyAction.DEFEND_FRIENDLY_FIEF:
            r, defended = self._do_defend_fief()
            reward += r
            info["defends_won"] = 1.0 if defended else 0.0
        elif action == StrategyAction.ENGAGE_ENEMY_PARTY:
            r, won = self._do_engage_enemy()
            reward += r
            if won is True:
                info["battles_won"] = 1.0
            elif won is False:
                info["battles_lost"] = 1.0
        elif action == StrategyAction.RECRUIT_AT_VILLAGE:
            reward += self._do_recruit()
        elif action == StrategyAction.REST_AND_RESUPPLY:
            reward += self._do_rest()

        # World moves after vassal decision
        reward += self._step_world_entities()
        self._update_threat_flags()

        done = self.step_count >= MAX_EPISODE_STEPS or self.army_size <= MIN_ARMY_SIZE
        return self.get_state(), float(reward), done, info

    def _do_follow_player(self) -> float:
        self.vassal_x, self.vassal_y = self._move_towards(
            self.vassal_x, self.vassal_y, self.player.x, self.player.y, VASSAL_MOVE_SPEED
        )
        dist = self._distance(self.vassal_x, self.vassal_y, self.player.x, self.player.y)
        if self._player_needs_help() > 0.5 and dist <= FOLLOW_CLOSE_DISTANCE:
            self.morale = min(MAX_MORALE, self.morale + 4.0)
            return REWARD_PLAYER_SUPPORT * 1.4 * self._w_follow
        if self._player_needs_help() > 0.5:
            return REWARD_PLAYER_SUPPORT * 0.7 * self._w_follow
        return REWARD_WASTED_ACTION * 0.7

    def _do_siege_castle(self) -> tuple[float, bool]:
        castle, _ = self._find_weakest_castle()
        self.vassal_x, self.vassal_y = self._move_towards(
            self.vassal_x, self.vassal_y, castle.x, castle.y, VASSAL_MOVE_SPEED
        )
        effective_power = self.healthy_troops * (0.75 + 0.5 * (self.morale / MAX_MORALE))
        favorable = effective_power >= castle.strength * SIEGE_MIN_ADVANTAGE_RATIO
        if self._distance(self.vassal_x, self.vassal_y, castle.x, castle.y) > FOLLOW_CLOSE_DISTANCE:
            return (REWARD_APPROACH_FAVORABLE * self._w_siege if favorable else -0.25), False

        if favorable:
            casualties = max(4, int(castle.strength * 0.25))
            self.army_size = max(MIN_ARMY_SIZE, self.army_size - casualties)
            self.wounded_ratio = min(0.6, self.wounded_ratio + 0.14)
            self.gold += 1000.0
            self.morale = min(MAX_MORALE, self.morale + 10.0)
            castle.x, castle.y = self._random_pos()
            castle.strength = int(self._rng.integers(38, 92))
            return REWARD_SIEGE_SUCCESS * self._w_siege, True

        casualties = max(10, int(self.army_size * 0.35))
        self.army_size = max(MIN_ARMY_SIZE, self.army_size - casualties)
        self.wounded_ratio = min(0.75, self.wounded_ratio + 0.25)
        self.morale = max(10.0, self.morale - 15.0)
        return REWARD_SIEGE_FAIL, False

    def _do_defend_fief(self) -> tuple[float, bool]:
        threatened = [f for f in self.friendly_fiefs if f.under_threat]
        if not threatened:
            return REWARD_WASTED_ACTION, False

        target_fief, _ = self._find_nearest(threatened)
        self.vassal_x, self.vassal_y = self._move_towards(
            self.vassal_x, self.vassal_y, target_fief.x, target_fief.y, VASSAL_MOVE_SPEED
        )
        if self._distance(self.vassal_x, self.vassal_y, target_fief.x, target_fief.y) > THREAT_DISTANCE_THRESHOLD:
            return REWARD_APPROACH_FAVORABLE * self._w_defend, False

        raider = min(
            self.enemy_parties,
            key=lambda ep: self._distance(target_fief.x, target_fief.y, ep.x, ep.y),
        )
        combined_power = self.healthy_troops + int(target_fief.strength * 0.5)
        if combined_power >= raider.strength * BATTLE_WIN_BASE_RATIO:
            loss = max(2, int(raider.strength * 0.15))
            self.army_size = max(MIN_ARMY_SIZE, self.army_size - loss)
            self.wounded_ratio = min(0.6, self.wounded_ratio + 0.08)
            self.gold += 450.0
            self.morale = min(MAX_MORALE, self.morale + 8.0)
            raider.x, raider.y = self._random_pos()
            raider.strength = int(self._rng.integers(30, 95))
            return REWARD_DEFEND_SUCCESS * self._w_defend, True

        loss = max(6, int(self.army_size * 0.25))
        self.army_size = max(MIN_ARMY_SIZE, self.army_size - loss)
        self.wounded_ratio = min(0.7, self.wounded_ratio + 0.2)
        self.morale = max(10.0, self.morale - 10.0)
        return REWARD_BATTLE_LOSS * 0.7, False

    def _do_engage_enemy(self) -> tuple[float, bool | None]:
        enemy, _ = self._find_nearest(self.enemy_parties)
        self.vassal_x, self.vassal_y = self._move_towards(
            self.vassal_x, self.vassal_y, enemy.x, enemy.y, VASSAL_MOVE_SPEED
        )
        effective_power = self.healthy_troops * (0.8 + 0.4 * (self.morale / MAX_MORALE))
        favorable = effective_power >= enemy.strength * BATTLE_WIN_BASE_RATIO
        if self._distance(self.vassal_x, self.vassal_y, enemy.x, enemy.y) > FOLLOW_CLOSE_DISTANCE:
            return (REWARD_APPROACH_FAVORABLE * self._w_battle if favorable else -0.25), None

        if favorable:
            loss = max(2, int(enemy.strength * 0.18))
            self.army_size = max(MIN_ARMY_SIZE, self.army_size - loss)
            self.wounded_ratio = min(0.65, self.wounded_ratio + 0.10)
            self.gold += 550.0
            self.morale = min(MAX_MORALE, self.morale + 6.0)
            enemy.x, enemy.y = self._random_pos()
            enemy.strength = int(self._rng.integers(25, 105))
            return REWARD_BATTLE_WIN * self._w_battle, True

        loss = max(8, int(self.army_size * 0.30))
        self.army_size = max(MIN_ARMY_SIZE, self.army_size - loss)
        self.wounded_ratio = min(0.75, self.wounded_ratio + 0.22)
        self.morale = max(10.0, self.morale - 12.0)
        return REWARD_BATTLE_LOSS, False

    def _do_recruit(self) -> float:
        village, _ = self._find_nearest(self.villages)
        self.vassal_x, self.vassal_y = self._move_towards(
            self.vassal_x, self.vassal_y, village.x, village.y, VASSAL_MOVE_SPEED
        )
        if self.army_size >= MAX_ARMY_SIZE - 5 or self.gold < RECRUIT_GOLD_COST_PER_TROOP * 3:
            return REWARD_WASTED_ACTION

        max_affordable = int(self.gold // RECRUIT_GOLD_COST_PER_TROOP)
        room = MAX_ARMY_SIZE - self.army_size
        recruited = min(RECRUIT_BASE_COUNT, max_affordable, room)
        if recruited <= 0:
            return REWARD_WASTED_ACTION

        needed_troops = self.army_size < LOW_ARMY_RECRUIT_THRESHOLD
        self.army_size += recruited
        self.gold -= recruited * RECRUIT_GOLD_COST_PER_TROOP
        return REWARD_SMART_RECRUIT if needed_troops else 0.1

    def _do_rest(self) -> float:
        needed_rest = (
            self.food < LOW_FOOD_REST_THRESHOLD
            or self.wounded_ratio > HIGH_WOUNDED_REST_THRESHOLD
            or self.morale < LOW_MORALE_REST_THRESHOLD
        )
        if self.gold >= REST_GOLD_COST:
            self.gold -= REST_GOLD_COST
            self.food = min(MAX_FOOD, self.food + REST_FOOD_GAIN)
        else:
            self.food = min(MAX_FOOD, self.food + REST_FOOD_GAIN * 0.4)

        self.wounded_ratio = max(0.0, self.wounded_ratio - REST_WOUNDED_HEAL)
        self.morale = min(MAX_MORALE, self.morale + REST_MORALE_GAIN)
        return REWARD_SMART_REST if needed_rest else REWARD_WASTED_ACTION

    def _step_world_entities(self) -> float:
        penalty = 0.0
        # Player patrols toward a random castle or center
        target_castle = self.enemy_castles[self.step_count % len(self.enemy_castles)]
        self.player.x, self.player.y = self._move_towards(
            self.player.x, self.player.y, target_castle.x, target_castle.y, PLAYER_MOVE_SPEED
        )

        # Enemy parties roam and raid friendly fiefs
        for idx, ep in enumerate(self.enemy_parties):
            target_fief = self.friendly_fiefs[idx % len(self.friendly_fiefs)]
            if self._rng.random() < 0.65:
                ep.x, ep.y = self._move_towards(
                    ep.x, ep.y, target_fief.x, target_fief.y, ENEMY_MOVE_SPEED
                )
            else:
                rx, ry = self._random_pos()
                ep.x, ep.y = self._move_towards(ep.x, ep.y, rx, ry, ENEMY_MOVE_SPEED)

            # Check if an undefended fief gets raided
            if self._distance(ep.x, ep.y, target_fief.x, target_fief.y) < 6.0:
                if self._distance(self.vassal_x, self.vassal_y, target_fief.x, target_fief.y) > THREAT_DISTANCE_THRESHOLD:
                    penalty += REWARD_FIEF_LOST_PENALTY * 0.25
                    ep.x, ep.y = self._random_pos()

        return penalty
