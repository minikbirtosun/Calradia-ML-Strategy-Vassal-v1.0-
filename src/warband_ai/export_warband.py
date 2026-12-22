"""Export all trained vassal profiles to a standalone Warband Module System script."""

from __future__ import annotations

from pathlib import Path
import numpy as np

from warband_ai.constants import (
    ALL_PROFILES,
    ARTIFACTS_DIR_NAME,
    NUM_ACTIONS,
    NUM_STATE_FEATURES,
    StrategyAction,
    VassalProfile,
    WARBAND_EXPORT_FILENAME,
    WARBAND_FIXED_POINT_SCALE,
    WARBAND_REG_INPUT_START,
    WARBAND_REG_OUTPUT_ACTION,
)
from warband_ai.policy_network import VassalActorCritic
from warband_ai.train import weights_filename_for_profile

MIN_INT32_SENTINEL: int = -2000000000
PROFILE_ID_MAP: dict[VassalProfile, int] = {
    VassalProfile.AGGRESSIVE: 0,
    VassalProfile.BALANCED: 1,
    VassalProfile.DEFENSIVE: 2,
}


def _quantize(arr: np.ndarray, scale: int = WARBAND_FIXED_POINT_SCALE) -> np.ndarray:
    return np.round(arr * scale).astype(np.int64)


def _format_layer_ops(
    weights: np.ndarray,
    biases: np.ndarray,
    in_vars: list[str],
    out_prefix: str,
    scale: int,
    apply_relu: bool,
) -> list[str]:
    lines: list[str] = []
    out_dim = weights.shape[1]
    for j in range(out_dim):
        out_var = f'":{out_prefix}_{j}"'
        lines.append('    (assign, ":acc", 0),')
        for i, in_var in enumerate(in_vars):
            w_val = int(weights[i, j])
            if w_val == 0:
                continue
            lines.append(f'    (store_mul, ":term", {in_var}, {w_val}),')
            lines.append('    (val_add, ":acc", ":term"),')
        lines.append(f'    (val_div, ":acc", {scale}),')
        b_val = int(biases[j])
        if b_val != 0:
            lines.append(f'    (val_add, ":acc", {b_val}),')
        if apply_relu:
            lines.append('    (val_max, ":acc", 0),')
        lines.append(f'    (assign, {out_var}, ":acc"),')
    return lines


def _build_profile_script_block(
    profile: VassalProfile,
    weights_path: Path,
    scale: int = WARBAND_FIXED_POINT_SCALE,
) -> tuple[str, int]:
    data = np.load(weights_path)
    w1 = _quantize(data["w1"], scale)
    b1 = _quantize(data["b1"], scale)
    w2 = _quantize(data["w2"], scale)
    b2 = _quantize(data["b2"], scale)
    w_pi = _quantize(data["w_pi"], scale)
    b_pi = _quantize(data["b_pi"], scale)

    in_vars = [f"reg{WARBAND_REG_INPUT_START + i}" for i in range(NUM_STATE_FEATURES)]
    h1_vars = [f'":h1_{j}"' for j in range(w1.shape[1])]
    h2_vars = [f'":h2_{j}"' for j in range(w2.shape[1])]

    ops: list[str] = []
    ops.extend(_format_layer_ops(w1, b1, in_vars, "h1", scale, apply_relu=True))
    ops.extend(_format_layer_ops(w2, b2, h1_vars, "h2", scale, apply_relu=True))
    ops.extend(_format_layer_ops(w_pi, b_pi, h2_vars, "logit", scale, apply_relu=False))

    ops.append(f'    (assign, ":best_action", {int(StrategyAction.FOLLOW_PLAYER)}),')
    ops.append(f'    (assign, ":best_score", {MIN_INT32_SENTINEL}),')
    for action_idx in range(NUM_ACTIONS):
        ops.append("    (try_begin),")
        ops.append(f'      (gt, ":logit_{action_idx}", ":best_score"),')
        ops.append(f'      (assign, ":best_score", ":logit_{action_idx}"),')
        ops.append(f'      (assign, ":best_action", {action_idx}),')
        ops.append("    (try_end),")
    ops.append(f'    (assign, reg{WARBAND_REG_OUTPUT_ACTION}, ":best_action"),')

    script_name = f"ml_vassal_choose_action_{profile.value}"
    block = f'  ("{script_name}",\n   [\n' + "\n".join(ops) + "\n   ]),"
    return block, len(ops)


def _c_trunc_div(a: int, b: int) -> int:
    return int(a / b)


def simulate_warband_vm_inference(
    weights_path: Path,
    state: np.ndarray,
    scale: int = WARBAND_FIXED_POINT_SCALE,
) -> int:
    data = np.load(weights_path)
    w1 = _quantize(data["w1"], scale)
    b1 = _quantize(data["b1"], scale)
    w2 = _quantize(data["w2"], scale)
    b2 = _quantize(data["b2"], scale)
    w_pi = _quantize(data["w_pi"], scale)
    b_pi = _quantize(data["b_pi"], scale)

    regs = [int(round(float(v) * scale)) for v in state]

    def run_layer(inputs: list[int], w: np.ndarray, b: np.ndarray, relu: bool) -> list[int]:
        outputs: list[int] = []
        for j in range(w.shape[1]):
            acc = 0
            for i, val in enumerate(inputs):
                wv = int(w[i, j])
                if wv != 0:
                    acc += val * wv
            acc = _c_trunc_div(acc, scale) + int(b[j])
            if relu and acc < 0:
                acc = 0
            outputs.append(acc)
        return outputs

    h1 = run_layer(regs, w1, b1, relu=True)
    h2 = run_layer(h1, w2, b2, relu=True)
    logits = run_layer(h2, w_pi, b_pi, relu=False)

    best_action = 0
    best_score = MIN_INT32_SENTINEL
    for idx, score in enumerate(logits):
        if score > best_score:
            best_score = score
            best_action = idx
    return best_action


def export_all_profiles() -> None:
    project_root = Path(__file__).resolve().parents[2]
    outputs_dir = project_root / ARTIFACTS_DIR_NAME
    export_path = outputs_dir / WARBAND_EXPORT_FILENAME

    blocks: list[str] = []
    rng = np.random.default_rng(777)
    test_samples = 300

    for profile in ALL_PROFILES:
        weights_path = outputs_dir / weights_filename_for_profile(profile)
        block, op_count = _build_profile_script_block(profile, weights_path)
        blocks.append(block)

        agent = VassalActorCritic()
        agent.load_actor_weights(weights_path)
        matches = 0
        for _ in range(test_samples):
            s = rng.uniform(0.0, 1.0, size=(NUM_STATE_FEATURES,)).astype(np.float32)
            float_act, _ = agent.select_action(s, deterministic=True)
            vm_act = simulate_warband_vm_inference(weights_path, s)
            if float_act == vm_act:
                matches += 1
        print(
            f"Profile {profile.value:10s} | ops={op_count} "
            f"| Warband VM vs Float match={matches / test_samples * 100:.2f}%"
        )

    dispatcher = f'''  ("ml_vassal_apply_strategy_decision",
   [
    (store_script_param, ":vassal_party", 1),
    (store_script_param, ":profile_id", 2), # 0=Aggressive, 1=Balanced, 2=Defensive
    (store_script_param, ":target_enemy_castle", 3),
    (store_script_param, ":target_friendly_fief", 4),
    (store_script_param, ":target_enemy_party", 5),
    (store_script_param, ":target_village", 6),
    (store_script_param, ":rest_town", 7),

    (try_begin),
      (eq, ":profile_id", {PROFILE_ID_MAP[VassalProfile.AGGRESSIVE]}),
      (call_script, "script_ml_vassal_choose_action_aggressive"),
    (else_try),
      (eq, ":profile_id", {PROFILE_ID_MAP[VassalProfile.DEFENSIVE]}),
      (call_script, "script_ml_vassal_choose_action_defensive"),
    (else_try),
      (call_script, "script_ml_vassal_choose_action_balanced"),
    (try_end),
    (assign, ":chosen_action", reg{WARBAND_REG_OUTPUT_ACTION}),

    (try_begin),
      (eq, ":chosen_action", {int(StrategyAction.FOLLOW_PLAYER)}),
      (party_set_ai_behavior, ":vassal_party", ai_bhvr_escort_party),
      (party_set_ai_object, ":vassal_party", "p_main_party"),
    (else_try),
      (eq, ":chosen_action", {int(StrategyAction.SIEGE_ENEMY_CASTLE)}),
      (party_set_ai_behavior, ":vassal_party", ai_bhvr_attack_party),
      (party_set_ai_object, ":vassal_party", ":target_enemy_castle"),
    (else_try),
      (eq, ":chosen_action", {int(StrategyAction.DEFEND_FRIENDLY_FIEF)}),
      (party_set_ai_behavior, ":vassal_party", ai_bhvr_patrol_party),
      (party_set_ai_object, ":vassal_party", ":target_friendly_fief"),
    (else_try),
      (eq, ":chosen_action", {int(StrategyAction.ENGAGE_ENEMY_PARTY)}),
      (party_set_ai_behavior, ":vassal_party", ai_bhvr_attack_party),
      (party_set_ai_object, ":vassal_party", ":target_enemy_party"),
    (else_try),
      (eq, ":chosen_action", {int(StrategyAction.RECRUIT_AT_VILLAGE)}),
      (party_set_ai_behavior, ":vassal_party", ai_bhvr_travel_to_party),
      (party_set_ai_object, ":vassal_party", ":target_village"),
    (else_try),
      (party_set_ai_behavior, ":vassal_party", ai_bhvr_travel_to_party),
      (party_set_ai_object, ":vassal_party", ":rest_town"),
    (try_end),
   ]),'''

    header = (
        "# Auto-generated Warband Module System scripts for ML Strategy Vassal\n"
        "# Contains 3 trained RL profiles: Aggressive (0), Balanced (1), Defensive (2).\n"
        "# Append ML_VASSAL_SCRIPTS to `scripts` in `module_scripts.py`.\n\n"
        "from header_common import *\n"
        "from header_operations import *\n"
        "from header_parties import *\n\n"
    )
    full_text = header + "ML_VASSAL_SCRIPTS = [\n" + "\n\n".join(blocks) + "\n\n" + dispatcher + "\n]\n"
    export_path.write_text(full_text, encoding="utf-8")
    print(f"Exported multi-profile Warband script to: {export_path}")


if __name__ == "__main__":
    export_all_profiles()
