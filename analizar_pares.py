import json
from pathlib import Path

import cv2

BASE = Path(__file__).resolve().parent
FRAMES_DIR = BASE / "frames"
PAIRS_FILE = BASE / "pares.json"
OUTPUT = BASE / "pares_candidatos.json"

MIN_BRIGHTNESS = 40
MIN_CONTRAST = 15


def measure(image_path):
    img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return None
    return float(img.mean()), float(img.std())


def main():
    pairs = json.loads(PAIRS_FILE.read_text(encoding="utf-8"))

    candidates = []
    rejected = []

    for pair in pairs:
        ts = pair["timestamp"]
        checks = {}
        for cam, filename in (("front", f"{ts}.jpg"), ("rear", f"{ts}_rear.jpg")):
            metrics = measure(FRAMES_DIR / filename)
            if metrics is None:
                checks[cam] = None
                continue
            brightness, contrast = metrics
            ok = brightness >= MIN_BRIGHTNESS and contrast >= MIN_CONTRAST
            checks[cam] = {"brightness": brightness, "contrast": contrast, "ok": ok}

        failed = [
            (cam, data)
            for cam, data in checks.items()
            if data is None or not data["ok"]
        ]

        if failed:
            rejected.append({"timestamp": ts, "pair": pair, "failed": failed, "checks": checks})
        else:
            candidates.append(pair)

    candidates.sort(key=lambda p: p["timestamp"])

    OUTPUT.write_text(
        json.dumps(candidates, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Umbrales: brillo >= {MIN_BRIGHTNESS} | contraste >= {MIN_CONTRAST}")
    print(f"Pares totales:     {len(pairs)}")
    print(f"Pares candidatos:  {len(candidates)}")
    print(f"Pares descartados: {len(rejected)}")
    print(f"Guardado en:       {OUTPUT.name}")

    if rejected:
        print("\nDetalle de descartados:")
        for item in rejected:
            ts = item["timestamp"]
            print(f"- {ts}")
            for cam, data in item["failed"]:
                if data is None:
                    print(f"    {cam}: imagen no legible o ausente")
                else:
                    b, c = data["brightness"], data["contrast"]
                    reasons = []
                    if b < MIN_BRIGHTNESS:
                        reasons.append("brillo bajo")
                    if c < MIN_CONTRAST:
                        reasons.append("contraste bajo")
                    print(
                        f"    {cam}: brillo={b:.1f} contraste={c:.1f} "
                        f"({', '.join(reasons)})"
                    )


if __name__ == "__main__":
    main()
