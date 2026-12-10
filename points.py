"""Puntos de reclutamiento CEDIS (Human Element) para la ficha.

SOLO para la sugerencia automática de la ficha (/ficha): a partir de la
colonia del candidato, el bot sugiere el punto de reclutamiento más
cercano con su hora de cita y, si hay una ruta diaria verificada cerca
de esa colonia, lo anota. Los puntos de reclutamiento viven solo aquí
y en routes.py (que además trae las rutas de las 9 empresas para el
Q&A): las páginas de /vacantes siguen sin listarlos.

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
    rec = sug.get("recorrido")
    sufijo = f" — Recorrido {rec}" if isinstance(rec, int) else ""
    partes = [
        f"📍 Punto más cercano: {sug['punto']}{sufijo}.",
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

# --- Recorridos de reclutamiento Lenovo / HUNTER7 (guía pp.14-15) ---
# (recorrido, chofer, [(punto, hora salida)])
RECORRIDOS_LENOVO = [
    ("Juárez 1", "Alberto", [("Moll de Juárez (Pollo Loco)", "5:00"),
     ("Vistas del Río (OXXO Brazitas)", "5:10"),
     ("Prad. de San Juan (OXXO escuela)", "5:20"),
     ("Urbivilla del Real (OXXO)", "5:35"),
     ("Santa Isabel (El Dollar)", "5:45"), ("Santa Isabel (Gym Club)", "5:50"),
     ("Anzures/Puertos (Gym, Polivalente)", "6:00"),
     ("Valles de Santa María (Mi Tienda, parada de camiones)", "6:15")]),
    ("Roberto", "Roberto", [("Valle del Roble (Mercadia)", "5:00"),
     ("Col. Santa Anita (Bodega Aurrera, entrada)", "5:15"),
     ("Col. Palmanova (entrada, parabús)", "5:20"),
     ("Monumento (puerta AutoZone)", "5:30"),
     ("Col. Villas de San José (OXXO Gas)", "5:35"),
     ("Col. Villas de San Juan (Farmacia Guadalajara)", "5:40"),
     ("Col. Mirador de San Antonio (Guadalajara)", "5:55")]),
    ("Juárez 2", "Miguel", [("Soriana San Roque (parabús)", "5:00"),
     ("Col. Valle Real (Seven)", "5:10"),
     ("Col. Cemetas (Farmacia Guadalajara)", "5:15"),
     ("Col. Montekristal (Súper La Silla)", "5:25"),
     ("Col. San Fco. (Bodega Aurrera)", "5:35"),
     ("Col. San Fco. (Michoacana)", "5:55"),
     ("Col. Los Huertos (Bodega Morelianos)", "6:00"),
     ("Col. Las Lomas (Waldo's)", "6:08"),
     ("Col. Portal de Juárez (parabús fte. Farmacia Guadalajara)", "6:10")]),
    ("Zuazua", "Isaí", [("Real del Sol (OXXO)", "5:00"),
     ("Villas de Alcalá (Seven)", "5:10"), ("Real San Pedro (OXXO)", "5:17"),
     ("Real de Palmas (GM)", "5:25"), ("Santa Clara (parabús)", "5:35"),
     ("Misión Sta. Elena (parabús)", "5:42"),
     ("Valle Sta. Elena (Súper OXXO)", "5:50"),
     ("Mirador de Apodaca (parabús)", "6:00"),
     ("Cd. Natura (parabús)", "6:05")]),
    ("Pesquería", "Héctor", [("Villas Regina (primer OXXO)", "5:00"),
     ("Sta. Engracia (parabús gasolinera)", "5:10"),
     ("Colonia El Llano (OXXO)", "5:15"),
     ("Las Haciendas (frente Depósito El Molino)", "5:25"),
     ("Privadas del Roble (frente al OXXO)", "5:30"),
     ("El Pozo (OXXO Universo)", "5:40"),
     ("Valle Floresta (OXXO entrada)", "5:50"),
     ("Colinas del Aeropuerto (parabús Merco)", "6:00")]),
    ("Cantoral-Pueblo Nuevo", "Brayan",
     [("Cantoral (Seven de la rotonda)", "6:30"),
      ("Lomas de San Martín (primer o segundo OXXO)", "6:40"),
      ("Paseo Las Flores (cualquier OXXO)", "6:50"),
      ("Tréboles (Seven o parabús Soriana)", "7:00"),
      ("Pueblo Nuevo (Iglesia)", "7:10"),
      ("Pueblo Nuevo (Carnicería Méndez)", "7:20")]),
]

_ALIAS_LENOVO = {
    "mirador de san antonio": "Mirador de San Antonio",
    "valles de santa maria": "Valles de Santa María",
    "santa isabel": "Santa Isabel", "valle del roble": "Valle del Roble",
    "villas regina": "Villas Regina", "villa regina": "Villas Regina",
    "cantoral": "Cantoral", "pueblo nuevo": "Pueblo Nuevo",
    "treboles": "Tréboles", "lomas de san martin": "Lomas de San Martín",
    "paseo las flores": "Paseo Las Flores", "real del sol": "Real del Sol",
    "villas de alcala": "Villas de Alcalá",
    "real san pedro": "Real San Pedro", "real de palmas": "Real de Palmas",
    "santa clara": "Santa Clara", "valle santa elena": "Valle Sta. Elena",
    "colinas del aeropuerto": "Colinas del Aeropuerto",
    "portal de juarez": "Portal de Juárez", "san roque": "Soriana San Roque",
}


def _menos_10(hora: str) -> str:
    h, m = (int(x) for x in hora.split(":"))
    total = h * 60 + m - 10
    return f"{total // 60}:{total % 60:02d}"


def suggest_lenovo_point(colonia: str) -> dict | None:
    """Recorrido Lenovo cuyo punto coincide con la colonia, o None."""
    texto = normalizar(colonia)
    if not texto:
        return None
    # coincidencia directa con nombre de punto (alias más largo primero)
    for alias in sorted(_ALIAS_LENOVO, key=len, reverse=True):
        if alias in texto:
            buscado = _ALIAS_LENOVO[alias]
            for recorrido, chofer, puntos in RECORRIDOS_LENOVO:
                for punto, hora in puntos:
                    if buscado in punto:
                        return {"punto": f"Recorrido {recorrido} ({chofer}) — {punto}",
                                "recorrido": recorrido, "salida": hora,
                                "cita": _menos_10(hora),
                                "nota_transporte": "Confirmar asistencia 30 min antes; estar 10 min antes; solicitud llena, papelería en copias e INE físico.",
                                "lejos": False, "distancia_km": None}
    for recorrido, chofer, puntos in RECORRIDOS_LENOVO:
        for punto, hora in puntos:
            nombre = normalizar(punto.split("(")[0].replace("Col.", ""))
            if nombre and len(nombre) > 5 and nombre in texto:
                return {"punto": f"Recorrido {recorrido} ({chofer}) — {punto}",
                        "recorrido": recorrido, "salida": hora,
                        "cita": _menos_10(hora),
                        "nota_transporte": "Confirmar asistencia 30 min antes; estar 10 min antes; solicitud llena, papelería en copias e INE físico.",
                        "lejos": False, "distancia_km": None}
    return None


# Puntos exactos verificados de otras empresas (guía/rutas del bot).
# Sin dato exacto -> None: la ficha pide punto confirmado, no inventa.
_PUNTOS_EXACTOS = {
    "BREMBO": [
        (("villas del arco",), "Ruta de reclutamiento #2 — Villas del Arco", "8:10"),
        (("jaral",), "Ruta de reclutamiento #2 — Jaral", "8:00"),
        (("aguila real",), "Escobedo — OXXO Águila Real", "6:30"),
        (("merco buena vista", "buena vista"), "Escobedo — Merco Buena Vista", "6:32"),
        (("laderas",), "Escobedo — OXXO Laderas Av. Constitución", "6:40"),
    ],
    "ASPEN": [
        (("mirador de san antonio",),
         "Ruta #1 Human Element — Mirador de San Antonio, OXXO de la rotonda",
         "6:30"),
    ],
}


def suggest_exact_point(empresa_clave: str, colonia: str) -> dict | None:
    texto = normalizar(colonia)
    for alias, punto, salida in _PUNTOS_EXACTOS.get(empresa_clave, []):
        if any(a in texto for a in alias):
            return {"punto": punto, "recorrido": empresa_clave,
                    "salida": salida, "cita": _menos_10(salida),
                    "nota_transporte": "Estar 10 minutos antes, papelería completa e INE físico.",
                    "lejos": False, "distancia_km": None}
    return None


def suggest_point(empresa_clave: str, colonia: str) -> dict | None:
    if empresa_clave == "CEDIS":
        return suggest_cedis_point(colonia)
    if empresa_clave == "LENOVO":
        return suggest_lenovo_point(colonia)
    return suggest_exact_point(empresa_clave, colonia)
