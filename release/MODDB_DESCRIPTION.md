# Calradia ML Strategy Vassal (v1.0) – ModDB Release Description

> **Zero external dependencies! No Python, no WSE2 required.** Just extract into your `Modules/` folder and play.

## Overview (English)
**Calradia ML Strategy Vassal** embeds **Reinforcement Learning (Actor-Critic) neural networks** directly into *Mount & Blade: Warband*’s native Module System using exact fixed-point (`×1000`) integer arithmetic (`99.3%–100%` agreement with float inference).

Instead of Warband’s rigid native state-machine lords, **all ~120 Calradia lords** run a staggered (zero-FPS-drop) ML strategy brain with 3 distinct trained doctrines (**Aggressive**, **Balanced**, **Defensive**), plus full **Phase 2 & 3 RPG/economy mechanics**:

### Key Features
* **Embedded Machine Learning Campaign AI (All ~120 Lords):**
  * Trained via Actor-Critic RL (`12 → 24 → 16 → 6` ReLU MLP) across 3 doctrines: **Aggressive**, **Balanced**, and **Defensive**.
  * Fixes classic Native AI weaknesses: frontline castle scoring (`garrison + distance×2`), winnable enemy selection, tactical retreat against overwhelming odds (`>135%`), and real gold-based troop recruitment.
  * Runs on a staggered 1/8-per-hour schedule across all Calradia lords with **zero FPS drop**.
* **Player Vassal Management & Kingdom Perks:**
  * **Personal Equipment & Inventory:** Inspect and manage your vassals’ gear directly from dialogue.
  * **4 Specialization Paths (Combat / Strategy / Trade / Defense):** Your vassals request your counsel before deciding, then weigh your suggestion against their Warband skill points to decide autonomously:
    * **Combat:** Request **+10 ready soldiers** directly for your warband (2-day cooldown).
    * **Defense:** Automatically trains **+8 garrison troops/day** for your kingdom’s weakest castle or town.
    * **Trade:** Conducts town-to-town commerce with personal gold and pays **30% of net profit** directly to your treasury.
    * **Strategy:** Balanced opportunistic warfare, recruitment, and fief defense.
* **Two Start Options:**
  * **Quick-Start (Praven Kingdom):** Start immediately ruling Praven with 4 distinct ML vassals (**Lord Kaelen**, **Lord Varek**, **Lord Orin**, **Lord Aldric**) and skip the ambush intro.
  * **Normal Native Start:** Classic zero-to-hero Calradia start with all ~120 lords powered by ML AI.
* **Bilingual Support:** Full **English** and **Turkish (Türkçe)** localization built in.

### Benchmark: Native-like AI vs. Embedded ML Int32 AI (80 Episodes)
| Doctrine | Native-like AI Reward | ML Int32 AI Reward | Avg Wins (Native → ML) | Behavioral Divergence |
| :--- | :---: | :---: | :---: | :---: |
| **Aggressive** | -189.42 | **+463.92** | `1.59` → **`32.70`** | **85.7%** |
| **Balanced** | -172.49 | **+576.14** | `1.59` → **`43.71`** | **80.3%** |
| **Defensive** | -159.62 | **+605.74** | `1.59` → **`45.19`** | **89.9%** |

### Installation
1. Download `ML_Strategy_Vassal_v1.0_ModDB.zip`.
2. Extract the `ML_Strategy_Vassal` folder into `.../Mount&Blade Warband/Modules/`.
3. Open Warband Launcher, select **ML_Strategy_Vassal**, and start a New Game!

---

## Türkçe Özet
**Calradia ML Strategy Vassal**, Makine Öğrenmesi (Reinforcement Learning) ile eğitilmiş sinir ağı ağırlıklarını hiçbir ek kurulum (Python/WSE2) gerektirmeden doğrudan *Mount & Blade: Warband* içine gömer.
* Calradia’daki **tüm ~120 derebeyi** sıralı (FPS kayıpsız) ML strateji beyniyle oynar (**Agresif / Dengeli / Savunmacı**).
* Kendi derebeylerinin **ekipman/envanterini** yönetebilir, **Savaş** (orduna +10 asker desteği), **Savunma** (en zayıf kaleye günde +8 garnizon), **Ticaret** (şehirler arası ticaret + hazinene %30 vergi) ve **Strateji** uzmanlaşmaları için **öneri** sunabilirsin.
* Kurulum: İndirdiğin `ML_Strategy_Vassal` klasörünü `Mount&Blade Warband/Modules/` içine at ve Launcher’dan seçip oyna!
