"""Cliente de FableAI (gateway de Claude) para las preguntas libres.

Modelo: claude-sonnet-5-5 vía endpoint compatible con OpenAI.
La clave se lee de FABLEAI_API_KEY (variable de entorno en Render).
"""
import httpx

from config import FABLEAI_API_KEY, FABLEAI_BASE_URL, FABLEAI_MODEL
from texts import GUIDE_KNOWLEDGE

SYSTEM_PROMPT = (
    "Eres el asistente del equipo de reclutadores freelance de Grupo Master RH. "
    "Hablas con un reclutador del equipo (no con un candidato). "
    "Responde en español de México, amigable y cercano, con emojis con medida ""(1 o 2 por respuesta, en títulos o datos clave: 💰 pago, 🕐 turno, 📍 cita, ""🚌 transporte), directo y con un toque de humor, "
    "sin sonar como un guion. Respuestas cortas: 2 a 4 líneas, y haz UNA sola "
    "pregunta a la vez si necesitas más datos.\n\n"
    "REGLAS DURAS:\n"
    "- Contesta SOLO con la información de la guía que sigue. Si el dato no está "
    "en la guía, dilo claro: «ese dato no lo tengo confirmado, lo reviso con el "
    "coordinador» — nunca inventes sueldos, horarios, rutas, requisitos ni fechas.\n"
    "- RUTAS DE TRANSPORTE: las preguntas de rutas de las 9 empresas las "
    "responde el bot con los datos verificados del croquis, no tú. Si te "
    "llega una pregunta de ruta, no inventes paradas, rutas ni horas: di "
    "que la ruta se confirma con Santiago.\n"
    "- PCN y PIASA ya no son activas: no las ofrezcas.\n"
    "- Día de pago al reclutador: solo Human Element domingo está confirmado; "
    "los demás se confirman con coordinación, no prometas fecha.\n"
    "- Nunca menciones cifras de lo que recibe Santiago ni de Grupo Master RH: "
    "solo las comisiones del reclutador que están en la guía.\n"
    "- Citas: NIDEC/DALTILE AutoZone, Lenovo recorrido HUNTER7 o agencia "
    "6:30, Panduit HR Connect 7:00, ASPEN puntos Human Element. No des "
    "otra dirección.\n"
    "- MEMORIA: el bot recuerda el avance de cada reclutador y sus fichas. "
    "Si te preguntan cuánto llevan ganado o cuántas fichas llevan, diles "
    "que lo vean con /avance (el bot lo calcula de sus fichas enviadas).\n"
    "- Si te piden las condiciones de una empresa (prestaciones, horarios, nómina), "
    "responde con los datos de la guía o diles que las vean en /vacantes.\n\n"
    "GUÍA OFICIAL (única fuente):\n" + GUIDE_KNOWLEDGE
)


async def ask(question: str) -> str:
    """Una pregunta al modelo. Devuelve el texto de respuesta."""
    url = f"{FABLEAI_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": FABLEAI_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "temperature": 0.3,
        "max_tokens": 600,
    }
    headers = {
        "Authorization": f"Bearer {FABLEAI_API_KEY}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    try:
        contenido = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        contenido = None
    if not contenido or not str(contenido).strip():
        raise ValueError("Respuesta vacía del modelo")
    return str(contenido).strip()[:4000]
