"""Rutas de transporte verificadas para las 9 empresas — Q&A de rutas.

Este es el ÚNICO módulo que contiene rutas, paradas y horas de
transporte. Lo usa el Q&A (handlers.qa_text) para contestar preguntas
de rutas sin pasar por la IA: la respuesta es determinista y solo usa
datos verificados; si no hay dato, se deriva a Santiago.

Fuentes (únicas):
- CEDIS: croquis-transcripcion.txt — croquis de 22 rutas CEDIS Soriana
  2026 (paradas y horas). Horas en formato 24 h; aquí se escriben como
  "5:00 a. m." / "1:20 p. m." / "9:20 p. m." (día/tarde/noche).
  En las paradas se da la hora del turno de día; en la primera parada
  de cada ruta con 3 turnos se dan los 3 horarios.
- NIDEC: nidec_rutas_treboles_santa_elena.png (croquis LIPU, 2 rutas)
  + comparativa-NIDEC-CEDIS-PIASA.txt (transcripción de ese croquis).
  La tabla de Santa Elena se lee completa y en secuencia. La de
  Tréboles también, SALVO las horas de tarde de las filas 12-14
  (Cantoral: 17:49/17:42/17:45) que rompen la secuencia en el original
  y NO se usan: para esas paradas solo se da la hora de día.
- PCN: valoracion-rutas-pcn-nidec.md — 5 rutas verificadas de la guía
  (Sendero + Sendero 2, Sendero 1, Juárez–Guadalupe, Zuazua–Pesquería,
  Colinas) con sus paradas. Solo Juárez–Guadalupe trae horas
  verificadas (salidas desde Juárez 5:00 a. m. / 1:00 p. m. /
  8:30 p. m.). Casos verificados: Prados de la Cieneguita (Av.
  Metroplex 0.6 km, 6:10 a. m. / 2:15 p. m. / 9:45 p. m.), El Carmen
  (Soriana Raúl Salinas 7.6 km, 5:30 a. m. / 1:05 p. m. / 8:35 p. m.),
  Lomas de San Martín (sin parada cercana de PCN, 9.3 km a la más
  cercana). Municipios cubiertos: 7 (Apodaca, San Nicolás, Guadalupe,
  Escobedo, Juárez, Pesquería, Zuazua); San Nicolás no tiene paradas
  verificadas, solo el municipio.
- PIASA: comparativa-NIDEC-CEDIS-PIASA.txt (transcripción del croquis
  de octubre 2026, 4 rutas). Solo se dan las horas que trae esa
  transcripción: la primera parada de Cantoral y de Palmas–Sta. Elena
  y el tramo Carr. Juárez–Apodaca de Guadalupe–Apodaca; la ruta
  Colinas no trae horas. Llegada a planta 5:45 a. m. / 1:45 p. m. /
  9:45 p. m.
  OJO: la parada "Villa Regina y Villa Cleopatra" de la ruta Colinas
  es la del croquis, NO la colonia Villa Regina de Pesquería: por eso
  "villa regina" NO es alias de ninguna ruta (si preguntan por esa
  colonia, se deriva a Santiago).

Caveats del croquis CEDIS (no se usan estos datos):
- Ruta JARAL: tabla cortada en el escaneo (solo filas PP a 5 legibles).
- 6 horas impresas fuera de secuencia ([sic] en la transcripción):
  Colón–Sto Domingo fila 17 (DIA 05:50), Buena Vista fila 16 (NOCHE
  21:58), Guadalupe–Apodaca fila 7 (DIA 05:50), Ciénega 1 llegada
  (NOCHE 21:05), Zuazua 1 fila 11 (NOCHE 21:43), Ciénega 2 fila 13
  (TARDE 13:21). Ninguna de esas paradas/horas aparece aquí.
- Hidalgo-Pueblos-Mixto, Guadalupe–Apodaca y Monterrey–San Nicolás
  solo tienen columna DIA en el croquis.

El bot nunca rechaza a un candidato: si el punto queda lejos, se
marca para confirmar, nunca se niega. Si no hay dato verificado, se
deriva a Santiago, nunca se inventa.
"""
from points import AMBIGUOS, normalizar, suggest_cedis_point, suggest_lenovo_point, texto_sugerencia

import re

# ---------------------------------------------------------------------------
# Detección: ¿es pregunta de ruta? ¿de qué empresa?
# ---------------------------------------------------------------------------
# Disparadores fuertes: casi seguro preguntan por una ruta.
_RUTA_FUERTE = (
    "ruta",
    "camion",
    "parada",
    "por donde pasa",
    "como llego",
    "llega el",
    "pasa el",
)

# "transporte" solo: puede ser la pregunta del apoyo de transporte
# (NIDEC $48), no una ruta. Solo se trata como ruta si además hay
# un lugar con dato verificado (ver tiene_dato_ruta).
_EMPRESAS = {
    "CEDIS": ("cedis",),
    "ASPEN": ("aspen",),
    "BREMBO": ("brembo",),
    "INDALUM": ("indalum",),
    "LENOVO": ("lenovo",),
    "ALCO": ("alco",),
    "PANDUIT": ("panduit",),
    "NIDEC": ("nidec",),
    "DALTILE": ("daltile",),
}
# Ya no activas: se detectan solo para avisar, no para ofrecer.
_INACTIVAS = ("pcn", "piasa", "kronos")

# "Soriana" es el nombre de la planta de CEDIS, pero también es parte
# de nombres de paradas de PCN ("Soriana Sendero"): solo cuenta como
# CEDIS si no hay otra empresa mencionada.
_SORIANA_CEDIS = ("soriana",)

TEXTO_SIN_EMPRESA = (
    "¿Para qué empresa es la ruta? Dime la empresa y la colonia o "
    "municipio, por ejemplo: “ruta CEDIS en Apodaca”."
)

ENTREVISTA_AUTOZONE = (
    "📍 Para la entrevista: AutoZone del centro de Apodaca, lunes a "
    "jueves 9:00 y 10:00 a. m. El candidato no va directo a la planta."
)


def es_pregunta_ruta(texto: str) -> bool:
    """True si la pregunta casi seguro es sobre una ruta de transporte."""
    t = normalizar(texto)
    return any(p in t for p in _RUTA_FUERTE)


def detectar_empresa(texto: str) -> str | None:
    """Empresa mencionada en la pregunta, o None si no hay o hay varias."""
    t = normalizar(texto)
    encontradas = [
        nombre for nombre, claves in _EMPRESAS.items()
        if any(re.search(r"\b" + re.escape(c) + r"\b", t) for c in claves)
    ]
    if len(encontradas) == 1:
        return encontradas[0]
    if (not encontradas and "soriana transportes" not in t
            and any(re.search(r"\b" + re.escape(c) + r"\b", t)
                    for c in _SORIANA_CEDIS)):
        return "CEDIS"
    return None


def _alias_en_texto(alias: str, texto_n: str) -> bool:
    """El alias aparece como palabra(s) completa(s) en el texto.

    Sin esto, un alias corto como "colon" coincidiría dentro de
    "colonia" y una colonia inventada recibiría una ruta real.
    """
    return re.search(r"\b" + re.escape(alias) + r"\b", texto_n) is not None


def _match_entries(tabla: list[dict], texto: str) -> list[dict]:
    """Entradas cuya alias aparece en el texto (alias más largo primero,
    máximo 2 entradas distintas)."""
    texto_n = normalizar(texto)
    cands = []
    for idx, entrada in enumerate(tabla):
        for alias in entrada["alias"]:
            if _alias_en_texto(alias, texto_n):
                cands.append((len(alias), idx))
    cands.sort(key=lambda c: -c[0])
    vistos: list[int] = []
    for _, idx in cands:
        if idx not in vistos:
            vistos.append(idx)
    return [tabla[i] for i in vistos[:2]]


# ---------------------------------------------------------------------------
# CEDIS — 22 rutas del croquis (solo DIA en las paradas, salvo la
# primera parada de cada ruta con 3 turnos, que trae los 3 horarios).
# "punto_alias": colonia para buscar el punto con suggest_cedis_point;
# None = el punto depende de la colonia (se pide la colonia).
# "lejos": el punto queda lejos de esa zona (otro municipio).
# "sin_ruta": verificado que NO hay ruta diaria en esa zona.
# ---------------------------------------------------------------------------
RUTAS_CEDIS: list[dict] = [
    {
        "alias": ["apodaca", "pueblo nuevo"],
        "ruta": "Guadalupe–Apodaca y Fraustro",
        "paradas": (
            "Guadalupe–Apodaca: Entronque a Santa Rosa (gasolinera) "
            "7:30 a. m. · Oxxo Paseo Santa Rosa 7:35 a. m. · Andrómeda "
            "7:39 a. m. | Fraustro: Av. Metroplex 5:07 a. m. · Parabus "
            "Metroplex cruz Av. Estelaris 5:14 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": False,
    },
    {
        "alias": ["guadalupe"],
        "ruta": "Guadalupe–Apodaca y Guadalupe Secos y Frescos",
        "paradas": (
            "Guadalupe–Apodaca: Metro Y Griega 6:35 a. m. · Colón y "
            "Félix U. Gómez 6:43 a. m. | Guadalupe Secos y Frescos: "
            "Israel Cavazos y Pablo Livas (Burger King) 4:40 a. m. / "
            "12:50 p. m. / 9:00 p. m. · Pablo Livas y San Sebastián "
            "4:45 a. m. · Pablo Livas y López Mateos 4:50 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": True,
    },
    {
        "alias": ["felix u gomez", "colon"],
        "ruta": "Guadalupe–Apodaca",
        "paradas": "Colón y Félix U. Gómez 6:43 a. m. (solo horario de día).",
        "solo_dia": True,
        "punto_alias": "felix u gomez",
        "lejos": False,
    },
    {
        "alias": ["portal de santa rosa", "prados de santa rosa"],
        "ruta": "Guadalupe–Apodaca",
        "paradas": (
            "Mezquital Santa Rosa y Chopo 7:16 a. m. · Entronque a Santa "
            "Rosa (gasolinera) 7:30 a. m. · Oxxo Paseo Santa Rosa 7:35 "
            "a. m. · Andrómeda 7:39 a. m. (solo horario de día)."
        ),
        "solo_dia": True,
        "punto_alias": "portal de santa rosa",
        "lejos": False,
    },
    {
        "alias": ["valle santa elena", "santa elena"],
        "ruta": "Zuazua 1",
        "paradas": (
            "Mercadia (Valle Sta Elena) 4:44 a. m. · Valle Sta Elena "
            "(Oxxo San Roberto) 4:45 a. m. · Valle Sta Elena (Oxxo "
            "Super) 4:47 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "valle santa elena",
        "lejos": False,
    },
    {
        "alias": ["santa clara", "privadas de santa clara"],
        "ruta": "Zuazua 1",
        "paradas": "Carr. Zuazua–Marín (enfrente Fracc. Sta Clara) 5:02 a. m.",
        "solo_dia": False,
        "punto_alias": "santa clara",
        "lejos": False,
    },
    {
        "alias": ["real de palmas"],
        "ruta": "Zuazua 1",
        "paradas": (
            "Av. Real de Palmas (Benavides) 5:08 a. m. · Carnicería MG "
            "5:11 a. m. · Av. Real de Palmas y Av. Imperio (Guadalajara) "
            "5:14 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "real de palmas",
        "lejos": False,
    },
    {
        "alias": ["real san pedro"],
        "ruta": "Zuazua 2",
        "paradas": (
            "Av. Real San Pedro y Burgos (Super Virgo) 5:04 a. m. · Av. "
            "San Pedro 1er Oxxo 5:05 a. m. · Av. Real San Pedro Oxxo "
            "Olimpia 5:07 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "real san pedro",
        "lejos": False,
    },
    {
        "alias": ["villas de alcala"],
        "ruta": "Zuazua 2",
        "paradas": (
            "Av. Villa de Alcalá (Super 7) 5:12 a. m. · Av. Villa de "
            "Alcalá (Bodega Aurrera) 5:14 a. m. · Villas de Alcalá "
            "(Frutería Huerta) 5:18 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "villas de alcala",
        "lejos": False,
    },
    {
        "alias": ["paseo del roble", "casas ara"],
        "ruta": "Zuazua 2",
        "paradas": (
            "Bodega Aurrera Casas ARA 5:23 a. m. · Ferretería Reina "
            "Casas ARA 5:24 a. m. · Oxxo Casas ARA 5:25 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "paseo del roble",
        "lejos": False,
    },
    {
        "alias": ["real del sol"],
        "ruta": "Ciénega 2",
        "paradas": (
            "Av. Misión y Parque (Oxxo Real del Sol) 5:15 a. m. · Frente "
            "a la Bodega Aurrera Col. Real del Sol 5:19 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "real del sol",
        "lejos": False,
    },
    {
        "alias": ["cienega", "cienega de flores", "cienega centro"],
        "ruta": "Ciénega 1 y Ciénega 2",
        "paradas": (
            "Ciénega 1: Portal de las Salinas 4:50 a. m. / 1:00 p. m. / "
            "9:10 p. m. · Bella Vista (Oxxo) 4:56 a. m. · Oxxo "
            "Carrizalejo 5:00 a. m. · Banorte Plaza Ciénega 5:23 a. m. | "
            "Ciénega 2: Entrada Vendanova 5:00 a. m. / 1:30 p. m. / 9:30 "
            "p. m. · Av. Misión y Parque (Oxxo Real del Sol) 5:15 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "cienega centro",
        "lejos": False,
    },
    {
        "alias": ["bella vista"],
        "ruta": "Ciénega 1",
        "paradas": "Bella Vista (Oxxo) 4:56 a. m.",
        "solo_dia": False,
        "punto_alias": "bella vista",
        "lejos": False,
    },
    {
        "alias": ["pilares", "los pilares"],
        "ruta": "Satélite-Pilares",
        "paradas": (
            "Parabus Plaza Pilar (después de Bodega) 5:24 a. m. · Seven "
            "Eleven 5:27 a. m. · Pilares La Puerta 5:33 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pilares",
        "lejos": False,
    },
    {
        "alias": ["valle del norte"],
        "ruta": "Fresnos y Monterrey–San Nicolás",
        "paradas": (
            "Fresnos: Oxxo Valle del Norte 5:30 a. m. · Parabus Valle del "
            "Norte 5:31 a. m. · 2do Oxxo Valle del Norte 5:32 a. m. | "
            "Monterrey–San Nicolás: Av. Valle del Norte (1er Oxxo) 7:35 "
            "a. m. · Valle del Norte (2do Oxxo) 7:36 a. m. (solo día)."
        ),
        "solo_dia": False,
        "punto_alias": "valle del norte",
        "lejos": False,
    },
    {
        "alias": ["bosques de los nogales", "los nogales"],
        "ruta": "Fresnos y Fraustro",
        "paradas": (
            "Fresnos: Rotonda 5:35 a. m. | Fraustro: Calle Cerezo "
            "Bosques esquina Av. Los Nogales 5:46 a. m. · Av. Los "
            "Nogales (Parabus Retorno) 5:47 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "bosques de los nogales",
        "lejos": False,
    },
    {
        "alias": ["jaral", "el jaral", "buena vista"],
        "ruta": "Jaral",
        "paradas": (
            "Clínica Medicarmen 5:20 a. m. / 1:40 p. m. / 9:40 p. m. · "
            "Av. El Jaral (Casa de Empeño) 5:21 a. m. · Av. El Jaral "
            "(Wobi) 5:22 a. m. · Av. Jaral (7 Eleven) 5:25 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "jaral",
        "lejos": False,
    },
    {
        "alias": ["villas del arco", "huertas de san mario"],
        "ruta": "Villas",
        "paradas": (
            "Av. Arco del Triunfo (9° sector) 5:00 a. m. / 1:20 p. m. / "
            "9:20 p. m. · Sector 8 Villas del Arco 5:02 a. m. · Sector 5 "
            "(frente a Bodega Aurrera) 5:03 a. m. · Villas del Arco (1° "
            "sector) 5:08 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "villas del arco",
        "lejos": False,
    },
    {
        "alias": ["carrizalejo", "villas de carrizalejo"],
        "ruta": "Ciénega 1",
        "paradas": "Oxxo Carrizalejo 5:00 a. m.",
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["zuazua"],
        "ruta": "Zuazua 1 y Zuazua 2",
        "paradas": (
            "Zuazua 1: Bodega Aurrera San Patricio 4:43 a. m. / 1:11 p. m. "
            "/ 9:06 p. m. · Mercadia (Valle Sta Elena) 4:44 a. m. | "
            "Zuazua 2: Av. Real San Pedro y Burgos (Super Virgo) 5:04 "
            "a. m. / 1:30 p. m. / 9:24 p. m. · Av. Villa de Alcalá "
            "(Super 7) 5:12 a. m."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["salinas victoria", "salinas"],
        "ruta": "Fresnos y Satélite-Pilares",
        "paradas": (
            "Fresnos: Oxxo Valle del Norte 5:30 a. m. · 2do Oxxo Valle "
            "del Norte 5:32 a. m. · Rotonda 5:35 a. m. | Satélite-Pilares: "
            "Parabus Plaza Pilar 5:24 a. m. · Pilares La Puerta 5:33 a. m."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["el carmen"],
        "ruta": "Villas y Jaral",
        "paradas": (
            "Villas: Av. Arco del Triunfo (9° sector) 5:00 a. m. / 1:20 "
            "p. m. / 9:20 p. m. · Sector 8 Villas del Arco 5:02 a. m. | "
            "Jaral: Clínica Medicarmen 5:20 a. m. / 1:40 p. m. / 9:40 "
            "p. m. · Av. Jaral (7 Eleven) 5:25 a. m."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["hidalgo"],
        "ruta": "Hidalgo y Hidalgo-Pueblos-Mixto",
        "paradas": (
            "Hidalgo: Plaza Principal (Hidalgo) 5:05 a. m. · El Parador "
            "5:07 a. m. · Panteón San Isidro 5:27 a. m. | "
            "Hidalgo-Pueblos-Mixto: Plaza Principal Hidalgo (Iglesia) "
            "6:55 a. m. (un solo horario)."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["escobedo"],
        "ruta": "Acueducto y San Francisco",
        "paradas": (
            "Acueducto: Raúl Salinas y Acueducto 4:55 a. m. / 1:25 p. m. "
            "/ 9:25 p. m. · Las Torres y Raúl Salinas 5:27 a. m. / 1:27 "
            "p. m. / 9:42 p. m. | San Francisco: Las Torres y San Antonio "
            "5:25 a. m. · Las Torres y Raúl Salinas 5:27 a. m."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["san francisco"],
        "ruta": "San Francisco y Acueducto",
        "paradas": (
            "San Francisco: Las Torres y Raúl Salinas 5:27 a. m. / 1:27 "
            "p. m. / 9:42 p. m. · Las Torres y San Antonio 5:25 a. m. · "
            "Las Torres y Titanio 5:24 a. m. | Acueducto: Raúl Salinas y "
            "Acueducto 4:55 a. m."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["monterrey"],
        "ruta": "Colón–Sto Domingo, Monterrey–San Nicolás y Solidaridad",
        "paradas": (
            "Colón–Sto Domingo: Av. Cuauhtémoc (Fundadores) 4:45 a. m. / "
            "12:40 p. m. / 8:50 p. m. · Av. Universidad (Coca Cola) 4:51 "
            "a. m. | Monterrey–San Nicolás: Av. Monterrey y Av. Las "
            "Torres 6:25 a. m. (solo día) · Estación Metro Talleres 6:40 "
            "a. m. | Solidaridad: Valle de Lincoln (Iglesia) 4:20 a. m. / "
            "12:20 p. m. / 8:30 p. m. · Aztlán (Estación Talleres) 4:50 "
            "a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": True,
    },
    {
        "alias": ["san nicolas"],
        "ruta": "Colón–Sto Domingo y Monterrey–San Nicolás",
        "paradas": (
            "Colón–Sto Domingo: Av. Sto. Domingo y Monte Berneses 5:21 "
            "a. m. · Av. Sto. Domingo y República 5:23 a. m. | "
            "Monterrey–San Nicolás: Estación Metro Talleres 6:40 a. m. · "
            "Av. Universidad (Suburbia) 7:02 a. m. (solo día)."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": True,
    },
    {
        "alias": ["garcia"],
        "ruta": "García",
        "paradas": (
            "Arcos Héroes de Capellanía 4:20 a. m. / 12:15 p. m. / 8:30 "
            "p. m. · Oxxo Hacienda del Sol 4:22 a. m. · Bodega Aurrera "
            "4:31 a. m."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["pesqueria"],
        "ruta": "",
        "paradas": "",
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": True,
        "sin_ruta": True,
    },
    {
        "alias": ["juarez"],
        "ruta": "Guadalupe Secos y Frescos",
        "paradas": (
            "Carr. Juárez–Apodaca (Little Caesar) 5:26 a. m. · Carr. "
            "Juárez–Apodaca y Huinalá 5:27 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": True,
    },
    {
        "alias": ["huinala"],
        "ruta": "Guadalupe Secos y Frescos",
        "paradas": (
            "Río Orinoco y Misión de Huinalá (Oxxo) 5:23 a. m. · Carr. "
            "Juárez–Apodaca (Little Caesar) 5:26 a. m. · Carr. "
            "Juárez–Apodaca y Huinalá 5:27 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": True,
    },
    {
        "alias": ["satelite"],
        "ruta": "Satélite-Pilares",
        "paradas": (
            "Farmacia Ami 5:20 a. m. / 1:40 p. m. / 9:40 p. m. · Frente "
            "al Oxxo de Bosques de Cast. 5:21 a. m. · Carnicería Cantú "
            "5:23 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pilares",
        "lejos": False,
    },
    {
        "alias": ["pueblos", "abasolo"],
        "ruta": "Pueblos",
        "paradas": (
            "Que Pollo 4:50 a. m. / 1:20 p. m. / 9:20 p. m. · Comandancia "
            "Abasolo 5:04 a. m. · Dif. El Carmen 5:15 a. m. · Oxxo San "
            "Isidro 5:32 a. m."
        ),
        "solo_dia": False,
        "punto_alias": None,
        "lejos": False,
    },
    {
        "alias": ["metroplex"],
        "ruta": "Fraustro",
        "paradas": (
            "Solorio Refaccionaria Av. Metroplex 5:07 a. m. · Consultorio "
            "Médico San Marcos Av. Metroplex 5:10 a. m. · Parabus "
            "Metroplex cruz Av. Estelaris 5:14 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": False,
    },
    {
        "alias": ["fresnos"],
        "ruta": "Fresnos",
        "paradas": (
            "Monte Berneses (Plaza) 4:50 a. m. / 1:20 p. m. / 9:33 p. m. "
            "· Oxxo Valle del Norte 5:30 a. m. · Rotonda 5:35 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "bosques de los nogales",
        "lejos": False,
    },
    {
        "alias": ["fraustro"],
        "ruta": "Fraustro",
        "paradas": (
            "Farmacia Guadalajara (enfrente a Sendero) 4:50 a. m. / 1:20 "
            "p. m. / 9:15 p. m. · Av. Metroplex 5:07 a. m. · Av. Los "
            "Nogales (Parabus Retorno) 5:47 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "bosques de los nogales",
        "lejos": False,
    },
    {
        "alias": ["solidaridad"],
        "ruta": "Solidaridad",
        "paradas": (
            "Valle de Lincoln (Iglesia) 4:20 a. m. / 12:20 p. m. / 8:30 "
            "p. m. · Aztlán (Estación Talleres) 4:50 a. m. · Carr. "
            "Salinas (Campo Militar) 5:38 a. m."
        ),
        "solo_dia": False,
        "punto_alias": "pueblo nuevo",
        "lejos": True,
    },
]

# ---------------------------------------------------------------------------
# NIDEC — 2 rutas (croquis LIPU). Horas verificadas en la imagen del
# croquis; las de tarde de Cantoral (filas 12-14) rompen la secuencia y
# no se usan. "San Isidro" y "Pueblo Nuevo" están en la lista de zonas
# de la guía, pero solo San Isidro es parada de una ruta (Tréboles):
# Pueblo Nuevo no es parada de ninguna de las 2 rutas.
# ---------------------------------------------------------------------------
RUTAS_NIDEC: list[dict] = [
    {
        "alias": [
            "treboles", "paseo las flores", "cantoral",
            "lomas de san martin", "san isidro", "av lucca", "lucca",
            "placido domingo", "cuco sanchez", "rio orinoco",
            "rio madera", "rio pilon", "dulces nombres", "paris",
            "jardin", "encanto", "colector", "cordoba",
        ],
        "ruta": "Tréboles",
        "paradas": (
            "Av. Tréboles y Jardín (enfrente de Aurrera) 5:35 a. m. / "
            "5:35 p. m. · Del Colector y Paseo de las Flores (enfrente "
            "de Préstamo Express) 5:42 a. m. / 5:42 p. m. · OXXO entrada "
            "a Lomas de San Martín 5:51 a. m. / 5:51 p. m. · Calle Roma "
            "y Av. Lucca (frente a Bodega Aurrera) 5:56 a. m. / 5:56 "
            "p. m. · Bodega Aurrera Cantoral (Plácido Domingo y Av. "
            "Lucca) 6:00 a. m. · San Isidro y Río Orinoco (Oxxo) 6:14 "
            "a. m. / 5:54 p. m. · San Isidro y Río Madera 6:15 a. m. / "
            "5:55 p. m. Llegada a planta 6:40 a. m. / 6:40 p. m."
        ),
        "nota": (
            "Las horas de tarde de las paradas de Cantoral (Plácido "
            "Domingo y Av. Lucca en adelante) no están claras en el "
            "croquis: se confirman con Santiago."
        ),
    },
    {
        "alias": [
            "santa elena", "san patricio", "almeria", "san roberto",
            "san jorge", "agua fria", "artemio trevino",
            "rincon de las fuentes", "triana", "residencial apodaca",
            "torrecena", "tarragona", "mirador de apodaca",
        ],
        "ruta": "Santa Elena",
        "paradas": (
            "Av. Torrecena y Av. Santa Elena 5:40 a. m. / 5:20 p. m. · "
            "(Parabus) Av. Tarragona 5:42 a. m. / 5:22 p. m. · (Bodega "
            "Aurrera) Sec. San Patricio 5:44 a. m. / 5:24 p. m. · (Oxxo) "
            "Sec. San Roberto 5:48 a. m. / 5:28 p. m. · (Oxxo) Sec. San "
            "Jorge 5:50 a. m. / 5:30 p. m. · (Parabus) Agua Fría 5:57 "
            "a. m. / 5:37 p. m. · (Parabus) Artemio Treviño 5:59 a. m. / "
            "5:39 p. m. · (Seven) Rincón de las Fuentes 6:04 a. m. / "
            "5:44 p. m. · (Parabus) Triana 6:14 a. m. / 5:54 p. m. · "
            "(Parabus) Residencial Apodaca 6:16 a. m. / 5:56 p. m. "
            "Llegada a planta 6:40 a. m. / 6:40 p. m."
        ),
    },
]

ZONAS_NIDEC = (
    "Tréboles (Tréboles, Paseo Las Flores, Cantoral, Lomas de San "
    "Martín y San Isidro) y Santa Elena (Santa Elena, San Patricio, "
    "Almería, San Roberto, San Jorge, Agua Fría, Artemio Treviño, "
    "Rincón de las Fuentes, Triana y Residencial Apodaca)"
)

# ---------------------------------------------------------------------------
# PCN — 5 rutas verificadas (valoracion-rutas-pcn-nidec.md, del mapa de
# rutas de la guía oficial + casos verificados). Solo Juárez–Guadalupe
# trae horas verificadas; las demás rutas dan paradas, y la hora exacta
# de cada parada se confirma con Santiago ("nota"). Los casos verificados
# son entradas propias con su parada más cercana + horas. "sin_ruta_
# cercana": verificado que NO hay parada cercana (Lomas de San Martín).
# ---------------------------------------------------------------------------
RUTAS_PCN: list[dict] = [
    {
        "alias": [
            "sendero", "sendero 2", "escobedo", "apodaca",
            "concepcion barragan", "ebanos", "santa cecilia",
            "camino a santa rosa", "soriana sendero", "metroplex",
            "hacienda santa irma", "soriana raul salinas", "home depot",
            "wal-mart",
        ],
        "ruta": "Sendero",
        "paradas": (
            "Escobedo: Soriana Raúl Salinas · Home Depot · Wal-Mart. "
            "Apodaca centro: Concepción Barragán · Ébanos · Santa "
            "Cecilia · Camino a Santa Rosa · Soriana Sendero · "
            "Metroplex · Hacienda Santa Irma. Entre la ruta Sendero "
            "(tarde/noche) y la Sendero 2 (día) cubren los 3 turnos."
        ),
        "nota": (
            "La hora exacta de cada parada se confirma con Santiago."
        ),
    },
    {
        "alias": [
            "sendero 1", "escobedo", "carretera a monclova",
            "av chocolate", "soriana hiper",
        ],
        "ruta": "Sendero 1",
        "paradas": (
            "Escobedo por Carretera a Monclova: Av. Chocolate · Soriana "
            "Raúl Salinas · Home Depot · Soriana Híper · Wal-Mart "
            "(solo turno de día)."
        ),
        "nota": (
            "La hora exacta de cada parada se confirma con Santiago."
        ),
    },
    {
        "alias": [
            "juarez", "guadalupe", "eloy cavazos", "lopez mateos",
            "carretera san mateo", "quinta roo",
        ],
        "ruta": "Juárez–Guadalupe",
        "paradas": (
            "Corredor Eloy Cavazos–López Mateos (Carretera San Mateo, "
            "Av. Quinta Roo). Salidas desde Juárez: 5:00 a. m. / 1:00 "
            "p. m. / 8:30 p. m. (3 turnos)."
        ),
    },
    {
        "alias": [
            "zuazua", "pesqueria", "entronque laredo", "villas de alcala",
            "real de palmas", "bodega aurrera valle de santa elena",
            "oxxo floresta", "colinas del aeropuerto",
        ],
        "ruta": "Zuazua–Pesquería",
        "paradas": (
            "Entronque Laredo y Zuazua · Villas de Alcalá · Real de "
            "Palmas · Bodega Aurrera Valle de Santa Elena · OXXO "
            "Floresta · Colinas del Aeropuerto."
        ),
        "nota": (
            "La hora exacta de cada parada se confirma con Santiago."
        ),
    },
    {
        "alias": [
            "colinas", "la floresta", "las haciendas",
            "perimetral centro", "av las florestas",
        ],
        "ruta": "Colinas",
        "paradas": (
            "Colinas del Aeropuerto · La Floresta · Las Haciendas "
            "(Perimetral Centro, Av. Las Florestas)."
        ),
        "nota": (
            "La hora exacta de cada parada se confirma con Santiago."
        ),
    },
    {
        "alias": ["prados de la cieneguita", "la cieneguita", "cieneguita"],
        "ruta": "Sendero",
        "paradas": (
            "Parada más cercana: Av. Metroplex (0.6 km) 6:10 a. m. / "
            "2:15 p. m. / 9:45 p. m."
        ),
    },
    {
        "alias": ["el carmen", "privada los prados", "villas del arco"],
        "ruta": "Sendero",
        "paradas": (
            "Parada más cercana: Soriana Raúl Salinas (7.6 km) 5:30 "
            "a. m. / 1:05 p. m. / 8:35 p. m."
        ),
    },
    {
        "alias": ["lomas de san martin"],
        "ruta": "",
        "paradas": (
            "En Lomas de San Martín no hay parada cercana de PCN: la "
            "más cercana queda a 9.3 km. La parada exacta se confirma "
            "con Santiago."
        ),
        "sin_ruta_cercana": True,
    },
]

MUNICIPIOS_PCN: list[tuple[str, str]] = [
    ("apodaca", "Apodaca"),
    ("san nicolas", "San Nicolás"),
    ("guadalupe", "Guadalupe"),
    ("escobedo", "Escobedo"),
    ("juarez", "Juárez"),
    ("pesqueria", "Pesquería"),
    ("zuazua", "Zuazua"),
]

# ---------------------------------------------------------------------------
# PIASA — 4 rutas del croquis de octubre 2026 (comparativa transcrita).
# Solo se dan las horas que trae la transcripción. Llegada a planta
# 5:45 a. m. / 1:45 p. m. / 9:45 p. m.
# ---------------------------------------------------------------------------
RUTAS_PIASA: list[dict] = [
    {
        "alias": [
            "guadalupe", "apodaca", "huinala", "juarez", "san javier",
            "gaspar castano", "rio orinoco", "miguel aleman",
            "israel cavazos", "eloy cavazos", "pablo livas",
            "juarez blancas", "benito juarez", "rio papaloapan",
            "valle de guadalajara", "ruiz cortines", "san miguel",
            "orquidea", "acapulco", "charco blanco", "rhodesia",
            "villas de san carlos",
        ],
        "ruta": "Guadalupe–Apodaca",
        "paradas": (
            "Av. Acueducto (Mister Pizza) · Av. Israel Cavazos y Pablo "
            "Livas (Smart) · Huinalá – San Miguel y Orquídea · Carr. "
            "Juárez–Apodaca y Cam. a San Javier (Bodega Aurrera) 5:22 "
            "a. m. / 1:00 p. m. / 9:15 p. m. · Gaspar Castaño 5:25 "
            "a. m. / 1:03 p. m. / 9:18 p. m. · Río Orinoco 5:28 a. m. / "
            "1:07 p. m. / 9:22 p. m. · Miguel Alemán (AutoZone) 5:32 "
            "a. m. / 1:15 p. m. / 9:26 p. m. Llegada a planta 5:45 "
            "a. m. / 1:45 p. m. / 9:45 p. m."
        ),
    },
    {
        "alias": [
            "colinas", "santa engracia", "loma larga", "floresta",
            "rio nilo", "mariano matamoros", "canal sur",
        ],
        "ruta": "Colinas",
        "paradas": (
            "Calle Mariano Matamoros · Villa Regina y Villa Cleopatra · "
            "Gasolinera Parabús de Santa Engracia · Av. Central y Loma "
            "Larga · OXXO Floresta · Av. Central y Río Nilo · Av. "
            "Central y P. Oriente · Monterrey y Canal Sur · Av. Central "
            "y Monterrey · Av. Central y Calle Mante · Zacatecas y "
            "Miguel Alemán. Llegada a planta 5:45 a. m. / 1:45 p. m. / "
            "9:45 p. m."
        ),
        "nota": (
            "Las horas de las paradas de esta ruta no están en el "
            "croquis que tengo: se confirman con Santiago."
        ),
    },
    {
        "alias": [
            "cantoral", "lucca", "placido domingo", "cuco sanchez",
            "cantautores", "pianoro", "san martin", "roma", "prado",
            "treboles", "girasol", "colector", "florencia",
            "santa sofia", "san benito", "dulces nombres", "fundadores",
            "rio nilo", "rio orinoco", "rio pilon", "rio madeira",
            "murillo",
        ],
        "ruta": "Cantoral",
        "paradas": (
            "Av. Lucca y Plácido Domingo (Bodega Aurrera Cantoral) 4:40 "
            "a. m. / 12:40 p. m. / 8:40 p. m. · Av. Lucca y Cuco Sánchez "
            "(OXXO Cantoral) · Av. Lucca y Cantautores · Av. Roma y "
            "Pianoro (OXXO San Martín) · Av. del Prado y Av. Tréboles · "
            "Av. del Colector (Parabús / Bodega Aurrera Express) · Av. "
            "Las Flores y Estambul · Fracc. Santa Sofía · Col. San "
            "Benito · Río Pilón (Carnicería Murillo). Llegada a planta "
            "5:45 a. m. / 1:45 p. m. / 9:45 p. m."
        ),
        "nota": (
            "Solo tengo la hora de la primera parada; las demás se "
            "confirman con Santiago."
        ),
    },
    {
        "alias": [
            "palmas", "santa elena", "imperio", "conquista", "suprema",
            "zuazua", "santa clara", "mision santa elena",
            "mision sta elena", "barcelona", "materiales reyna",
            "santa barbara", "sector san roberto", "sector san jorge",
            "sector san juan", "mirador de apodaca", "ciudad natura",
            "artemio trevino", "triana", "flex park",
        ],
        "ruta": "Palmas–Sta. Elena",
        "paradas": (
            "Av. del Imperio 4:30 a. m. / 12:20 p. m. / 8:30 p. m. · Av. "
            "Palmas y De la Conquista (Seven) · Av. Palmas (frente a La "
            "Suprema) · Carr. a Zuazua (puente peatonal Sta. Clara) · "
            "Misión Sta. Elena · Av. Sta. Elena y Barcelona · Av. Sta. "
            "Elena (Sector San Roberto) · Av. Sta. Elena (Sector San "
            "Jorge) · Av. Sta. Elena (Sector San Juan) · Mirador de "
            "Apodaca · Ciudad Natura · Artemio Treviño · Triana (Seven "
            "Eleven) · Flex Park. Llegada a planta 5:45 a. m. / 1:45 "
            "p. m. / 9:45 p. m."
        ),
        "nota": (
            "Solo tengo la hora de la primera parada; las demás se "
            "confirman con Santiago."
        ),
    },
]


# ---------------------------------------------------------------------------
# Respuestas por empresa (texto listo para mandar).
# ---------------------------------------------------------------------------
def _aviso_lejos(distancia_km) -> str:
    dist = f" (≈{distancia_km} km)" if distancia_km else ""
    return (
        f"⚠️ Ojo: el punto queda lejos{dist}. El candidato tiene que "
        "poder llegar ahí para la entrevista (es un solo viaje). "
        "Confírmalo con él; si no puede llegar, pregúntale a Santiago."
    )


def _texto_ruta_cedis(texto: str) -> str:
    entradas = _match_entries(RUTAS_CEDIS, texto)
    if entradas:
        partes = ["🚌 Sí, hay ruta de CEDIS:"]
        hay_ruta = False
        todas_solo_dia = True
        for e in entradas:
            if e.get("sin_ruta"):
                partes.append("En Pesquería no hay ruta diaria de CEDIS.")
            else:
                hay_ruta = True
                todas_solo_dia = todas_solo_dia and bool(e.get("solo_dia"))
                partes.append(f"🚌 Ruta {e['ruta']}: {e['paradas']}")
            sug = (
                suggest_cedis_point(e["punto_alias"])
                if e.get("punto_alias")
                else None
            )
            if sug:
                partes.append(
                    f"📍 Para la entrevista (un solo viaje): {sug['punto']} "
                    f"— Recorrido {sug['recorrido']}. Cita: {sug['cita']} "
                    f"a. m. (salida {sug['salida']} a. m.)."
                )
                if e.get("lejos") or sug.get("lejos"):
                    km = e.get("distancia_km") or sug.get("distancia_km")
                    partes.append(_aviso_lejos(km))
            elif e.get("punto_alias") is None:
                partes.append(
                    "El punto de reclutamiento depende de la colonia: dime "
                    "en qué colonia vive el candidato y te digo el punto y "
                    "la cita."
                )
            else:
                partes.append(
                    "El punto de reclutamiento para esa zona se confirma "
                    "con Santiago."
                )
        if hay_ruta:
            if todas_solo_dia:
                partes.append(
                    "Estas rutas solo tienen horario de día en el croquis."
                )
            partes.append("⏰ Hay que estar en la parada 10 minutos antes.")
        return "\n".join(partes)
    # Sin ruta que coincida: si el punto sí se reconoce, se da el punto
    # y se deriva la parada diaria; si no, se deriva todo.
    sug = suggest_cedis_point(texto)
    if sug:
        return texto_sugerencia(sug) + (
            "\n\n🚌 La parada diaria del transporte para esa colonia no la "
            "tengo confirmada en el croquis, se confirma con Santiago."
        )
    return (
        "No reconozco esa colonia o municipio para CEDIS. El punto de "
        "reclutamiento y la ruta se confirman con Santiago. ¿Me dices la "
        "colonia exacta del candidato?"
    )


def _texto_ruta_nidec(texto: str) -> str:
    entradas = _match_entries(RUTAS_NIDEC, texto)
    if entradas:
        partes = ["🚌 Sí, hay ruta de NIDEC:"]
        for e in entradas:
            partes.append(f"🚌 Ruta {e['ruta']}: {e['paradas']}")
            if e.get("nota"):
                partes.append(e["nota"])
        partes.append(ENTREVISTA_AUTOZONE)
        partes.append("⏰ Hay que estar en la parada 10 minutos antes.")
        return "\n".join(partes)
    return (
        "NIDEC solo tiene 2 rutas: " + ZONAS_NIDEC + ". Si tu colonia no "
        "está en esas zonas, pregúntale a Santiago. Ojo: NIDEC da $48 a "
        "la semana de apoyo de transporte aunque no tenga ruta."
    )


def _texto_ruta_pcn(texto: str) -> str:
    entradas = _match_entries(RUTAS_PCN, texto)
    if entradas:
        partes = ["🚌 Ruta de PCN:"]
        hay_parada = False
        for e in entradas:
            if e.get("sin_ruta_cercana"):
                partes.append(e["paradas"])
            else:
                hay_parada = True
                partes.append(f"🚌 Ruta {e['ruta']}: {e['paradas']}")
                if e.get("nota"):
                    partes.append(e["nota"])
        partes.append(ENTREVISTA_AUTOZONE)
        if hay_parada:
            partes.append("⏰ Hay que estar en la parada 10 minutos antes.")
        return "\n".join(partes)
    texto_n = normalizar(texto)
    for alias, nombre in MUNICIPIOS_PCN:
        if alias in texto_n:
            return (
                f"Sí, PCN tiene transporte en {nombre}. La parada exacta "
                "y la hora se confirman con Santiago.\n"
                + ENTREVISTA_AUTOZONE
            )
    return (
        "PCN tiene transporte en Apodaca, San Nicolás, Guadalupe, "
        "Escobedo, Juárez, Pesquería y Zuazua. Si tu candidato vive en "
        "otro municipio, la ruta se confirma con Santiago. ¿En qué "
        "municipio vive?"
    )


def _texto_ruta_piasa(texto: str) -> str:
    entradas = _match_entries(RUTAS_PIASA, texto)
    if entradas:
        partes = ["🚌 Sí, hay ruta de PIASA:"]
        for e in entradas:
            partes.append(f"🚌 Ruta {e['ruta']}: {e['paradas']}")
            if e.get("nota"):
                partes.append(e["nota"])
        partes.append(ENTREVISTA_AUTOZONE)
        partes.append(
            "Los documentos para la entrevista se confirman con el "
            "coordinador."
        )
        partes.append("⏰ Hay que estar en la parada 10 minutos antes.")
        return "\n".join(partes)
    return (
        "PIASA tiene 4 rutas: Guadalupe–Apodaca, Colinas, Cantoral y "
        "Palmas–Sta. Elena. Llegada a planta 5:45 a. m. / 1:45 p. m. / "
        "9:45 p. m. Dime la colonia y te digo si hay ruta.\n"
        + ENTREVISTA_AUTOZONE
    )


RUTAS_GENERICAS = {
    "ASPEN": ("ASPEN tiene 11 rutas diarias Planta 2: Margaritas, Real de Palmas, "
              "Cañada Blanca, Santa María, Pesquería, Villas Regina, Juárez, "
              "Metroplex, Cantoral, Valle del Roble y Ciénega. Llegada a planta "
              "5:45 día / 13:45 tarde / 21:15 noche. Puntos Human Element Ruta 1 "
              "Cadereyta-Juárez y Ruta 2 Apodaca-Pesquería, oficina Apodaca Centro "
              "Ignacio Allende 317-D, 7:00-10:00 a.m."),
    "BREMBO": ("Brembo tiene 7 rutas diarias: Margaritas, Villas del Arco y Jaral, "
               "Buena Vista-San Miguel, Colinas del Aeropuerto, Sendero, Real de "
               "Palmas-Zuazua y Zapata-Pilares. Reclutamiento: rutas Jonathan "
               "Ibarra #1 (Zuazua/Ciénega/Salinas 6:30-7:00) y #2 (Jaral 8:00, "
               "Villas del Arco 8:10); Escobedo: OXXO Águila Real 6:30, Merco "
               "Buena Vista 6:32, OXXO Laderas 6:40, Tránsito C4 6:55."),
    "INDALUM": ("Indalum tiene 9 rutas: Cantoral, Pueblo Nuevo, V. Juárez, Colinas, "
                "San Roque, San Bernabé, Palmas, Santa Elena y Santa Isabel. "
                "Llegada 5:45 / 13:45 / 22:15. El candidato se va en transporte "
                "a la entrevista, parada oficial 10 min antes."),
    "ALCO": ("ALCO tiene transporte: Real de Palmas, Apoyo Palmas-Portales, "
             "Portales y Salinas Alternativa. Llegada a planta 6:45 / 14:45 / "
             "22:45. Puede usarlo para entrevista; confirma punto y hora con "
             "coordinación."),
    "PANDUIT": ("Panduit transporte gratis. Planta 3: Villas Regina, Santa Isabel, "
                "Villas de Alcalá, Pablo Livas, Rómulo Garza, Bosques de San "
                "Miguel, Santo Domingo, Santa María y Valle de Santa Elena. "
                "Planta 2: Villas de Alcalá, Villas Regina, Santa Isabel, San "
                "Javier, Pablo Livas, Fomerrey 11/Rómulo Garza, Real de Palmas, "
                "Bosques de San Miguel, Colinas del Aeropuerto, Valle de Santa "
                "Elena, Guadalupe, Santo Domingo, Santa María y Pedro Martínez. "
                "En Ciénega tiene parada Plaza Carrizalejo (hora exacta se "
                "confirma con coordinación). Entrevista oficina HR Connect 7:00 a.m."),
    "DALTILE": ("DALTILE NO tiene transporte. El candidato llega por su cuenta; "
                "citados en el AutoZone y, si llega directo a planta, dice que "
                "va de parte de Grupo Master."),
}

_COLONIAS_CONOCIDAS = (
    "apodaca", "juarez", "zuazua", "pesqueria", "cienega", "salinas",
    "el carmen", "escobedo", "guadalupe", "san nicolas", "san pedro",
    "santa catarina", "cantoral", "pueblo nuevo", "real de palmas",
    "villas del arco", "jaral", "santa elena", "treboles", "metroplex",
    "mirador de san antonio", "carrizalejo", "ruisenores", "santa isabel",
    "villas regina", "colinas del aeropuerto", "felix u gomez",
)


def _texto_ruta_lenovo(texto: str) -> str:
    sug = suggest_lenovo_point(texto)
    if sug:
        return ("🚌 Sí, Lenovo tiene recorrido de reclutamiento HUNTER7:\n"
                + texto_sugerencia(sug)
                + "\nRuta diaria de planta (ya trabajando): Santo Domingo, "
                  "Félix U. Gómez, Conquistadores, San Miguel, Diego Díaz, "
                  "Metroplex, La Fe, Pueblo Nuevo y Ciénega-Ara.")
    return ("Lenovo tiene 6 recorridos HUNTER7: Juárez 1, Roberto, Juárez 2, "
            "Zuazua, Pesquería y Cantoral-Pueblo Nuevo. Si ningún recorrido le "
            "queda, cita directo 6:30 a.m. en agencia HUNTER7, Miguel Hidalgo "
            "122, Apodaca Centro. Dime la colonia exacta y te confirmo el "
            "punto; si no la reconozco, se confirma con Santiago.")


def texto_ruta(empresa: str, texto: str) -> str:
    """Respuesta de ruta para una de las 9 empresas activas."""
    t = normalizar(texto)
    if any(c in t for c in _INACTIVAS) and empresa not in _EMPRESAS:
        return "PCN y PIASA ya no son empresas activas. Ofrece una de las 9 de /vacantes."
    if empresa == "CEDIS":
        return _texto_ruta_cedis(texto)
    if empresa == "NIDEC":
        return _texto_ruta_nidec(texto)
    if empresa == "LENOVO":
        return _texto_ruta_lenovo(texto)
    if empresa in RUTAS_GENERICAS:
        base = "🚌 " + RUTAS_GENERICAS[empresa]
        if empresa == "DALTILE":
            return base
        # Cobertura por zona verificada (companies.zonas_ruta): si la
        # colonia es de una zona sin ruta de esta empresa, no listar
        # rutas como si aplicaran ahí.
        from companies import EMPRESAS, zona_de_colonia
        zona = zona_de_colonia(texto)
        if zona and zona not in EMPRESAS[empresa].get("zonas_ruta", set()):
            return ("🚌 No tengo ruta verificada de "
                    f"{EMPRESAS[empresa]['nombre']} para esa zona. "
                    "Se confirma con Santiago antes de citar; no inventes parada.")
        if any(c in t for c in _COLONIAS_CONOCIDAS):
            return (base + "\nLa parada y hora exactas para esa colonia se "
                    "confirman con coordinación/Santiago antes de citar: "
                    "no inventes parada.")
        return (base + "\nDime la colonia exacta del candidato y se "
                "confirma parada y hora con Santiago.")
    return TEXTO_SIN_EMPRESA


def tiene_dato_ruta(empresa: str, texto: str) -> bool:
    if empresa == "CEDIS":
        return bool(_match_entries(RUTAS_CEDIS, texto)) or bool(suggest_cedis_point(texto))
    if empresa == "NIDEC":
        return bool(_match_entries(RUTAS_NIDEC, texto))
    if empresa == "LENOVO":
        return bool(suggest_lenovo_point(texto))
    if empresa in RUTAS_GENERICAS:
        t = normalizar(texto)
        return any(c in t for c in _COLONIAS_CONOCIDAS)
    return False


# "San Isidro" y "Santa Rosa" a secas son ambiguos: hay varios lugares
# con ese nombre. Nunca se auto-mapean en ninguna empresa.
__all__ = [
    "AMBIGUOS",
    "RUTAS_CEDIS",
    "RUTAS_NIDEC",
    "RUTAS_PCN",
    "RUTAS_PIASA",
    "MUNICIPIOS_PCN",
    "TEXTO_SIN_EMPRESA",
    "es_pregunta_ruta",
    "detectar_empresa",
    "texto_ruta",
    "tiene_dato_ruta",
]
