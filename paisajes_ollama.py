import base64
import json
import urllib.error
import urllib.request
from pathlib import Path

import cv2

BASE = Path(__file__).resolve().parent
FRAMES_DIR = BASE / "frames"
INPUT = BASE / "pares_candidatos.json"
OUTPUT = BASE / "pares_paisajes.json"

API_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5vl:3b"
MAX_SIDE = 1024
PROMPT = (
    "¿Esta imagen de cámara de auto muestra un paisaje bonito "
    "(naturaleza, árboles, cielo, campo, carretera escénica)? "
    "Responde SOLO con la palabra SI o NO."
)


def encode_image(path):
    img = cv2.imread(str(path))
    if img is None:
        raise ValueError(f"no se pudo leer {path}")
    height, width = img.shape[:2]
    scale = MAX_SIDE / max(height, width)
    if scale < 1:
        img = cv2.resize(
            img,
            (int(width * scale), int(height * scale)),
            interpolation=cv2.INTER_AREA,
        )
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok:
        raise ValueError(f"no se pudo codificar {path}")
    return base64.b64encode(buf.tobytes()).decode("ascii")



def ask_ollama(image_b64):
    payload = json.dumps(
        {
            "model": MODEL,
            "prompt": PROMPT,
            "images": [image_b64],
            "stream": False,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        API_URL, data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    raw = (body.get("response") or "").strip().upper()
    if raw.startswith("SI") or raw.startswith("SÍ"):
        return "SI", raw
    if raw.startswith("NO"):
        return "NO", raw
    return "NO", raw


def main():
    pairs = json.loads(INPUT.read_text(encoding="utf-8"))
    selected = []
    passed = []
    errors = 0

    for pair in pairs:
        ts = pair["timestamp"]
        image_path = FRAMES_DIR / f"{ts}.jpg"
        if not image_path.exists():
            print(f"ERROR {ts}: no existe {image_path.name}", flush=True)
            errors += 1
            continue
        try:
            answer, raw = ask_ollama(encode_image(image_path))
        except urllib.error.URLError as exc:
            print(f"ERROR {ts}: no se pudo conectar a Ollama ({exc})", flush=True)
            errors += 1
            continue
        except Exception as exc:
            print(f"ERROR {ts}: {exc}", flush=True)
            errors += 1
            continue

        print(f"[{len(selected) + errors}/{len(pairs)}] {ts}: {answer} (respuesta: {raw!r})", flush=True)
        if answer == "SI":
            selected.append(pair)
            passed.append(ts)

    selected.sort(key=lambda p: p["timestamp"])
    OUTPUT.write_text(
        json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n=== RESUMEN ===")
    print(f"Paisajes encontrados: {len(selected)} de {len(pairs)}")
    if errors:
        print(f"Errores: {errors}")
    print("Timestamps SI:", ", ".join(passed) if passed else "(ninguno)")
    print(f"Guardado en: {OUTPUT.name}")


if __name__ == "__main__":
    main()
