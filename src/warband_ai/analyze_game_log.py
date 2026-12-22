"""Analyze real in-game telemetry from Warband savegames or rgl_log.txt (Full Calradia v2)."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

from warband_ai.constants import StrategyAction

DEFAULT_SAVE_DIR: Path = (
    Path.home() / "Documents" / "Mount&Blade Warband Savegames" / "ML_Strategy_Vassal"
)
DEFAULT_RGL_LOG_PATH: Path = Path(r"C:\Program Files (x86)\Mount&Blade Warband\rgl_log.txt")
PROFILE_NAMES: dict[int, str] = {0: "AGGRESSIVE", 1: "BALANCED", 2: "DEFENSIVE"}
SPEC_NAMES: dict[int, str] = {-1: "NONE", 0: "COMBAT", 1: "STRATEGY", 2: "TRADE", 3: "DEFENSE"}

TELEMETRY_PATTERN = re.compile(
    r"\[ML_VASSAL\][ _]+lord=(?P<lord>.+?)[ _]+day=(?P<day>-?\d+)[ _]+profile=(?P<profile>\d+)[ _]+"
    r"healthy=(?P<healthy>\d+)[ _]+total=(?P<total>\d+)[ _]+gold=(?P<gold>-?\d+)[ _]+"
    r"morale=(?P<morale>-?\d+)[ _]+action=(?P<action>\d+)"
)
TRADE_PATTERN = re.compile(
    r"\[ML_TRADE\][ _]+lord=(?P<lord>.+?)[ _]+op=(?P<op>BUY|SELL)[ _]+town=(?P<town>.+?)[ _]+"
    r"(?:cost|profit)=(?P<amount>-?\d+)(?:[ _]+tax=(?P<tax>-?\d+))?[ _]+gold=(?P<gold>-?\d+)"
)
SPEC_PATTERN = re.compile(
    r"\[ML_SPEC\][ _]+lord=(?P<lord>.+?)[ _]+chosen=(?P<chosen>-?\d+)[ _]+suggested=(?P<suggested>-?\d+)"
)
RECRUIT_PATTERN = re.compile(
    r"\[ML_RECRUIT\][ _]+lord=(?P<lord>.+?)[ _]+hired=(?P<hired>\d+)[ _]+cost=(?P<cost>\d+)[ _]+gold_left=(?P<gold>-?\d+)"
)
GARRISON_PATTERN = re.compile(
    r"\[ML_GARRISON\][ _]+lord=(?P<lord>.+?)[ _]+center=(?P<center>.+?)[ _]+trained=(?P<trained>\d+)"
)
SUPPORT_PATTERN = re.compile(
    r"\[ML_SUPPORT\][ _]+lord=(?P<lord>.+?)[ _]+reinforced_player=(?P<count>\d+)"
)


def parse_all_telemetry(path: Path) -> dict[str, list[dict[str, str | int]]]:
    if not path.exists():
        return {"decisions": [], "trades": [], "specs": [], "recruits": [], "garrisons": [], "supports": []}
    text = path.read_bytes().decode("latin1", errors="ignore")

    decisions = [
        {
            "lord": m.group("lord").replace("_", " ").strip(),
            "day": int(m.group("day")),
            "profile": PROFILE_NAMES.get(int(m.group("profile")), "UNKNOWN"),
            "healthy": int(m.group("healthy")),
            "total": int(m.group("total")),
            "gold": int(m.group("gold")),
            "morale": int(m.group("morale")),
            "action": StrategyAction(int(m.group("action"))).name,
        }
        for m in TELEMETRY_PATTERN.finditer(text)
    ]
    trades = [
        {
            "lord": m.group("lord").replace("_", " ").strip(),
            "op": m.group("op"),
            "town": m.group("town").replace("_", " ").strip(),
            "amount": int(m.group("amount")),
            "tax": int(m.group("tax")) if m.group("tax") else 0,
            "gold": int(m.group("gold")),
        }
        for m in TRADE_PATTERN.finditer(text)
    ]
    specs = [
        {
            "lord": m.group("lord").replace("_", " ").strip(),
            "chosen": SPEC_NAMES.get(int(m.group("chosen")), "UNKNOWN"),
            "suggested": SPEC_NAMES.get(int(m.group("suggested")), "NONE"),
        }
        for m in SPEC_PATTERN.finditer(text)
    ]
    recruits = [
        {
            "lord": m.group("lord").replace("_", " ").strip(),
            "hired": int(m.group("hired")),
            "cost": int(m.group("cost")),
            "gold": int(m.group("gold")),
        }
        for m in RECRUIT_PATTERN.finditer(text)
    ]
    garrisons = [
        {
            "lord": m.group("lord").replace("_", " ").strip(),
            "center": m.group("center").replace("_", " ").strip(),
            "trained": int(m.group("trained")),
        }
        for m in GARRISON_PATTERN.finditer(text)
    ]
    supports = [
        {
            "lord": m.group("lord").replace("_", " ").strip(),
            "count": int(m.group("count")),
        }
        for m in SUPPORT_PATTERN.finditer(text)
    ]
    return {
        "decisions": decisions,
        "trades": trades,
        "specs": specs,
        "recruits": recruits,
        "garrisons": garrisons,
        "supports": supports,
    }


def find_latest_savegame(save_dir: Path = DEFAULT_SAVE_DIR) -> Path | None:
    if not save_dir.exists():
        return None
    savs = sorted(save_dir.glob("*.sav"), key=lambda p: p.stat().st_mtime, reverse=True)
    return savs[0] if savs else None


def summarize_all(data: dict[str, list[dict[str, str | int]]], source_label: str) -> None:
    decisions = data["decisions"]
    if not decisions:
        print(f"No [ML_VASSAL] telemetry found in {source_label}.")
        return

    print(f"=== WARBAND FULL CALRADIA TELEMETRY ({len(decisions)} decisions) ===")
    print(f"Source: {source_label}")

    by_lord: dict[str, list[dict[str, str | int]]] = defaultdict(list)
    for d in decisions:
        by_lord[str(d["lord"])].append(d)

    for lord, rows in by_lord.items():
        act_counts = Counter(str(r["action"]) for r in rows)
        last = rows[-1]
        print(
            f"\n* {lord} ({len(rows)} ticks) | Last: Day {last['day']} [{last['profile']}] "
            f"Troops {last['healthy']}/{last['total']} Gold {last['gold']}"
        )
        print(f"  Actions: {dict(act_counts)}")

    if data["trades"]:
        total_tax = sum(int(t["tax"]) for t in data["trades"])
        print(f"\n=== TRADE EVENTS ({len(data['trades'])}) | Total Tax Paid to Player: {total_tax} denars ===")
        for t in data["trades"][-8:]:
            print(f"  {t['lord']} {t['op']} @ {t['town']} | amt={t['amount']} | tax={t['tax']} | gold={t['gold']}")

    if data["garrisons"]:
        print(f"\n=== DEFENSE GARRISON TRAINING ({len(data['garrisons'])}) ===")
        for g in data["garrisons"][-8:]:
            print(f"  {g['lord']} trained +{g['trained']} garrison troops @ {g['center']}")

    if data["supports"]:
        print(f"\n=== COMBAT REINFORCEMENTS TO PLAYER ({len(data['supports'])}) ===")
        for s in data["supports"][-8:]:
            print(f"  {s['lord']} reinforced player warband with +{s['count']} soldiers")

    if data["recruits"]:
        print(f"\n=== RECRUITMENT EVENTS ({len(data['recruits'])}) ===")
        for r in data["recruits"][-8:]:
            print(f"  {r['lord']} hired +{r['hired']} (cost {r['cost']}) | gold={r['gold']}")

    if data["specs"]:
        print(f"\n=== AUTONOMOUS SPECIALIZATION ({len(data['specs'])}) ===")
        for s in data["specs"][-8:]:
            print(f"  {s['lord']} chose {s['chosen']} (suggested: {s['suggested']})")


def main() -> None:
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
    else:
        latest_sav = find_latest_savegame()
        target = latest_sav if latest_sav is not None else DEFAULT_RGL_LOG_PATH
    data = parse_all_telemetry(target)
    summarize_all(data, str(target))


if __name__ == "__main__":
    main()
