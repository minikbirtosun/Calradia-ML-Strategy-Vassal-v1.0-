# Calradia ML Strategy Vassal (Mount & Blade: Warband)

An end-to-end **Reinforcement Learning → Fixed-Point Warband Module System** pipeline that embeds trained neural-network campaign AI directly into *Mount & Blade: Warband* with **zero runtime dependencies** for players (no Python, no WSE2 required).

![Training Progress](outputs/training_progress.png)

## Architecture (Option A: Embedded Fixed-Point ML)
1. **Surrogate Campaign Environment** (`src/warband_ai/campaign_env.py`): Lightweight Warband campaign simulator whose 12 normalized state features map 1:1 to native Warband Module System operations.
2. **Compact ReLU Actor-Critic RL** (`src/warband_ai/policy_network.py`, `src/warband_ai/train.py`): Trains 3 distinct `12 → 24 → 16 → 6` ReLU MLP doctrines (**Aggressive**, **Balanced**, **Defensive**) purely in NumPy with GAE + Adam.
3. **Exact Fixed-Point Exporter** (`src/warband_ai/export_warband.py`): Quantizes weights (`scale = 1000`), compiles them into native Warband `module_scripts.py` integer operations (`~1,790` ops/inference), and verifies `99.3%–100.0%` agreement against a C-truncating Warband VM simulator.
4. **Automated Mod Builder & Localization** (`src/warband_ai/build_warband_mod.py`): Patches Warband Module System (EN + TR), adds staggered all-Calradia (~120 lords) scheduling, interactive specialization counsel, personal equipment access, town-to-town trade AI, garrison training, and Combat troop reinforcements.
5. **Live Savegame Telemetry Analyzer** (`src/warband_ai/analyze_game_log.py`): Parses `[ML_VASSAL]`, `[ML_TRADE]`, `[ML_GARRISON]`, `[ML_RECRUIT]`, `[ML_SUPPORT]`, and `[ML_SPEC]` telemetry directly from Warband `.sav` files.

## Native-like AI vs. Embedded ML Int32 AI (80 Episodes)
| Profile | Native-like AI Reward | ML Int32 AI Reward | Avg Wins (Native → ML) | Divergence (`ML != Native`) |
| :--- | :---: | :---: | :---: | :---: |
| **Aggressive** | -189.42 | **+463.92** | `1.59` → **`32.70`** | **85.7%** |
| **Balanced** | -172.49 | **+576.14** | `1.59` → **`43.71`** | **80.3%** |
| **Defensive** | -159.62 | **+605.74** | `1.59` → **`45.19`** | **89.9%** |

## Quickstart (Developers)
```bash
pip install -r requirements.txt

# 1. Train Aggressive, Balanced, and Defensive policies
PYTHONPATH=src python -m warband_ai.train

# 2. Export fixed-point Warband Module System scripts & verify VM match
PYTHONPATH=src python -m warband_ai.export_warband

# 3. Verify behavioral divergence against Native-like rule AI
PYTHONPATH=src python -m warband_ai.verify_behavior_divergence

# 4. Analyze live telemetry from your latest Warband savegame
PYTHONPATH=src python -m warband_ai.analyze_game_log
```

> **Note on Game Assets:** Original TaleWorlds Native game assets and Module System files are excluded from this repository via `.gitignore`. Download the ready-to-play compiled mod package from **ModDB**.
