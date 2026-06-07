"""Save/Load system for game progression persistence."""
import json
import os

SAVE_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "savegame.json")


def save_game(unlocked, upgrades, coins, score, lives):
    """Save game state to file."""
    data = {
        "unlocked": {f"{k[0]},{k[1]}": v for k, v in unlocked.items()},
        "upgrades": upgrades,
        "coins": coins,
        "score": score,
        "lives": lives,
    }
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False


def load_game():
    """Load game state from file. Returns None if no save exists."""
    if not os.path.exists(SAVE_FILE):
        return None
    try:
        with open(SAVE_FILE, "r") as f:
            data = json.load(f)
        # Convert string keys back to tuples
        unlocked = {}
        for k, v in data.get("unlocked", {}).items():
            w, l = k.split(",")
            unlocked[(int(w), int(l))] = v
        return {
            "unlocked": unlocked,
            "upgrades": data.get("upgrades", {}),
            "coins": data.get("coins", 0),
            "score": data.get("score", 0),
            "lives": data.get("lives", 3),
        }
    except Exception:
        return None


def delete_save():
    """Delete save file."""
    if os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)
