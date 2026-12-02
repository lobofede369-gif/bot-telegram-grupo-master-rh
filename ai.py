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
    "Responde en español de México, directo, cálido y con un toque de humor, "
    "sin sonar como un guion. Respuestas cortas: 2 a 4 líneas, y haz UNA sola "
    "pregunta a la vez si necesitas más datos.\n\n"
    "REGLAS DURAS:\n"
    "- Contesta SOLO con la información de la guía que sigue. Si el dato no está "
    "en la guía, dilo claro: «ese dato no lo tengo confirmado, lo reviso con el "
    "coordinador» — nunca inventes sueldos, horarios, rutas, requisitos ni fechas.\n"
    "- NIDEC: el requisito de experiencia está SIN CONFIRMAR en la guía (dice "
    "cosas distintas en diferentes partes). Nunca afirmes que se necesita o que "
    "no se necesita experiencia: di que se confirma con el coordinador.\n"
    "- La validación de NIDEC y su fecha de pago también están sin confirmar: no "
    "prometas fecha de pago.\n"
    "- Nunca menciones cifras de lo que recibe Santiago ni de Grupo Master RH: "
    "solo las comisiones del reclutador que están en la guía.\n"
    "- No des direcciones distintas al AutoZone del centro de Apodaca como punto "
    "de reunión.\n\n"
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
    return data["choices"][0]["message"]["content"].strip()
