import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
FRONT_DIR = BASE / "front"
REAR_DIR = BASE / "rear"
OUTPUT = BASE / "pares.json"

PATTERN = re.compile(r"^(?P<date>\d{8})(?P<time>\d{6})_(?P<seq>\d{4})(?P<rear>_A)?\.mp4$", re.IGNORECASE)


def index_by_key(directory, is_rear):
    files = {}
    for path in sorted(directory.glob("*.mp4")):
        match = PATTERN.match(path.name)
        if not match:
            continue
        if bool(match.group("rear")) != is_rear:
            continue
        key = f"{match.group('date')}{match.group('time')}_{match.group('seq')}"
        files[key] = path.name
    return files


def main():
    front = index_by_key(FRONT_DIR, is_rear=False)
    rear = index_by_key(REAR_DIR, is_rear=True)

    pairs = []
    missing = []
    for key in sorted(front):
        if key in rear:
            timestamp = key[8:14]
            pairs.append({"front": front[key], "rear": rear[key], "timestamp": timestamp})
        else:
            missing.append(front[key])

    with OUTPUT.open("w", encoding="utf-8") as fh:
        json.dump(pairs, fh, ensure_ascii=False, indent=2)

    print(f"Front: {len(front)} | Rear: {len(rear)} | Pares: {len(pairs)}")
    if missing:
        print(f"Sin pareja ({len(missing)}): {missing}")

    for pair in pairs[:5]:
        print(pair)


if __name__ == "__main__":
    main()
