import json
from pathlib import Path

import cv2

BASE = Path(__file__).resolve().parent
FRAMES_DIR = BASE / "frames"
PAIRS_FILE = BASE / "pares.json"
SECOND = 30

FRAMES_DIR.mkdir(exist_ok=True)


def extract(video_path, out_path):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"ERROR: no se pudo abrir {video_path}")
        return False
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        target = int(round(SECOND * fps))
        if total and target >= total:
            print(f"AVISO: {video_path.name} dura {total / fps:.1f}s, se usa el ultimo frame")
            target = total - 1
        cap.set(cv2.CAP_PROP_POS_FRAMES, target)
        ok, frame = cap.read()
        if not ok:
            print(f"ERROR: no se pudo leer el frame {target} de {video_path.name}")
            return False
        cv2.imwrite(str(out_path), frame)
        return out_path.exists()
    finally:
        cap.release()


def main():
    pairs = json.loads(PAIRS_FILE.read_text(encoding="utf-8"))
    created = 0
    for pair in pairs:
        ts = pair["timestamp"]
        jobs = [
            (BASE / "front" / pair["front"], FRAMES_DIR / f"{ts}.jpg"),
            (BASE / "rear" / pair["rear"], FRAMES_DIR / f"{ts}_rear.jpg"),
        ]
        for video, out in jobs:
            if extract(video, out):
                created += 1

    on_disk = len(list(FRAMES_DIR.glob("*.jpg")))
    print(f"Pares procesados: {len(pairs)} | Frames extraidos: {created} | JPG en disco: {on_disk}")


if __name__ == "__main__":
    main()
