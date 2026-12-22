"""Training and evaluation script for all Warband Strategy AI vassal profiles."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from warband_ai.campaign_env import WarbandCampaignEnv
from warband_ai.constants import (
    ALL_PROFILES,
    ARTIFACTS_DIR_NAME,
    DEFAULT_EPISODES,
    DEFAULT_RANDOM_SEED,
    GAE_LAMBDA,
    GAMMA,
    LOG_INTERVAL_EPISODES,
    NUM_ACTIONS,
    StrategyAction,
    TRAINING_PLOT_FILENAME,
    VassalProfile,
)
from warband_ai.policy_network import VassalActorCritic

EVAL_EPISODES: int = 40
MOVING_AVG_WINDOW: int = 40


def weights_filename_for_profile(profile: VassalProfile) -> str:
    return f"vassal_policy_{profile.value}.npz"


def compute_gae(
    rewards: list[float],
    values: list[float],
    dones: list[bool],
) -> tuple[np.ndarray, np.ndarray]:
    """Compute Generalized Advantage Estimation (GAE) and discounted returns."""
    n = len(rewards)
    advantages = np.zeros(n, dtype=np.float64)
    gae = 0.0
    for t in reversed(range(n)):
        next_val = 0.0 if (t == n - 1 or dones[t]) else values[t + 1]
        delta = rewards[t] + GAMMA * next_val - values[t]
        gae = delta + GAMMA * GAE_LAMBDA * (0.0 if dones[t] else gae)
        advantages[t] = gae
    returns = advantages + np.array(values, dtype=np.float64)
    return returns, advantages


def evaluate_policy(
    agent: VassalActorCritic | None,
    profile: VassalProfile = VassalProfile.BALANCED,
    seed: int = DEFAULT_RANDOM_SEED + 1000,
    episodes: int = EVAL_EPISODES,
    use_fixed_point: bool = False,
) -> dict[str, float | dict[str, int]]:
    """Evaluate a trained agent (float or fixed-point) or a random baseline."""
    env = WarbandCampaignEnv(seed=seed, profile=profile)
    rng = np.random.default_rng(seed)
    total_rewards: list[float] = []
    action_counts: Counter[str] = Counter()
    sieges_won = 0.0
    battles_won = 0.0
    defends_won = 0.0
    float_vs_int_matches = 0
    total_steps = 0

    for _ in range(episodes):
        state = env.reset()
        ep_reward = 0.0
        done = False
        while not done:
            if agent is None:
                action = int(rng.integers(0, NUM_ACTIONS))
            elif use_fixed_point:
                float_action, _ = agent.select_action(state, deterministic=True)
                action = agent.predict_fixed_point(state)
                if action == float_action:
                    float_vs_int_matches += 1
            else:
                action, _ = agent.select_action(state, deterministic=True)

            action_counts[StrategyAction(action).name] += 1
            state, reward, done, info = env.step(action)
            ep_reward += reward
            sieges_won += info["sieges_won"]
            battles_won += info["battles_won"]
            defends_won += info["defends_won"]
            total_steps += 1
        total_rewards.append(ep_reward)

    result: dict[str, float | dict[str, int]] = {
        "mean_reward": float(np.mean(total_rewards)),
        "std_reward": float(np.std(total_rewards)),
        "avg_sieges": sieges_won / episodes,
        "avg_battles_won": battles_won / episodes,
        "avg_defends": defends_won / episodes,
        "action_counts": dict(action_counts),
    }
    if use_fixed_point and total_steps > 0:
        result["fixed_point_match_rate"] = float_vs_int_matches / total_steps
    return result


def save_multi_profile_plot(
    histories: dict[VassalProfile, list[float]],
    output_path: Path,
) -> None:
    """Save moving-average training curves for all vassal profiles."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(10, 5))
    for profile, rewards in histories.items():
        episodes = np.arange(1, len(rewards) + 1)
        rewards_arr = np.array(rewards, dtype=np.float64)
        if len(rewards) >= MOVING_AVG_WINDOW:
            kernel = np.ones(MOVING_AVG_WINDOW) / MOVING_AVG_WINDOW
            moving_avg = np.convolve(rewards_arr, kernel, mode="valid")
            plt.plot(
                episodes[MOVING_AVG_WINDOW - 1 :],
                moving_avg,
                linewidth=2.0,
                label=f"{profile.value.title()} (MA {MOVING_AVG_WINDOW})",
            )
    plt.title("Warband Strategy AI Vassal - Multi-Profile RL Training")
    plt.xlabel("Episode")
    plt.ylabel("Total Campaign Reward")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=140)
    plt.close()


def train_profile(
    profile: VassalProfile,
    outputs_dir: Path,
    episodes: int = DEFAULT_EPISODES,
    seed: int = DEFAULT_RANDOM_SEED,
) -> tuple[VassalActorCritic, list[float]]:
    """Train a single vassal personality profile and save its best weights."""
    env = WarbandCampaignEnv(seed=seed, profile=profile)
    agent = VassalActorCritic(seed=seed)
    episode_rewards: list[float] = []

    best_eval_reward = -float("inf")
    weights_path = outputs_dir / weights_filename_for_profile(profile)

    for ep in range(1, episodes + 1):
        state = env.reset()
        states: list[np.ndarray] = []
        actions: list[int] = []
        rewards: list[float] = []
        values: list[float] = []
        dones: list[bool] = []

        done = False
        while not done:
            action, value = agent.select_action(state, deterministic=False)
            next_state, reward, done, _ = env.step(action)

            states.append(state)
            actions.append(action)
            rewards.append(reward)
            values.append(value)
            dones.append(done)
            state = next_state

        returns, advantages = compute_gae(rewards, values, dones)
        agent.update(
            states=np.asarray(states, dtype=np.float64),
            actions=np.asarray(actions, dtype=np.int64),
            returns=returns,
            advantages=advantages,
        )
        episode_rewards.append(float(sum(rewards)))

        if ep % LOG_INTERVAL_EPISODES == 0 or ep == episodes:
            eval_res = evaluate_policy(agent, profile=profile, episodes=25)
            eval_mean = float(eval_res["mean_reward"])
            if eval_mean > best_eval_reward:
                best_eval_reward = eval_mean
                agent.save_actor_weights(weights_path)

    agent.load_actor_weights(weights_path)
    return agent, episode_rewards


def train_all(episodes: int = 1600) -> None:
    """Train Aggressive, Balanced, and Defensive vassal models (best of 2 seeds each)."""
    project_root = Path(__file__).resolve().parents[2]
    outputs_dir = project_root / ARTIFACTS_DIR_NAME
    outputs_dir.mkdir(parents=True, exist_ok=True)

    histories: dict[VassalProfile, list[float]] = {}
    for idx, profile in enumerate(ALL_PROFILES):
        best_agent: VassalActorCritic | None = None
        best_history: list[float] = []
        best_score = -float("inf")
        weights_path = outputs_dir / weights_filename_for_profile(profile)

        for trial in range(2):
            seed = DEFAULT_RANDOM_SEED + idx * 101 + trial * 37
            agent, history = train_profile(profile, outputs_dir, episodes=episodes, seed=seed)
            ev = evaluate_policy(agent, profile=profile, use_fixed_point=True)
            if float(ev["mean_reward"]) > best_score:
                best_score = float(ev["mean_reward"])
                best_agent = agent
                best_history = history

        assert best_agent is not None
        best_agent.save_actor_weights(weights_path)
        histories[profile] = best_history

        rand_eval = evaluate_policy(None, profile=profile)
        fixed_eval = evaluate_policy(best_agent, profile=profile, use_fixed_point=True)
        print(
            f"[{profile.value.upper():10s}] Random={rand_eval['mean_reward']:6.2f} "
            f"-> Int32={fixed_eval['mean_reward']:7.2f} "
            f"| battles={fixed_eval['avg_battles_won']:.2f} "
            f"| sieges={fixed_eval['avg_sieges']:.2f} "
            f"| defends={fixed_eval['avg_defends']:.2f} "
            f"| match={float(fixed_eval['fixed_point_match_rate']) * 100:.2f}%"
        )
        print(f"    Actions: {fixed_eval['action_counts']}")

    save_multi_profile_plot(histories, outputs_dir / TRAINING_PLOT_FILENAME)


if __name__ == "__main__":
    train_all()
