"""Compact NumPy Actor-Critic MLP designed for exact Warband fixed-point export."""

from __future__ import annotations

from pathlib import Path
import numpy as np

from warband_ai.constants import (
    CLIP_GRAD_NORM,
    DEFAULT_RANDOM_SEED,
    ENTROPY_COEF,
    HIDDEN_LAYER_1_SIZE,
    HIDDEN_LAYER_2_SIZE,
    LEARNING_RATE,
    NUM_ACTIONS,
    NUM_STATE_FEATURES,
    VALUE_LOSS_COEF,
    WARBAND_FIXED_POINT_SCALE,
)

ADAM_BETA1: float = 0.9
ADAM_BETA2: float = 0.999
ADAM_EPS: float = 1e-8
PROB_EPS: float = 1e-8


def _relu(x: np.ndarray) -> np.ndarray:
    return np.maximum(0.0, x)


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    exp_vals = np.exp(shifted)
    return exp_vals / np.sum(exp_vals, axis=-1, keepdims=True)


class AdamOptimizer:
    """Lightweight Adam optimizer for named NumPy parameter dictionaries."""

    def __init__(self, params: dict[str, np.ndarray], lr: float = LEARNING_RATE) -> None:
        self.lr = lr
        self.t = 0
        self.m = {k: np.zeros_like(v) for k, v in params.items()}
        self.v = {k: np.zeros_like(v) for k, v in params.items()}

    def step(self, params: dict[str, np.ndarray], grads: dict[str, np.ndarray]) -> None:
        self.t += 1
        total_norm = np.sqrt(sum(float(np.sum(g * g)) for g in grads.values()))
        clip_scale = min(1.0, CLIP_GRAD_NORM / (total_norm + ADAM_EPS))

        for name, param in params.items():
            grad = grads[name] * clip_scale
            self.m[name] = ADAM_BETA1 * self.m[name] + (1.0 - ADAM_BETA1) * grad
            self.v[name] = ADAM_BETA2 * self.v[name] + (1.0 - ADAM_BETA2) * (grad * grad)

            m_hat = self.m[name] / (1.0 - ADAM_BETA1**self.t)
            v_hat = self.v[name] / (1.0 - ADAM_BETA2**self.t)
            param -= self.lr * m_hat / (np.sqrt(v_hat) + ADAM_EPS)


class VassalActorCritic:
    """Compact ReLU MLP Actor-Critic agent.

    Only the actor weights (w1, b1, w2, b2, w_pi, b_pi) are exported to Warband.
    """

    def __init__(self, seed: int = DEFAULT_RANDOM_SEED, lr: float = LEARNING_RATE) -> None:
        self._rng = np.random.default_rng(seed)

        def he_init(fan_in: int, fan_out: int, scale: float = 1.0) -> np.ndarray:
            std = scale * np.sqrt(2.0 / fan_in)
            return self._rng.normal(0.0, std, size=(fan_in, fan_out)).astype(np.float64)

        self.params: dict[str, np.ndarray] = {
            # Actor layers (exported to Warband)
            "w1": he_init(NUM_STATE_FEATURES, HIDDEN_LAYER_1_SIZE),
            "b1": np.zeros(HIDDEN_LAYER_1_SIZE, dtype=np.float64),
            "w2": he_init(HIDDEN_LAYER_1_SIZE, HIDDEN_LAYER_2_SIZE),
            "b2": np.zeros(HIDDEN_LAYER_2_SIZE, dtype=np.float64),
            "w_pi": he_init(HIDDEN_LAYER_2_SIZE, NUM_ACTIONS, scale=0.1),
            "b_pi": np.zeros(NUM_ACTIONS, dtype=np.float64),
            # Critic layers (used only during RL training)
            "cw1": he_init(NUM_STATE_FEATURES, HIDDEN_LAYER_1_SIZE),
            "cb1": np.zeros(HIDDEN_LAYER_1_SIZE, dtype=np.float64),
            "cw2": he_init(HIDDEN_LAYER_1_SIZE, HIDDEN_LAYER_2_SIZE),
            "cb2": np.zeros(HIDDEN_LAYER_2_SIZE, dtype=np.float64),
            "w_v": he_init(HIDDEN_LAYER_2_SIZE, 1, scale=0.1),
            "b_v": np.zeros(1, dtype=np.float64),
        }
        self.optimizer = AdamOptimizer(self.params, lr=lr)

    def forward_actor(self, states: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        z1 = states @ self.params["w1"] + self.params["b1"]
        h1 = _relu(z1)
        z2 = h1 @ self.params["w2"] + self.params["b2"]
        h2 = _relu(z2)
        logits = h2 @ self.params["w_pi"] + self.params["b_pi"]
        return logits, z1, h1, z2, h2

    def forward_critic(self, states: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        z1 = states @ self.params["cw1"] + self.params["cb1"]
        h1 = _relu(z1)
        z2 = h1 @ self.params["cw2"] + self.params["cb2"]
        h2 = _relu(z2)
        values = (h2 @ self.params["w_v"] + self.params["b_v"]).squeeze(-1)
        return values, z1, h1, z2, h2

    def select_action(self, state: np.ndarray, deterministic: bool = False) -> tuple[int, float]:
        s = state.reshape(1, -1).astype(np.float64)
        logits, *_ = self.forward_actor(s)
        values, *_ = self.forward_critic(s)
        probs = _softmax(logits)[0]
        if deterministic:
            action = int(np.argmax(logits[0]))
        else:
            action = int(self._rng.choice(NUM_ACTIONS, p=probs))
        return action, float(values[0])

    def update(
        self,
        states: np.ndarray,
        actions: np.ndarray,
        returns: np.ndarray,
        advantages: np.ndarray,
    ) -> dict[str, float]:
        """Run one A2C gradient step on an episode batch."""
        batch_size = float(states.shape[0])
        adv = (advantages - np.mean(advantages)) / (np.std(advantages) + PROB_EPS)

        # Actor forward + gradients
        logits, az1, ah1, az2, ah2 = self.forward_actor(states)
        probs = _softmax(logits)
        log_probs = np.log(probs + PROB_EPS)

        one_hot = np.zeros_like(probs)
        one_hot[np.arange(len(actions)), actions] = 1.0

        # Policy gradient: d(-adv * log pi(a|s)) / d(logits) = adv * (probs - one_hot) / N
        d_logits_pg = (adv[:, None] * (probs - one_hot)) / batch_size

        # Entropy bonus gradient: maximize H = -sum(p * log p) => minimize sum(p * log p)
        entropy_per_sample = -np.sum(probs * log_probs, axis=-1)
        d_logits_ent = (
            ENTROPY_COEF
            * probs
            * (log_probs + entropy_per_sample[:, None])
            / batch_size
        )
        d_logits = d_logits_pg + d_logits_ent

        g_w_pi = ah2.T @ d_logits
        g_b_pi = np.sum(d_logits, axis=0)
        d_ah2 = d_logits @ self.params["w_pi"].T
        d_az2 = d_ah2 * (az2 > 0.0)
        g_w2 = ah1.T @ d_az2
        g_b2 = np.sum(d_az2, axis=0)
        d_ah1 = d_az2 @ self.params["w2"].T
        d_az1 = d_ah1 * (az1 > 0.0)
        g_w1 = states.T @ d_az1
        g_b1 = np.sum(d_az1, axis=0)

        # Critic forward + gradients (MSE loss)
        values, cz1, ch1, cz2, ch2 = self.forward_critic(states)
        v_diff = values - returns
        d_val = (VALUE_LOSS_COEF * 2.0 * v_diff / batch_size)[:, None]

        g_w_v = ch2.T @ d_val
        g_b_v = np.sum(d_val, axis=0)
        d_ch2 = d_val @ self.params["w_v"].T
        d_cz2 = d_ch2 * (cz2 > 0.0)
        g_cw2 = ch1.T @ d_cz2
        g_cb2 = np.sum(d_cz2, axis=0)
        d_ch1 = d_cz2 @ self.params["cw2"].T
        d_cz1 = d_ch1 * (cz1 > 0.0)
        g_cw1 = states.T @ d_cz1
        g_cb1 = np.sum(d_cz1, axis=0)

        grads = {
            "w1": g_w1,
            "b1": g_b1,
            "w2": g_w2,
            "b2": g_b2,
            "w_pi": g_w_pi,
            "b_pi": g_b_pi,
            "cw1": g_cw1,
            "cb1": g_cb1,
            "cw2": g_cw2,
            "cb2": g_cb2,
            "w_v": g_w_v,
            "b_v": g_b_v,
        }
        self.optimizer.step(self.params, grads)

        policy_loss = float(-np.mean(adv * np.sum(one_hot * log_probs, axis=-1)))
        value_loss = float(np.mean(v_diff * v_diff))
        entropy = float(np.mean(entropy_per_sample))
        return {
            "policy_loss": policy_loss,
            "value_loss": value_loss,
            "entropy": entropy,
        }

    def predict_fixed_point(self, state: np.ndarray, scale: int = WARBAND_FIXED_POINT_SCALE) -> int:
        """Simulate exact Warband Module System integer inference."""
        x_int = np.round(state * scale).astype(np.int64)
        w1 = np.round(self.params["w1"] * scale).astype(np.int64)
        b1 = np.round(self.params["b1"] * scale).astype(np.int64)
        w2 = np.round(self.params["w2"] * scale).astype(np.int64)
        b2 = np.round(self.params["b2"] * scale).astype(np.int64)
        w_pi = np.round(self.params["w_pi"] * scale).astype(np.int64)
        b_pi = np.round(self.params["b_pi"] * scale).astype(np.int64)

        h1 = np.maximum(0, (x_int @ w1) // scale + b1)
        h2 = np.maximum(0, (h1 @ w2) // scale + b2)
        logits = (h2 @ w_pi) // scale + b_pi
        return int(np.argmax(logits))

    def save_actor_weights(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(
            path,
            w1=self.params["w1"],
            b1=self.params["b1"],
            w2=self.params["w2"],
            b2=self.params["b2"],
            w_pi=self.params["w_pi"],
            b_pi=self.params["b_pi"],
        )

    def load_actor_weights(self, path: Path) -> None:
        data = np.load(path)
        for key in ("w1", "b1", "w2", "b2", "w_pi", "b_pi"):
            self.params[key] = data[key].astype(np.float64)
