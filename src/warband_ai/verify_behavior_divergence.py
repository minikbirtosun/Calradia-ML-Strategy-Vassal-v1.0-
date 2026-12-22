"""Compare trained ML vassal profiles against a Native-like Warband rule-based AI."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import numpy as np

from warband_ai.campaign_env import WarbandCampaignEnv
from warband_ai.constants import (
    ALL_PROFILES,
    ARTIFACTS_DIR_NAME,
    DEFAULT_RANDOM_SEED,
    StrategyAction,
    VassalProfile,
)
from warband_ai.policy_network import VassalActorCritic
from warband_ai.train import weights_filename_for_profile

TEST_EPISODES: int = 80


def native_warband_lord_policy(state: np.ndarray, rng: np.random.Generator) -> int:
    """Approximation of Native Warband's rigid state-machine lord AI.

    Captures documented Native weaknesses:
    - Periodic distraction / aimless patrol (FOLLOW/RECRUIT loops)
    - Over-aggressive charges regardless of strength advantage
    - Weak supply/wounded management
    """
    army_ratio = float(state[0])
    fief_threat = float(state[7])
    enemy_dist = float(state[9])
    castle_dist = float(state[11])

    roll = float(rng.random())
    if roll < 0.25:
        # Native distraction / aimless patrol or marshal trail loop
        return int(StrategyAction.FOLLOW_PLAYER)
    if fief_threat > 0.6 and roll < 0.55:
        return int(StrategyAction.DEFEND_FRIENDLY_FIEF)
    if army_ratio < 0.25:
        return int(StrategyAction.RECRUIT_AT_VILLAGE)
    if enemy_dist < 0.35:
        # Native charges nearby enemy even when outnumbered
        return int(StrategyAction.ENGAGE_ENEMY_PARTY)
    if castle_dist < 0.50:
        return int(StrategyAction.SIEGE_ENEMY_CASTLE)
    return int(StrategyAction.FOLLOW_PLAYER)


def run_divergence_benchmark() -> None:
    project_root = Path(__file__).resolve().parents[2]
    outputs_dir = project_root / ARTIFACTS_DIR_NAME

    print(f"=== BEHAVIORAL DIVERGENCE CHECK ({TEST_EPISODES} episodes per profile) ===")
    for profile in ALL_PROFILES:
        weights_path = outputs_dir / weights_filename_for_profile(profile)
        agent = VassalActorCritic()
        agent.load_actor_weights(weights_path)

        env_native = WarbandCampaignEnv(seed=DEFAULT_RANDOM_SEED + 500, profile=profile)
        env_ml = WarbandCampaignEnv(seed=DEFAULT_RANDOM_SEED + 500, profile=profile)
        rng_native = np.random.default_rng(DEFAULT_RANDOM_SEED + 99)

        native_rewards: list[float] = []
        ml_rewards: list[float] = []
        native_wins = 0.0
        ml_wins = 0.0
        ml_losses = 0.0
        native_losses = 0.0
        divergence_steps = 0
        total_steps = 0
        ml_actions: Counter[str] = Counter()
        native_actions: Counter[str] = Counter()

        for _ in range(TEST_EPISODES):
            s_nat = env_native.reset()
            done = False
            r_tot = 0.0
            while not done:
                act = native_warband_lord_policy(s_nat, rng_native)
                native_actions[StrategyAction(act).name] += 1
                s_nat, r, done, info = env_native.step(act)
                r_tot += r
                native_wins += info["battles_won"] + info["sieges_won"] + info["defends_won"]
                native_losses += info["battles_lost"]
            native_rewards.append(r_tot)

            s_ml = env_ml.reset()
            done = False
            r_tot = 0.0
            while not done:
                ml_act = agent.predict_fixed_point(s_ml)
                nat_act = native_warband_lord_policy(s_ml, rng_native)
                if ml_act != nat_act:
                    divergence_steps += 1
                total_steps += 1
                ml_actions[StrategyAction(ml_act).name] += 1
                s_ml, r, done, info = env_ml.step(ml_act)
                r_tot += r
                ml_wins += info["battles_won"] + info["sieges_won"] + info["defends_won"]
                ml_losses += info["battles_lost"]
            ml_rewards.append(r_tot)

        div_pct = (divergence_steps / max(1, total_steps)) * 100.0
        print(f"\n[{profile.value.upper()}]")
        print(
            f"  Native-like AI : reward={np.mean(native_rewards):7.2f} "
            f"| avg_wins={native_wins / TEST_EPISODES:5.2f} | avg_losses={native_losses / TEST_EPISODES:4.2f}"
        )
        print(
            f"  ML Int32 AI    : reward={np.mean(ml_rewards):7.2f} "
            f"| avg_wins={ml_wins / TEST_EPISODES:5.2f} | avg_losses={ml_losses / TEST_EPISODES:4.2f}"
        )
        print(f"  Behavioral Divergence (ML != Native on identical states): {div_pct:.1f}%")
        print(f"  ML top actions : {ml_actions.most_common(3)}")


if __name__ == "__main__":
    run_divergence_benchmark()
