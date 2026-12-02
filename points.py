"""Puntos de reclutamiento CEDIS (Human Element) para la ficha.

SOLO para la sugerencia automática de la ficha (/ficha): a partir de la
colonia del candidato, el bot sugiere el punto de reclutamiento más
cercano con su hora de cita y, si hay una ruta diaria verificada cerca
de esa colonia, lo anota. Esta es la ÚNICA parte del bot que contiene
puntos de reclutamiento y paradas de transporte: las páginas de
/vacantes y las respuestas libres siguen sin listarlos y derivan
cualquier pregunta de rutas o puntos a Santiago.

Fuentes:
- Puntos, referencias y horas de salida: puntos-reclutamiento-cedis.json
  (flyer 'Rutas Exclusivas CEDIS Soriana' + Carrizalejo como punto
  adicional de Santiago, sin hora).
- Cobertura por colonia: confirmada por Santiago en su historial de
  reclutamiento (qué punto le toca a cada colonia).
- Paradas de transporte diario: croquis-transcripcion.txt (ruta
  Guadalupe–Apodaca, 3 mar 2026).

La hora de cita es siempre 10 minutos antes de la salida del punto.
Si la colonia no se reconoce, es ambigua o su punto no tiene hora, la
sugerencia es None: el bot nunca inventa un punto, lo confirma con
Santiago.
"""
import re
import unicodedata


def normalizar(texto: str) -> str:
    """Minúsculas, sin acentos, sin puntuación, espacios simples."""
    t = unicodedata.normalize("NFD", texto or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = t.lower()
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# alias (normalizados) -> punto, recorrido, salida, cita.
PUNTOS_CEDIS: list[dict] = [
    {
        "alias": [
            "pueblo nuevo",
            "portal de santa rosa",
            "prados de santa rosa",
            "felix u gomez",
        ],
        "punto": "Pueblo Nuevo (carnicería Méndez)",
        "recorrido": 1,
        "salida": "6:00",
        "cita": "5:50",
    },
    {
        "alias": ["valle santa elena"],
        "punto": "Valle Santa Elena",
        "recorrido": 1,
        "salida": "6:40",
        "cita": "6:30",
    },
    {
        "alias": ["santa clara", "privadas de santa clara"],
        "punto": "Santa Clara (puente)",
        "recorrido": 1,
        "salida": "6:50",
        "cita": "6:40",
    },
    {
        "alias": ["real de palmas"],
        "punto": "Real de Palmas (carnicería GM)",
        "recorrido": 1,
        "salida": "7:00",
        "cita": "6:50",
    },
    {
        "alias": ["real san pedro"],
        "punto": "Real San Pedro",
        "recorrido": 1,
        "salida": "7:15",
        "cita": "7:05",
    },
    {
        "alias": ["villas de alcala"],
        "punto": "Villas de Alcalá (Seven)",
        "recorrido": 1,
        "salida": "7:25",
        "cita": "7:15",
    },
    {
        "alias": ["paseo del roble"],
        "punto": "Paseo del Roble (Casas ARA, Bodega Aurrera)",
        "recorrido": 1,
        "salida": "7:25",
        "cita": "7:15",
    },
    {
        "alias": ["real del sol", "villas del carrizal"],
        "punto": "Real del Sol (OXXO Real del Sol, Calle Océano 502)",
        "recorrido": 1,
        "salida": "7:35",
        "cita": "7:25",
    },
    {
        "alias": ["cienega centro"],
        "punto": "Ciénega Centro (Coppel)",
        "recorrido": 1,
        "salida": "7:40",
        "cita": "7:30",
    },
    {
        "alias": ["bella vista"],
        "punto": "Bella Vista (Oxxo)",
        "recorrido": 1,
        "salida": "7:50",
        "cita": "7:40",
    },
    {
        "alias": ["ruisenor", "los ruisenores"],
        "punto": "Ruiseñor",
        "recorrido": 1,
        "salida": "7:55",
        "cita": "7:45",
    },
    {
        "alias": ["pilares", "los pilares"],
        "punto": "Pilares",
        "recorrido": 1,
        "salida": "8:15",
        "cita": "8:05",
    },
    {
        "alias": ["valle del norte"],
        "punto": "Valle del Norte (2do Oxxo)",
        "recorrido": 2,
        "salida": "9:00",
        "cita": "8:50",
    },
    {
        "alias": ["bosques de los nogales"],
        "punto": "Bosques de los Nogales (Bodega Aurrera, rotonda)",
        "recorrido": 2,
        "salida": "9:10",
        "cita": "9:00",
    },
    {
        "alias": ["jaral", "el jaral", "buena vista"],
        "punto": "Jaral (7-Eleven, calle El Jaral)",
        "recorrido": 2,
        "salida": "9:30",
        "cita": "9:20",
    },
    {
        "alias": ["villas del arco", "huertas de san mario"],
        "punto": "Villas del Arco (guardería, costado de bodega)",
        "recorrido": 2,
        "salida": "9:40",
        "cita": "9:30",
    },
    {
        # Punto verificado, pero SIN hora de salida: nunca se sugiere.
        "alias": ["carrizalejo", "villas de carrizalejo"],
        "punto": "Carrizalejo (Villas de Carrizalejo)",
        "recorrido": 1,
        "salida": None,
        "cita": None,
    },
]

# Colonias ambiguas: hay más de un lugar con ese nombre. Nunca se
# auto-mapean; el punto se confirma con Santiago.
AMBIGUOS = ("san isidro", "santa rosa")

# Transporte diario verificado cerca de la colonia (solo colonias con
# parada o ruta confirmada en el croquis o por Santiago). Si la colonia
# no está aquí, el bot NO dice nada de rutas: nunca inventa una parada.
# "lejos" marca que el punto de reclutamiento queda lejos de la colonia
# (otro municipio, ~10 km o más): el punto sigue siendo obligatorio
# (es un solo viaje para la entrevista), pero el reclutador debe
# confirmarle al candidato que puede llegar ahí.
TRANSPORTE_CERCANO: dict[str, dict] = {
    "felix u gomez": {
        "nota": (
            "Su ruta diaria pasa cerca: parada Colón y Félix U. Gómez, "
            "6:43 a. m. (ruta Guadalupe–Apodaca)."
        ),
        "lejos": True,
        "distancia_km": 16,
    },
    "portal de santa rosa": {
        "nota": (
            "Su ruta diaria pasa cerca: ruta Guadalupe–Apodaca "
            "(Mezquital Santa Rosa y Chopo 7:16, Entronque a Santa Rosa "
            "7:30, Oxxo Paseo Santa Rosa 7:35, Andrómeda 7:39)."
        ),
        "lejos": False,
        "distancia_km": None,
    },
    "prados de santa rosa": {
        "nota": (
            "Su ruta diaria pasa cerca: ruta Guadalupe–Apodaca "
            "(Mezquital Santa Rosa y Chopo 7:16, Entronque a Santa Rosa "
            "7:30, Oxxo Paseo Santa Rosa 7:35, Andrómeda 7:39)."
        ),
        "lejos": False,
        "distancia_km": None,
    },
}


def suggest_cedis_point(colonia: str) -> dict | None:
    """Punto de reclutamiento CEDIS más cercano para una colonia.

    Devuelve {"punto", "recorrido", "salida", "cita",
    "nota_transporte", "lejos", "distancia_km"} o None si no se reconoce
    la colonia, es ambigua o su punto no tiene hora.
    """
    texto = normalizar(colonia)
    if not texto:
        return None
    # Alias más largo primero: "portal de santa rosa" gana a "santa rosa".
    candidatos = []
    for entrada in PUNTOS_CEDIS:
        for alias in entrada["alias"]:
            if alias in texto:
                candidatos.append((len(alias), alias, entrada))
    if candidatos:
        candidatos.sort(key=lambda c: -c[0])
        _, alias, entrada = candidatos[0]
        if not entrada["salida"] or not entrada["cita"]:
            return None
        extra = TRANSPORTE_CERCANO.get(alias, {})
        return {
            "punto": entrada["punto"],
            "recorrido": entrada["recorrido"],
            "salida": entrada["salida"],
            "cita": entrada["cita"],
            "nota_transporte": extra.get("nota"),
            "lejos": bool(extra.get("lejos")),
            "distancia_km": extra.get("distancia_km"),
        }
    if any(a in texto for a in AMBIGUOS):
        return None
    return None


def texto_sugerencia(sug: dict) -> str:
    """Texto de la sugerencia: punto + referencia, cita, salida, recorrido,
    y si aplica, nota de ruta diaria cercana y aviso de punto lejano."""
    partes = [
        f"📍 Punto más cercano: {sug['punto']} — Recorrido {sug['recorrido']}.",
        f"Cita: {sug['cita']} a. m. (salida {sug['salida']} a. m.).",
    ]
    if sug.get("nota_transporte"):
        partes.append("")
        partes.append(f"🚌 {sug['nota_transporte']}")
    if sug.get("lejos"):
        km = sug.get("distancia_km")
        distancia = f" (≈{km} km)" if km else ""
        partes.append("")
        partes.append(
            f"⚠️ Ojo: el punto queda lejos{distancia}. El candidato tiene "
            "que poder llegar ahí para la entrevista (es un solo viaje). "
            "Confírmalo con él; si no puede llegar, pregúntale a Santiago."
        )
    return "\n".join(partes)
