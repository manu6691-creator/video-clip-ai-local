import sys
import base64
from pathlib import Path

import cv2
import numpy as np
import requests

MAX_SIDE = 1024
TIMEOUT = 300
MODEL = "qwen2.5vl:3b"
API_URL = "http://localhost:11434/api/generate"


def _encode(path: Path) -> str:
    data = path.read_bytes()
    img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"no se pudo decodificar la imagen: {path}")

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
        raise ValueError(f"no se pudo codificar la imagen: {path}")
    return base64.b64encode(buf.tobytes()).decode("ascii")


def analizar_imagen(ruta_imagen: str, prompt: str = "Describe esta imagen en detalle. ¿Qué ves?") -> str:
    img_path = Path(ruta_imagen)
    if not img_path.exists():
        return f"Error: la imagen no existe en {ruta_imagen}"

    try:
        imagen_base64 = _encode(img_path)
    except Exception as exc:
        return f"Error: {exc}"

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "images": [imagen_base64],
        "stream": False,
    }

    try:
        response = requests.post(API_URL, json=payload, timeout=TIMEOUT)
        if response.status_code == 200:
            return response.json().get("response", "Sin respuesta del modelo")
        else:
            return f"Error HTTP {response.status_code}: {response.text}"
    except requests.exceptions.ConnectionError:
        return "Error: No se pudo conectar a Ollama. Verifica que esté corriendo (ollama serve)."
    except requests.exceptions.Timeout:
        return f"Error: Timeout. El modelo tardó más de {TIMEOUT} segundos en responder."

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python analizar_imagen.py <ruta_imagen> [prompt]")
        sys.exit(1)

    ruta = sys.argv[1]
    prompt = sys.argv[2] if len(sys.argv) > 2 else "Describe esta imagen en detalle."

    resultado = analizar_imagen(ruta, prompt)
    print(resultado)
