import json
import sys


def fix_range(file, new_range):
    try:
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        experts = data

        for expert in experts:
            expert["followers_range"] = new_range

        with open(file, "w", encoding="utf-8") as f:
            json.dump(experts, f, indent=2)

        print(f"Updated {len(experts)} entries")

    except Exception as e:
        print("Error:", e)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python fix_followers.py '5000+ connections'")
        sys.exit(1)

    print(sys.argv)

    new_v = sys.argv[1]
    fix_range("experts_data/2501_to_5000_connections.json_fixed.json", new_v)
