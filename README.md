# 🎥 video-clip-ai-local

Pipeline 100% local para convertir horas de grabación de cámara (dashcam) en clips cortos con paisajes seleccionados automáticamente mediante visión por computadora y un modelo de lenguaje multimodal. Sin nube, sin APIs de pago, **$0 de costo operativo**. Además incluye `analizar_imagen.py`, una utilidad para **describir imágenes** (y responder preguntas sobre ellas) con el mismo modelo de visión local.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Ollama](https://img.shields.io/badge/Ollama-local-black)](https://ollama.com/)
[![Qwen2.5-VL](https://img.shields.io/badge/Qwen2.5--VL-3B-6A5ACD)](https://ollama.com/library/qwen2.5vl)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/)

---

## ¿Qué hace?

El sistema recibe dos carpetas de video (`front/` y `rear/`), las empareja por timestamp, extrae un frame representativo de cada par, aplica un pre-filtro técnico de calidad de imagen y luego deja que **Qwen2.5-VL** decida si el frame muestra un paisaje bonito. Los pares aprobados se ensamblan en un clip final.

```
front/*.mp4 ──┐
              ├─► [1] Emparejar ─► [2] Extraer frames ─► [3] Pre-filtro técnico
rear/*_A.mp4 ─┘        │                  │                     │
                       ▼                  ▼                     ▼
                   pares.json        frames/*.jpg      pares_candidatos.json
                                                                   │
                                                                   ▼
                                              [4] Clasificar paisajes (Qwen2.5-VL)
                                                                   │
                                                                   ▼
                                                       pares_paisajes.json
                                                                   │
                                                                   ▼
                                                     [5] Ensamblar clip final (ffmpeg)
```

### Etapas del pipeline

| # | Etapa | Script | Entrada | Salida |
|---|-------|--------|---------|--------|
| 1 | Emparejar front/rear por timestamp | `emparejar.py` | `front/`, `rear/` | `pares.json` |
| 2 | Extraer un frame por cámara (seg. 30) | `frames.py` | `pares.json` | `frames/*.jpg` |
| 3 | Pre-filtro técnico (brillo y contraste) | `analizar_pares.py` | `pares.json`, `frames/` | `pares_candidatos.json` |
| 4 | Clasificar paisajes con IA local | `paisajes_ollama.py` | `pares_candidatos.json` | `pares_paisajes.json` |
| 5 | Ensamblar clip final | ffmpeg / script propio | `pares_paisajes.json` | `.mp4` final |

**Detalle de cada etapa**

1. **Emparejar** — indexa los `.mp4` de cada cámara con la regex `YYYYMMDDhhmmss_SSSS[_A].mp4` y empareja `front` con su gemelo `_A` del `rear`. Reporta los archivos sin pareja.
2. **Extraer frames** — abre cada par y captura el frame en el segundo 30 (`SECOND = 30`). Si el video es más corto, usa el último frame disponible.
3. **Pre-filtro técnico** — descarta frames oscuros o planos midiendo la media y la desviación estándar en escala de grises. Umbrales: **brillo ≥ 40** y **contraste ≥ 15**.
4. **Clasificar paisajes** — envía cada frame a Ollama (`qwen2.5vl:3b`) con un prompt que responde `SI`/`NO` según si la imagen muestra naturaleza, cielo, campo o carretera escénica.
5. **Ensamblar** — los timestamps aprobados se cortan y concatenan en el clip final.

---

## Análisis y descripción de imágenes (Qwen2.5-VL)

El repo incluye también `analizar_imagen.py`, una utilidad para **describir una imagen** cualquiera con el modelo de visión local `qwen2.5vl:3b` a través de la API de Ollama. No depende del pipeline de video: le pasas una imagen y devuelve una descripción en texto. También sirve para **hacerle preguntas** sobre la imagen (por ejemplo, intentar leer un cartel o una patente).

```bash
# Descripción general de una imagen
python analizar_imagen.py "C:\ruta\foto.jpg"

# Pregunta personalizada (segundo argumento opcional)
python analizar_imagen.py "C:\ruta\foto.jpg" "¿Qué texto o patente se ve?"
```

Cómo funciona:

- **Redimensiona** el lado mayor a **1024 px** antes de enviar, aplicando la misma lección del hallazgo de abajo (evita la degradación del modelo con resoluciones altas).
- Recodifica la imagen en JPEG (calidad 85) y la envía a `http://localhost:11434/api/generate`.
- Usa un **timeout de 300 s** para dar tiempo a que el modelo cargue en memoria.
- Acepta un **prompt personalizado** como segundo argumento.
- Si Ollama no responde, devuelve un mensaje claro sugiriendo revisar `ollama ps`.

> Para leer textos pequeños (patentes, carteles) conviene recortar y ampliar la zona antes de analizarla. Aun así, un modelo de 3B no siempre puede resolver caracteres muy pequeños o borrosos.

---

## Demo de OCR validado

Prueba real de la utilidad sobre un frame de dashcam (`105636.jpg`) que muestra un auto oscuro estacionado:

- El modelo leyó una patente correctamente con formato de patente chilena: 4 letras + 2 dígitos.
- Se ejecutó en **3 pasadas** —imagen completa y dos recortes ampliados de la zona central— con **resultado consistente** en las tres.
- Lectura **validada contra la imagen real**.

> Aun así, el OCR de un modelo de 3B puede fallar con textos pequeños o borrosos; conviene validar siempre contra la imagen original.

---

## Generación de datasets desde video

El pipeline no se limita a clasificar paisajes: también puede **extraer telemetría del overlay de la cámara** (hora y velocidad) y estructurarla en un **dataset verificable** listo para análisis.

Flujo:

1. Se recorre una cámara (por ejemplo `rear/`) tomando sus frames.
2. Con el mismo modelo de visión local (`qwen2.5vl:3b`) se lee el **texto superpuesto** (marca de agua) del frame: fecha/hora y velocidad en km/h. Recortar la franja inferior del frame mejora la lectura del overlay.
3. Cada lectura se parsea a campos estructurados (`hora`, `velocidad`) y se conserva el **archivo de origen** para trazabilidad.
4. Se genera un **Excel** con columnas **Hora**, **Velocidad (km/h)** y **Archivo**, más un **gráfico de líneas** (velocidad en el eje vertical, hora en el horizontal).

Ejemplo de salida (61 frames traseros, de 09:38 a 11:36):

| Hora | Velocidad (km/h) | Archivo |
|------|------------------|---------|
| 09:38:48 | 0.0 | `093819_rear.jpg` |
| … | … | … |
| 11:15:05 | 58.3 | `111436_rear.jpg` |
| 11:36:10 | 0.0 | `113604_rear.jpg` |

**Caso de uso: QA de datos de video.** El Excel con gráfico permite auditar la telemetría embebida en la grabación: detectar saltos o inconsistencias de hora, verificar que la velocidad sea coherente con el tramo, distinguir detenciones reales de lecturas dudosas y validar el OCR contra el frame original. El campo `Archivo` mantiene la trazabilidad **foto → fila**, de modo que cada dato del dataset se puede contrastar con la imagen que lo originó.

> Igual que con el OCR de patentes, la telemetría de un modelo de 3B puede tener lecturas puntualmente erróneas; por eso el dataset incluye el nombre del archivo para validar cada fila contra la imagen.

---

## Hallazgos de ingeniería

### 🐛 Debugging: Qwen2.5-VL 3B devolvía basura con imágenes de 2592 px

**Síntoma.** Con frames de resolución nativa (~2592 px de ancho, típico de dashcam), `qwen2.5vl:3b` respondía de forma errática: texto incoherente, respuestas que no eran `SI`/`NO`, o directamente vacías. El modelo parecía "roto".

**Causa.** El modelo de visión resuelve mal la atención sobre imágenes de resolución muy alta tras el preprocesado interno de parches; el exceso de píxeles degrada la salida hasta volverla inútil.

**Solución.** Redimensionar el lado mayor de la imagen a **1024 px** (`MAX_SIDE = 1024`) antes de codificarla en base64 como JPEG (calidad 85). Tras este cambio, las respuestas pasaron a ser consistentes y correctas.

```python
scale = MAX_SIDE / max(height, width)
if scale < 1:
    img = cv2.resize(img, (int(width * scale), int(height * scale)),
                     interpolation=cv2.INTER_AREA)
```

> Regla práctica: **no alimentes a un VLM 3B con imágenes de varios megapíxeles**. 1024 px por lado es el punto dulce entre detalle útil y estabilidad de la respuesta.

### 🌡️ Diagnóstico térmico: 81 °C en idle (causa probable, verificación pendiente)

Se registraron **81 °C en reposo** (máquina sin carga real), medidos con **Core Temp**. Esto es un **síntoma** de disipación insuficiente, no una causa confirmada: el equipo de inferencia local queda térmicamente limitado antes de procesar lotes grandes de frames.

- **Herramienta:** Core Temp monitoreando temperaturas y TDP en tiempo real.
- **Síntoma:** temperatura anormalmente alta en idle, disipación insuficiente pese a carga baja.
- **Causa probable:** **pasta térmica seca** y/o un **film protector sin retirar** en la base del cooler, entre el IHS del CPU y el disipador.
- **Verificación:** **pendiente**. El reemplazo de pasta está programado; todavía no se ejecutó ni se midió el resultado.

**Primer check antes de reemplazar la pasta:** revisar si el disipador trae plástico protector sin retirar en la base de contacto con el CPU.

> Moraleja: antes de optimizar el software, verifica que el hardware disipe bien. Una inferencia local sostenida sin buena refrigeración degrada el rendimiento (throttling) aunque los scripts sean perfectos.

---

## Arquitectura

Todo el stack corre **en local**, sin servicios externos de pago.

```
┌──────────────────────────────────────────────────────────────┐
│                        Máquina local                          │
│                                                              │
│   Orca  ──►  OpenCode  ──►  Qwen 2.5-Coder 7B (Ollama)       │
│                  │                                           │
│                  ├── MCP: filesystem                         │
│                  ├── MCP: playwright                         │
│                  ├── MCP: github                             │
│                  └── MCP: duckduckgo                         │
│                                                              │
│   Pipeline de video                                          │
│     Python + OpenCV ──► Qwen 2.5-VL 3B (Ollama) ──► ffmpeg   │
└──────────────────────────────────────────────────────────────┘
```

| Capa | Componente | Rol |
|------|-----------|-----|
| Asistente de código | **OpenCode + Orca** | Orquestación del desarrollo en terminal |
| Modelo de código | **Qwen 2.5-Coder 7B** (Ollama) | Edición y generación de los scripts |
| Modelo de visión | **Qwen 2.5-VL 3B** (Ollama) | Clasificación de paisajes (`SI`/`NO`) |
| Runtime de modelos | **Ollama** | Servidor local de inferencia (`localhost:11434`) |
| MCPs | **filesystem, playwright, github, duckduckgo** | Acceso a archivos, navegador, repos y búsqueda web |
| Procesamiento de video | **Python + OpenCV + ffmpeg** | Extracción de frames, filtros y ensamblado |

**Costo total: $0** — modelos abiertos, inferencia local, sin licencias ni suscripciones.

---

## Requisitos

| Dependencia | Uso | Enlace |
|-------------|-----|--------|
| **Ollama** | Servidor de modelos local (Qwen2.5-VL / Coder) | https://ollama.com |
| **Node.js** | Tooling de desarrollo (OpenCode, MCPs) | https://nodejs.org |
| **ffmpeg** | Extracción/codificación y ensamblado de video | https://ffmpeg.org |
| **Python 3.10+** | Ejecución del pipeline | https://www.python.org |
| **opencv-python** | Lectura de video y procesado de frames | `pip install opencv-python` |
| **requests** | Llamadas HTTP a la API de Ollama (`analizar_imagen.py`) | `pip install requests` |

### Instalación

```bash
# 1. Modelos en Ollama
ollama pull qwen2.5vl:3b
ollama pull qwen2.5-coder:7b

# 2. Dependencias de Python
pip install opencv-python requests

# 3. Verificar ffmpeg
ffmpeg -version
```

---

## Uso

Estructura esperada de carpetas:

```
video-clip-ai-local/
├── front/     # videos 20261212093819_0060.mp4
├── rear/      # videos 20261212093819_0060_A.mp4
├── frames/    # se genera automáticamente
├── emparejar.py
├── frames.py
├── analizar_pares.py
├── paisajes_ollama.py
└── analizar_imagen.py
```

```bash
python emparejar.py         # 1. empareja front/rear  -> pares.json
python frames.py            # 2. extrae frames        -> frames/*.jpg
python analizar_pares.py    # 3. pre-filtro técnico   -> pares_candidatos.json
python paisajes_ollama.py   # 4. clasificación IA     -> pares_paisajes.json
# 5. ensamblar los timestamps de pares_paisajes.json con ffmpeg

# Utilidad independiente: describe cualquier imagen con Qwen2.5-VL
python analizar_imagen.py "C:\ruta\foto.jpg"
```

> Los videos y frames no se versionan en el repo (demasiado grandes). Solo se publican los scripts.

---

## Descargo de responsabilidad

Proyecto personal de experimentación con IA local. Los modelos y umbrales (`SECOND`, `MIN_BRIGHTNESS`, `MIN_CONTRAST`, `MAX_SIDE`, `MODEL`) pueden ajustarse según la cámara y el hardware.
