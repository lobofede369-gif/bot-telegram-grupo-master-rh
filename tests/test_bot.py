"""Tests del bot. Se corren sin Telegram ni claves:
    python tests/test_bot.py
Sale con código 0 si todo pasa.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from validation import (  # noqa: E402
    format_ficha,
    normalizar_hora,
    valid_ciudad,
    valid_cuenta,
    valid_edad,
    valid_fecha,
    valid_nombre,
    valid_telefono,
)
from points import suggest_cedis_point, texto_sugerencia  # noqa: E402

FAILURES = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


# --- Validadores: registro ---
check("nombre completo válido", valid_nombre("María del Carmen Méndez"))
check("nombre de una palabra inválido", not valid_nombre("María"))
check("nombre corto inválido", not valid_nombre("Al"))
check("CLABE 18 dígitos válida", valid_cuenta("012 180 0123456789 01"))
check("cuenta 10 dígitos válida", valid_cuenta("1234567890"))
check("cuenta corta inválida", not valid_cuenta("12345"))
check("cuenta con letras inválida", not valid_cuenta("abc1234567"))
check("ciudad válida", valid_ciudad("Apodaca"))
check("ciudad corta inválida", not valid_ciudad("Ap"))

# --- Validadores: ficha ---
check("edad 20 válida", valid_edad("20"))
check("edad 17 inválida", not valid_edad("17"))
check("edad 71 válida (ASPEN 18+ sin límite)", valid_edad("71"))
check("edad con texto inválida", not valid_edad("veinte"))
check("teléfono 10 dígitos válido", valid_telefono("8116977931"))
check("teléfono +52 válido", valid_telefono("+52 81 2014 9052"))
check("teléfono corto inválido", not valid_telefono("123456"))
check("fecha DD/MM válida", valid_fecha("05/12"))
check("fecha DD/MM/AAAA válida", valid_fecha("05/12/2026"))
check("fecha inválida (mes 13)", not valid_fecha("05/13"))
check("fecha con texto inválida", not valid_fecha("mañana"))
# El día debe existir en el mes: 31 de febrero y 31 de abril no existen.
check("fecha 31/02 inválida", not valid_fecha("31/02"))
check("fecha 31/04 inválida", not valid_fecha("31/04"))
check("fecha 30/04 válida", valid_fecha("30/04"))
check("fecha 29/02 sin año válida (hay años bisiestos)", valid_fecha("29/02"))
check("fecha 29/02/2023 inválida", not valid_fecha("29/02/2023"))
check("fecha 29/02/2024 válida", valid_fecha("29/02/2024"))

# --- Hora de cita escrita a mano ---
check("hora 9:30 válida", normalizar_hora("9:30") == "9:30 a. m.")
check("hora 9:30 a.m. válida", normalizar_hora("9:30 a.m.") == "9:30 a. m.")
check("hora 09:30 am válida", normalizar_hora("09:30 am") == "9:30 a. m.")
check("hora con texto inválida", normalizar_hora("mañana") is None)
check("hora 13:00 es 1:00 p. m.", normalizar_hora("13:00") == "1:00 p. m.")
check("hora 9:3 inválida", normalizar_hora("9:3") is None)

# --- Formato de ficha ---
ficha = format_ficha(
    {
        "fecha": "02/12",
        "nombre": "Jesús Emmanuel Medina Rodríguez",
        "edad": "20",
        "telefono": "8116977931",
        "colonia": "Privadas de Santa Clara",
        "punto": "AutoZone del centro de Apodaca",
        "hora": "9:00 a. m.",
        "empresa": "NIDEC",
        "puesto": "Ayudante General",
        "reclutador": "Maribel Guerrero Reyes",
        "lider": "Nidia",
    }
)
check("ficha trae fecha", "02/12" in ficha)
check("ficha trae nombre", "Jesús Emmanuel Medina Rodríguez" in ficha)
check("ficha trae edad", "Edad: 20" in ficha)
check("ficha trae teléfono", "8116977931" in ficha)
check("ficha trae punto", "AutoZone del centro de Apodaca" in ficha)
check("ficha trae reclutador", "Maribel Guerrero Reyes" in ficha)
check("ficha NIDEC formato largo", "Empresa para la que citan" in ficha)
check("ficha CEDIS líder default", "NIDIA RAMÍREZ" in format_ficha({"empresa":"CEDIS Salinas"}))

# --- Seguridad de contenido: lo que ven los reclutadores ---
# 1) Nunca el nombre prohibido en textos visibles.
# 2) Nunca la cifra de NIDEC que recibe Santiago ($1,500) en textos del bot.
# 3) Las cifras del reclutador sí están: PCN $540/$600/$720/$840, NIDEC $900,
#    CEDIS $500, PIASA $500.
# 4) Nunca nombres de rutas ni puntos de reclutamiento en las páginas
#    de /vacantes ni en la base de conocimiento: las rutas las contesta
#    el bot con los datos verificados de routes.py (nunca se listan en
#    páginas ni en respuestas libres de la IA). El punto de reunión para
#    entrevistas de PCN/NIDEC/PIASA (AutoZone) sí está permitido: es
#    punto fijo de entrevista, no de reclutamiento, y la ficha depende
#    de él.
#    EXCEPCIÓN: points.py SÍ contiene los puntos CEDIS y paradas de
#    transporte verificadas, pero solo para la sugerencia automática de
#    la ficha (nunca se listan en páginas ni en respuestas libres). Por
#    eso points.py NO está en VISIBLE_FILES: el chequeo de abajo cubre
#    texts.py, handlers.py y ai.py, donde no debe aparecer ningún nombre
#    de punto o ruta. routes.py es la otra excepción: ahí viven TODAS
#    las rutas verificadas de las 4 empresas para el Q&A.
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VISIBLE_FILES = [
    os.path.join(BASE, "texts.py"),
    os.path.join(BASE, "handlers.py"),
    os.path.join(BASE, "ai.py"),
]
blob = ""
for path in VISIBLE_FILES:
    with open(path, encoding="utf-8") as f:
        blob += f.read() + "\n"

# Nombres de puntos de reclutamiento CEDIS y de rutas NIDEC/PIASA: jamás
# deben aparecer en textos del bot.
FORBIDDEN_PLACES = [
    "Pueblo Nuevo", "Valle Santa Elena", "Santa Clara", "Real de Palmas",
    "Real San Pedro", "Villas de Alcalá", "Paseo del Roble", "Real del Sol",
    "Ciénega Centro", "Bella Vista", "Ruiseñor", "Pilares",
    "Valle del Norte", "Bosques de los Nogales", "Jaral", "Villas del Arco",
    "Tréboles", "Paseo Las Flores", "Cantoral", "San Isidro", "Agua Fría",
    "Artemio Treviño", "Rincón de las Fuentes", "Triana",
    "Residencial Apodaca", "Lomas de San Martín",
    "Guadalupe–Apodaca", "Palmas–Sta. Elena", "Colinas",
]

check(
    "sin nombre prohibido en textos visibles",
    "orlando" not in blob.lower(),
)
check("sin comisiones Santiago NIDEC/Brembo", "$1,650" not in blob)
check("capacitación trae Brembo $1,450", "$1,450" in blob)
check("capacitación trae NIDEC $900", "NIDEC $900" in blob)
check("capacitación trae CEDIS $500", "CEDIS $500" in blob)
check("capacitación trae DALTILE $800", "DALTILE $800" in blob)
check("punto AutoZone presente", "AutoZone del centro de Apodaca" in blob)
check("sin MASTERBOT para candidatos", "MASTERBOT" not in blob)
check("PCN/PIASA no activas en textos", "ya no son empresas activas" in blob)

# --- Capacitación: 12 pasos del protocolo Human Element ---
from texts import COMPANY_PAGES, TRAINING_STEPS  # noqa: E402

check("12 pasos de capacitación", len(TRAINING_STEPS) == 12)
check(
    "paso 1 es hacer publicaciones",
    "Haz tus publicaciones" in TRAINING_STEPS[0]["title"],
)
check("paso 2 es unirse a grupos", "Únete a 10 grupos" in TRAINING_STEPS[1]["title"])
check("paso 5 valida INE", "INE" in TRAINING_STEPS[4]["text"])
check(
    "paso 5 no lista puntos",
    not any(p in TRAINING_STEPS[4]["text"] for p in FORBIDDEN_PLACES),
)
check("paso 8 confirma 20 minutos", "20 minutos" in TRAINING_STEPS[7]["text"])
check(
    "paso 9 recuerda Human Element",
    "Human Element" in TRAINING_STEPS[8]["text"],
)
check(
    "paso 12 paga domingo CEDIS",
    "domingo" in TRAINING_STEPS[11]["text"].lower(),
)
check("paso 12 trae Brembo $1,450", "$1,450" in TRAINING_STEPS[11]["text"])
check("paso 12 trae CEDIS $500", "$500" in TRAINING_STEPS[11]["text"])
check("paso 12 trae Panduit $500", "Panduit $500" in TRAINING_STEPS[11]["text"])
check(
    "paso 1 aclara que el bot no publica",
    "no publico" in TRAINING_STEPS[0]["text"].lower(),
)

# --- Páginas por empresa: prestaciones, horarios, nómina ---
check("9 páginas de empresa", set(COMPANY_PAGES) == {
    "CEDIS","ASPEN","BREMBO","INDALUM","LENOVO","ALCO","PANDUIT","NIDEC","DALTILE"})
check("Brembo $1,450 y maquinado fuera", "$1,450" in COMPANY_PAGES["BREMBO"]["text"] and "Maquinado FUERA" in COMPANY_PAGES["BREMBO"]["text"])
check("Lenovo fijo día y vista", "fijo de día" in COMPANY_PAGES["LENOVO"]["text"] and "examen de la vista" in COMPANY_PAGES["LENOVO"]["text"])
check("ALCO sin examen $2,912.24", "SIN examen" in COMPANY_PAGES["ALCO"]["text"] and "$2,912.24" in COMPANY_PAGES["ALCO"]["text"])
check("Panduit Connect.hr", "Connect.hr" in COMPANY_PAGES["PANDUIT"]["title"])
check("DALTILE sin transporte", "SIN transporte" in COMPANY_PAGES["DALTILE"]["text"])
check("CEDIS examen sin ayuno", "SIN ayuno" in COMPANY_PAGES["CEDIS"]["text"])
check("NIDEC HSBC $2,673", "HSBC" in COMPANY_PAGES["NIDEC"]["text"] and "$2,673" in COMPANY_PAGES["NIDEC"]["text"])
check("Indalum $700", "$700" in COMPANY_PAGES["INDALUM"]["text"])
check("ASPEN $500 domingo", "domingo" in COMPANY_PAGES["ASPEN"]["text"])

# --- Sugerencia de punto CEDIS (solo para la ficha) ---
# Cada fila de la tabla: colonia -> punto, cita (salida - 10 min), recorrido.
_CASOS_PUNTO = [
    ("Pueblo Nuevo", "Pueblo Nuevo (carnicería Méndez)", "5:50", 1),
    ("Portal de Santa Rosa", "Pueblo Nuevo (carnicería Méndez)", "5:50", 1),
    ("Prados de Santa Rosa", "Pueblo Nuevo (carnicería Méndez)", "5:50", 1),
    ("Valle Santa Elena", "Valle Santa Elena", "6:30", 1),
    ("Privadas de Santa Clara", "Santa Clara (puente)", "6:40", 1),
    ("Real de Palmas", "Real de Palmas (carnicería GM)", "6:50", 1),
    ("Real San Pedro", "Real San Pedro", "7:05", 1),
    ("Villas de Alcalá", "Villas de Alcalá (Seven)", "7:15", 1),
    ("Paseo del Roble", "Paseo del Roble (Casas ARA, Bodega Aurrera)", "7:15", 1),
    ("Villas del Carrizal", "Real del Sol (OXXO Real del Sol, Calle Océano 502)", "7:25", 1),
    ("Real del Sol", "Real del Sol (OXXO Real del Sol, Calle Océano 502)", "7:25", 1),
    ("Ciénega Centro", "Ciénega Centro (Coppel)", "7:30", 1),
    ("Bella Vista", "Bella Vista (Oxxo)", "7:40", 1),
    ("Los Ruiseñores", "Ruiseñor", "7:45", 1),
    ("Los Pilares", "Pilares", "8:05", 1),
    ("Valle del Norte", "Valle del Norte (2do Oxxo)", "8:50", 2),
    ("Bosques de los Nogales", "Bosques de los Nogales (Bodega Aurrera, rotonda)", "9:00", 2),
    ("Buena Vista", "Jaral (7-Eleven, calle El Jaral)", "9:20", 2),
    ("El Jaral", "Jaral (7-Eleven, calle El Jaral)", "9:20", 2),
    ("Huertas de San Mario", "Villas del Arco (guardería, costado de bodega)", "9:30", 2),
    ("Villas del Arco", "Villas del Arco (guardería, costado de bodega)", "9:30", 2),
]
for _colonia, _punto, _cita, _rec in _CASOS_PUNTO:
    _sug = suggest_cedis_point(_colonia)
    check(
        f"sugerencia {_colonia} -> {_punto}",
        _sug is not None
        and _sug["punto"] == _punto
        and _sug["cita"] == _cita
        and _sug["recorrido"] == _rec,
    )

# Colonias que nunca se auto-mapean: se derivan a Santiago.
for _ambigua in [
    "San Isidro",
    "Santa Rosa",
    "Carrizalejo",
    "Villas de Carrizalejo",
    "Colonia Inventada",
    "",
]:
    check(
        f"sin sugerencia para '{_ambigua}'",
        suggest_cedis_point(_ambigua) is None,
    )

# --- Nota de ruta diaria cercana y aviso de punto lejano ---
_sug_felix = suggest_cedis_point("Félix U. Gómez")
check(
    "Félix U. Gómez sugiere Pueblo Nuevo 5:50",
    _sug_felix is not None
    and _sug_felix["punto"] == "Pueblo Nuevo (carnicería Méndez)"
    and _sug_felix["cita"] == "5:50",
)
check(
    "Félix U. Gómez trae nota de ruta 6:43",
    _sug_felix is not None
    and _sug_felix["nota_transporte"] is not None
    and "6:43" in _sug_felix["nota_transporte"],
)
check(
    "Félix U. Gómez marca punto lejano 16 km",
    _sug_felix is not None
    and _sug_felix["lejos"] is True
    and _sug_felix["distancia_km"] == 16,
)
check(
    "texto Félix trae aviso de lejos y ruta",
    _sug_felix is not None
    and "lejos" in texto_sugerencia(_sug_felix)
    and "16 km" in texto_sugerencia(_sug_felix)
    and "6:43" in texto_sugerencia(_sug_felix),
)
for _col in ["Portal de Santa Rosa", "Prados de Santa Rosa"]:
    _sug_pr = suggest_cedis_point(_col)
    check(
        f"{_col} trae nota Guadalupe–Apodaca",
        _sug_pr is not None
        and _sug_pr["nota_transporte"] is not None
        and "Guadalupe–Apodaca" in _sug_pr["nota_transporte"]
        and "7:16" in _sug_pr["nota_transporte"]
        and "7:39" in _sug_pr["nota_transporte"],
    )
    check(
        f"{_col} no marca punto lejano",
        _sug_pr is not None and _sug_pr["lejos"] is False,
    )
_sug_arco = suggest_cedis_point("Villas del Arco")
check(
    "Villas del Arco sin nota de ruta",
    _sug_arco is not None and _sug_arco["nota_transporte"] is None,
)
check(
    "Villas del Arco sin aviso de lejos",
    _sug_arco is not None and _sug_arco["lejos"] is False,
)
check(
    "texto sugerencia trae punto, cita y recorrido",
    _sug_arco is not None
    and "Villas del Arco (guardería, costado de bodega)" in texto_sugerencia(_sug_arco)
    and "9:30" in texto_sugerencia(_sug_arco)
    and "Recorrido 2" in texto_sugerencia(_sug_arco),
)

# La base de conocimiento de la IA sigue sin puntos ni rutas.
from texts import GUIDE_KNOWLEDGE  # noqa: E402

check("guía trae 9 empresas", "9 empresas" in GUIDE_KNOWLEDGE)
check("guía PCN/PIASA inactivas", "ya no son activas" in GUIDE_KNOWLEDGE)

# --- Rutas de las 9 empresas (routes.py) ---
# Respuestas deterministas para el Q&A, con datos verificados del croquis.
# La IA no las genera: qa_text las contesta antes de llamar a la IA.
from routes import (  # noqa: E402
    TEXTO_SIN_EMPRESA,
    detectar_empresa,
    es_pregunta_ruta,
    texto_ruta,
    tiene_dato_ruta,
)

check("detectar CEDIS", detectar_empresa("¿Tenemos ruta en Apodaca para CEDIS?") == "CEDIS")
check("detectar NIDEC", detectar_empresa("¿hay ruta en Tréboles para NIDEC?") == "NIDEC")
check("detectar Lenovo", detectar_empresa("¿hay ruta en Juárez para Lenovo?") == "LENOVO")
check("detectar Panduit", detectar_empresa("¿hay ruta en Cantoral para Panduit?") == "PANDUIT")
check("PCN inactiva no detecta", detectar_empresa("¿hay ruta en Juárez para PCN?") is None)
check("sin empresa -> None", detectar_empresa("¿hay ruta en Apodaca?") is None)
check("dos empresas -> None", detectar_empresa("¿hay ruta en CEDIS y NIDEC?") is None)
# "Soriana" es la planta de CEDIS, pero también parte de paradas de PCN
# ("Soriana Sendero"): solo cuenta como CEDIS si no hay otra empresa.
check("soriana sola -> CEDIS", detectar_empresa("¿hay ruta en Soriana?") == "CEDIS")
check("Soriana Sendero -> CEDIS", detectar_empresa("¿la ruta Soriana Sendero sirve?") == "CEDIS")
check(
    "soriana + dos empresas -> None",
    detectar_empresa("¿ruta Soriana para NIDEC o CEDIS?") is None,
)

check("es ruta: tenemos ruta", es_pregunta_ruta("¿Tenemos ruta en Apodaca para CEDIS?"))
check("es ruta: por dónde pasa el camión", es_pregunta_ruta("¿por dónde pasa el camión de CEDIS?"))
check("es ruta: cómo llego", es_pregunta_ruta("¿cómo llego al CEDIS?"))
check("no es ruta: cuánto pagan", not es_pregunta_ruta("¿cuánto pagan en CEDIS?"))
check("no es ruta: transporte a secas", not es_pregunta_ruta("¿hay transporte en CEDIS?"))
check("no es ruta: apoyo transporte NIDEC", not es_pregunta_ruta("¿cuánto es el apoyo de transporte en NIDEC?"))

_r = texto_ruta("CEDIS", "¿Tenemos ruta en Apodaca para CEDIS?")
check("CEDIS Apodaca trae parada y hora", "7:30" in _r)
check("CEDIS Apodaca trae punto Pueblo Nuevo 5:50", "Pueblo Nuevo" in _r and "5:50" in _r)
check("CEDIS Apodaca trae estar 10 min antes", "10 minutos antes" in _r)
_r = texto_ruta("CEDIS", "¿Hay ruta en Félix U. Gómez para CEDIS?")
check("CEDIS Félix trae 6:43", "6:43" in _r)
check("CEDIS Félix trae punto y aviso de lejos", "Pueblo Nuevo" in _r and "lejos" in _r and "16 km" in _r)
_r = texto_ruta("CEDIS", "¿Hay ruta en Prados de Santa Rosa para CEDIS?")
check("CEDIS Prados trae Guadalupe–Apodaca", "Guadalupe–Apodaca" in _r and "7:16" in _r)
check("CEDIS Prados trae punto Pueblo Nuevo", "Pueblo Nuevo" in _r and "5:50" in _r)
_r = texto_ruta("CEDIS", "¿Hay ruta en Pesquería para CEDIS?")
check("CEDIS Pesquería sin ruta pero con punto", "no hay ruta" in _r.lower() and "Pueblo Nuevo" in _r)
_r = texto_ruta("CEDIS", "¿Hay ruta en Colonia Inventada para CEDIS?")
check("CEDIS colonia inventada deriva sin inventar", "se confirman con Santiago" in _r and "Pueblo Nuevo" not in _r)
_r = texto_ruta("CEDIS", "¿Hay ruta en San Isidro para CEDIS?")
check("CEDIS San Isidro ambiguo deriva", "se confirman con Santiago" in _r)
_r = texto_ruta("CEDIS", "¿Hay ruta en Santa Rosa para CEDIS?")
check("CEDIS Santa Rosa ambiguo deriva", "se confirman con Santiago" in _r)
_r = texto_ruta("CEDIS", "¿Hay ruta en Villas del Arco para CEDIS?")
check("CEDIS Villas del Arco trae punto 9:30", "Villas del Arco" in _r and "9:30" in _r)

_r = texto_ruta("NIDEC", "¿Hay ruta en Tréboles para NIDEC?")
check("NIDEC Tréboles trae paradas", "Tréboles" in _r and "Lomas de San Martín" in _r)
check("NIDEC Tréboles trae hora de día verificada", "5:51" in _r)
check("NIDEC Tréboles no usa hora de tarde fuera de secuencia", "17:49" not in _r)
check("NIDEC Tréboles deriva la tarde", "se confirman con Santiago" in _r)
check("NIDEC Tréboles trae punto AutoZone", "AutoZone" in _r and "9:00" in _r)
_r = texto_ruta("NIDEC", "¿Hay ruta en Santa Elena para NIDEC?")
check("NIDEC Santa Elena trae horas", "5:40" in _r and "6:40" in _r)
_r = texto_ruta("NIDEC", "¿Hay ruta en Pesquería para NIDEC?")
check("NIDEC Pesquería deriva sin inventar", "pregúntale a Santiago" in _r and "5:" not in _r)

_r = texto_ruta("LENOVO", "¿Hay ruta en Mirador de San Antonio para Lenovo?")
check("Lenovo Mirador recorrido Roberto 5:55", "Roberto" in _r and "5:55" in _r)
_r = texto_ruta("PANDUIT", "¿Hay ruta en Villas Regina para Panduit?")
check("Panduit Villas Regina", "Villas Regina" in _r and "HR Connect" in _r)
_r = texto_ruta("DALTILE", "¿Hay ruta en San Pedro para DALTILE?")
check("DALTILE sin transporte", "NO tiene transporte" in _r)
_r = texto_ruta("ASPEN", "¿Hay ruta en Cantoral para ASPEN?")
check("ASPEN Cantoral", "Cantoral" in _r)
_r = texto_ruta(None, "¿Hay ruta en Juárez para PCN?")
check("PCN inactiva avisa", "ya no son empresas activas" in _r)

check("sin empresa pide empresa", "¿Para qué empresa es la ruta?" in TEXTO_SIN_EMPRESA)
check("tiene dato CEDIS Apodaca", tiene_dato_ruta("CEDIS", "¿hay ruta en Apodaca para CEDIS?"))
check("tiene dato Lenovo Mirador", tiene_dato_ruta("LENOVO", "¿hay ruta en Mirador de San Antonio para Lenovo?"))
check("sin dato: cuánto pagan NIDEC", not tiene_dato_ruta("NIDEC", "¿cuánto pagan en NIDEC?"))
check("sin dato: colonia inventada CEDIS", not tiene_dato_ruta("CEDIS", "¿hay ruta en Colonia Inventada para CEDIS?"))

# --- Memoria: dinero, avance, borrador (memory.py) ---
import datetime as _dt  # noqa: E402
from memory import (  # noqa: E402
    count_draft_fields,
    draft_summary,
    es_pregunta_avance,
    estimate_money,
    ficha_fecha_cdmx,
    next_missing_field,
    pcn_tier_rate,
    texto_avance,
    texto_dinero,
    texto_resumen,
    week_start,
)

check("PCN inactiva sin tarifa", pcn_tier_rate(3) == 0)

check(
    "semana de martes 1 dic abre sábado 28 nov",
    week_start(_dt.date(2026, 12, 1)) == _dt.date(2026, 11, 28),
)
check(
    "semana de sábado es ese sábado",
    week_start(_dt.date(2026, 11, 28)) == _dt.date(2026, 11, 28),
)
check(
    "semana de domingo 29 nov abre 28 nov",
    week_start(_dt.date(2026, 11, 29)) == _dt.date(2026, 11, 28),
)
check(
    "semana de viernes 4 dic abre 28 nov",
    week_start(_dt.date(2026, 12, 4)) == _dt.date(2026, 11, 28),
)
check(
    "semana de sábado 5 dic abre 5 dic",
    week_start(_dt.date(2026, 12, 5)) == _dt.date(2026, 12, 5),
)


def _ficha(empresa, enviado_en="2026-12-01T10:00:00"):
    return {"empresa": empresa, "enviado_en": enviado_en}


_est = estimate_money([_ficha("CEDIS Salinas"), _ficha("CEDIS Salinas")])
check(
    "2 CEDIS = $1,000",
    _est["total"] == 1000
    and _est["by_company"]["CEDIS Salinas"]["amount"] == 1000,
)
_est = estimate_money([_ficha("NIDEC")])
check("1 NIDEC = $900", _est["total"] == 900)
_est = estimate_money([_ficha("Brembo Caliper"), _ficha("Indalum"), _ficha("DALTILE")])
check("Brembo+Indalum+DALTILE = $2,950", _est["total"] == 2950)
_est = estimate_money([])
check("sin fichas = $0", _est["total"] == 0)
_est = estimate_money([_ficha("CEDIS Salinas"), _ficha("NIDEC"), _ficha("Lenovo")])
check("mixto suma por empresa", _est["total"] == 500 + 900 + 500)
# Semana PCN en fecha CDMX, no UTC: una ficha mandada viernes 18:30 CDMX
# (sábado 00:30 UTC) es de la semana que abrió el sábado anterior.

_dinero_2cedis = texto_dinero([_ficha("CEDIS Salinas"), _ficha("CEDIS Salinas")])
check(
    "texto dinero 2 CEDIS trae $1,000 y estimado",
    "$1,000" in _dinero_2cedis and "Estimado" in _dinero_2cedis,
)
check("texto dinero sin fichas avisa", "Todavía no tienes fichas" in texto_dinero([]))
check(
    "texto avance paso 6 de 12",
    "paso 6 de 12" in texto_avance("Mari", 5, False, []),
)
check(
    "texto avance completa",
    "completa" in texto_avance("Mari", 12, True, []),
)
check(
    "texto avance sin empezar",
    "todavía no empiezas" in texto_avance("Mari", 0, False, []),
)
check(
    "texto avance con fichas trae estimado",
    "Estimado" in texto_avance("Mari", 12, True, [_ficha("CEDIS Salinas")]),
)
check(
    "texto avance sin fichas dice ninguna",
    "ninguna todavía" in texto_avance("Mari", 0, False, []),
)
check(
    "texto avance paso fuera de rango no dice 13 de 12",
    "paso 12 de 12" in texto_avance("Mari", 99, False, [])
    and "13 de 12" not in texto_avance("Mari", 99, False, []),
)

check("pregunta cuánto llevo ganado", es_pregunta_avance("¿Cuánto llevo ganado?"))
check("pregunta cuántas fichas llevo", es_pregunta_avance("¿Cuántas fichas llevo?"))
check("pregunta mis fichas", es_pregunta_avance("mis fichas"))
check("pregunta mi avance", es_pregunta_avance("¿cómo va mi avance?"))
check(
    "pregunta cuánto pagan no es avance",
    not es_pregunta_avance("¿Cuánto pagan en CEDIS?"),
)
check(
    "pregunta ruta no es avance",
    not es_pregunta_avance("¿Hay ruta en Apodaca para CEDIS?"),
)

check("borrador vacío pide nombre", next_missing_field({}) == "nombre")
check(
    "borrador nombre+edad pide teléfono",
    next_missing_field({"nombre": "Ana", "edad": "20"}) == "telefono",
)
check(
    "borrador completo no pide nada",
    next_missing_field({
        "nombre": "Ana", "edad": "20", "telefono": "8112345678",
        "colonia": "X", "empresa": "NIDEC", "puesto": "Ayudante General",
        "fecha": "02/12", "punto": "AutoZone del centro de Apodaca",
        "hora": "9:00 a. m.", "lider": "Nidia",
    }) is None,
)
check(
    "borrador sin punto/hora pide punto_hora",
    next_missing_field({
        "nombre": "Ana", "edad": "20", "telefono": "8112345678",
        "colonia": "X", "empresa": "NIDEC", "puesto": "Ayudante General",
        "fecha": "02/12",
    }) == "punto_hora",
)
check(
    "borrador con punto sin hora pide punto_hora",
    next_missing_field({
        "nombre": "Ana", "edad": "20", "telefono": "8112345678",
        "colonia": "X", "empresa": "NIDEC", "puesto": "Ayudante General",
        "fecha": "02/12", "punto": "AutoZone del centro de Apodaca",
    }) == "punto_hora",
)
check(
    "resumen borrador lista datos dados",
    "nombre del candidato (Ana)" in draft_summary({"nombre": "Ana", "edad": "20"})
    and "edad (20)" in draft_summary({"nombre": "Ana", "edad": "20"}),
)

# --- Resumen para Santiago (texto_resumen) ---
check(
    "fecha ficha 02:00 UTC es 30 nov en CDMX",
    ficha_fecha_cdmx({"enviado_en": "2026-12-01T02:00:00"})
    == _dt.date(2026, 11, 30),
)
check(
    "fecha ficha 15:00 UTC es 1 dic en CDMX",
    ficha_fecha_cdmx({"enviado_en": "2026-12-01T15:00:00"})
    == _dt.date(2026, 12, 1),
)
check(
    "fecha ficha con zona se convierte igual",
    ficha_fecha_cdmx({"enviado_en": "2026-12-01T15:00:00+00:00"})
    == _dt.date(2026, 12, 1),
)
check(
    "fecha ficha inválida es None",
    ficha_fecha_cdmx({"enviado_en": "basura"}) is None
    and ficha_fecha_cdmx({}) is None,
)
check(
    "borrador con nombre+edad lleva 2 de 10",
    count_draft_fields({"nombre": "Ana", "edad": "20"}) == 2,
)
check("borrador vacío lleva 0", count_draft_fields({}) == 0)

_HOY = _dt.date(2026, 12, 1)  # martes; semana sáb 28 nov – vie 4 dic
_RES_FICHAS = [
    {
        "telegram_id": 111, "nombre": "Jesús Emmanuel Medina Rodríguez",
        "empresa": "CEDIS Salinas", "puesto": "Picker",
        "hora": "6:40 a. m.", "punto": "Santa Clara (puente)",
        "reclutador": "Maribel Guerrero Reyes",
        "enviado_en": "2026-12-01T15:00:00",
    },
    {
        "telegram_id": 111, "nombre": "Ana López García",
        "empresa": "NIDEC", "puesto": "Ayudante General",
        "hora": "10:00 a. m.", "punto": "AutoZone del centro de Apodaca",
        "reclutador": "Maribel Guerrero Reyes",
        "enviado_en": "2026-12-01T16:30:00",
    },
    {
        # Semana anterior: no es de hoy ni de esta semana.
        "telegram_id": 111, "nombre": "Candidata Vieja",
        "empresa": "CEDIS Salinas", "puesto": "Picker",
        "hora": "6:40 a. m.", "punto": "Santa Clara (puente)",
        "reclutador": "Maribel Guerrero Reyes",
        "enviado_en": "2026-11-20T15:00:00",
    },
]
_RES_RECS = {
    "111": {"nombre": "Maribel Guerrero Reyes", "training_step": 5},
    "222": {
        "nombre": "Yuvitza Valenzuela", "training_step": 12,
        "capacitacion": "completa", "capacitacion_en": "2026-12-01",
    },
    "333": {"nombre": "Sharon", "training_step": 0},
}
_RES_DRAFTS = {
    "333": {"nombre": "Rosa Díaz Méndez", "edad": "22",
            "telefono": "8112345678"},
}
_res = texto_resumen(_RES_FICHAS, _RES_RECS, {}, _RES_DRAFTS, _HOY)
check(
    "resumen trae fecha en español",
    "martes 1 de diciembre" in _res,
)
check(
    "resumen trae a la reclutadora y sus 2 fichas de hoy",
    "Maribel" in _res
    and "Jesús Emmanuel Medina Rodríguez" in _res
    and "Ana López García" in _res
    and "CEDIS Salinas" in _res
    and "NIDEC" in _res,
)
check(
    "resumen no trae la ficha de la semana pasada",
    "Candidata Vieja" not in _res,
)
check(
    "resumen trae capacitación terminada hoy",
    "Yuvitza" in _res and "terminó la capacitación hoy" in _res,
)
check(
    "resumen trae paso 6 de 12 a medias",
    "Maribel" in _res and "paso 6 de 12" in _res,
)
check(
    "resumen trae ficha a medias con 3 de 10",
    "Rosa Díaz Méndez" in _res and "3 de 10" in _res,
)
check(
    "resumen trae estimado $1,400 (CEDIS $500 + NIDEC $900)",
    "$1,400" in _res and "estimado" in _res,
)
check(
    "resumen día vacío dice no hubo movimiento",
    "no hubo movimiento"
    in texto_resumen([], {}, {}, {}, _HOY),
)
_res_ayer = texto_resumen(
    [],
    {"222": {
        "nombre": "Yuvitza Valenzuela", "training_step": 12,
        "capacitacion": "completa", "capacitacion_en": "2026-11-30",
    }},
    {}, {}, _HOY,
)
check(
    "resumen no dice paso 13 de 12 de quien terminó ayer",
    "13 de 12" not in _res_ayer and "Yuvitza" not in _res_ayer,
)
check(
    "resumen paso fuera de rango a medias se limita a 12",
    "paso 12 de 12"
    in texto_resumen(
        [], {"444": {"nombre": "Loco", "training_step": 99}}, {}, {}, _HOY
    ),
)

# --- Backend: JSON local por defecto + Supabase simulado + respaldo ---
import tempfile  # noqa: E402

import config as _config  # noqa: E402
import store as _store  # noqa: E402

for _var in ("SUPABASE_URL", "SUPABASE_SERVICE_KEY"):
    os.environ.pop(_var, None)
_store.reset_backend()
check(
    "sin variables de Supabase usa JSON local",
    isinstance(_store.get_backend(), _store.LocalBackend),
)
check(
    "supabase_config vacío sin variables",
    _config.supabase_config() == ("", ""),
)

_TMP = tempfile.mkdtemp(prefix="bot-test-store-")
_config.DATA_DIR = _TMP
_config.REGISTERED_FILE = os.path.join(_TMP, "registered.json")
_config.RECRUITERS_FILE = os.path.join(_TMP, "recruiters.json")
_config.FICHAS_FILE = os.path.join(_TMP, "fichas.json")
_config.DRAFTS_FILE = os.path.join(_TMP, "drafts.json")
_config.META_FILE = os.path.join(_TMP, "meta.json")
_store.reset_backend()
_store.save_collection("registered", {"111": {"nombre": "Mari"}})
check(
    "JSON local guarda y carga registered",
    _store.load_collection("registered") == {"111": {"nombre": "Mari"}},
)
_store.save_draft(111, {"nombre": "Ana", "edad": "20"})
check(
    "JSON local guarda borrador",
    _store.load_draft(111) == {"nombre": "Ana", "edad": "20"},
)
_store.clear_draft(111)
check("JSON local borra borrador", _store.load_draft(111) == {})
_store.set_training_step(111, 5)
check(
    "JSON local guarda paso de capacitación",
    _store.get_training_step(111) == 5,
)
_store.set_training_step(111, 99)
check(
    "paso de capacitación fuera de rango se limita a 12",
    _store.get_training_step(111) == 12,
)
_store.set_training_step(111, -3)
check(
    "paso de capacitación negativo se limita a 0",
    _store.get_training_step(111) == 0,
)
check("meta vacía es None", _store.get_meta("resumen_enviado") is None)
_store.set_meta("resumen_enviado", "2026-12-01")
check(
    "JSON local guarda y carga meta",
    _store.get_meta("resumen_enviado") == "2026-12-01",
)

import httpx as _httpx  # noqa: E402

_calls = []


def _mock_supabase(request):
    _calls.append((request.method, str(request.url), request.content))
    path = request.url.path
    if request.method == "GET" and path == "/rest/v1/registered":
        return _httpx.Response(200, json=[{
            "user_id": "111", "nombre": "Mari", "username": "mari_rec",
            "registrado_en": "2026-12-01",
        }])
    if request.method == "GET" and path == "/rest/v1/fichas":
        return _httpx.Response(200, json=[{
            "id": 1, "telegram_id": "111", "empresa": "CEDIS Salinas",
            "nombre": "Ana",
        }])
    if request.method == "GET" and path == "/rest/v1/ficha_drafts":
        return _httpx.Response(200, json=[{
            "telegram_id": "111", "draft": {"nombre": "Ana"},
        }])
    if request.method == "GET" and path == "/rest/v1/meta":
        return _httpx.Response(200, json=[{
            "clave": "resumen_enviado", "valor": "2026-12-01",
        }])
    if request.method in ("POST", "DELETE"):
        return _httpx.Response(200, json=[])
    return _httpx.Response(404, json={})


_sb = _store.SupabaseBackend(
    "https://test.supabase.co", "test-key",
    client=_httpx.Client(transport=_httpx.MockTransport(_mock_supabase)),
)
_sb_default = _store.SupabaseBackend("https://test.supabase.co", "test-key")
check(
    "SupabaseBackend sin cliente no se rompe por el proxy del entorno",
    _sb_default is not None,
)
check(
    "Supabase carga registered como dict",
    _sb.load("registered") == {"111": {
        "nombre": "Mari", "username": "mari_rec",
        "registrado_en": "2026-12-01",
    }},
)
check(
    "Supabase carga fichas sin id",
    _sb.load("fichas") == [{"telegram_id": "111", "empresa": "CEDIS Salinas",
                            "nombre": "Ana"}],
)
check(
    "Supabase carga borradores",
    _sb.load("drafts") == {"111": {"nombre": "Ana"}},
)
check(
    "Supabase carga meta como dict clave->valor",
    _sb.load("meta") == {"resumen_enviado": {"valor": "2026-12-01"}},
)
_calls.clear()
_sb.save("meta", {"resumen_enviado": {"valor": "2026-12-01"}})
check(
    "Supabase guarda meta con upsert",
    any(m == "POST" and "/rest/v1/meta" in u for m, u, _c in _calls),
)
_calls.clear()
_sb.save("drafts", {"111": {"nombre": "Ana", "edad": "20"}})
check(
    "Supabase guarda borrador con upsert",
    any(m == "POST" and "/rest/v1/ficha_drafts" in u for m, u, _c in _calls),
)
check(
    "Supabase borra borradores viejos antes de guardar el nuevo",
    [m for m, u, _c in _calls if "/rest/v1/ficha_drafts" in u]
    == ["DELETE", "POST"],
)
_calls.clear()
_sb.save("fichas", [{"telegram_id": "111", "empresa": "PCN"}])
check(
    "Supabase guarda fichas borrando e insertando",
    any(m == "DELETE" and "/rest/v1/fichas" in u for m, u, _c in _calls)
    and any(m == "POST" and "/rest/v1/fichas" in u for m, u, _c in _calls),
)


class _FailingBackend:
    def load(self, name):
        raise _httpx.ConnectError(
            "sin red", request=_httpx.Request("GET", "https://x")
        )

    def save(self, name, data):
        raise _httpx.ConnectError(
            "sin red", request=_httpx.Request("GET", "https://x")
        )


_store.save_collection(
    "fichas", [{"empresa": "PCN"}], backend=_store.LocalBackend()
)
check(
    "respaldo: si Supabase falla, carga del JSON local",
    _store.load_collection("fichas", [], backend=_FailingBackend())
    == [{"empresa": "PCN"}],
)


def _mock_supabase_paginado(request):
    if request.method == "GET" and request.url.path == "/rest/v1/fichas":
        _offset = int(request.url.params.get("offset", 0))
        if _offset == 0:
            return _httpx.Response(200, json=[{"id": i} for i in range(1000)])
        if _offset == 1000:
            return _httpx.Response(
                200, json=[{"id": 1000 + i} for i in range(500)]
            )
        return _httpx.Response(200, json=[])
    return _httpx.Response(404, json={})


_sb_pag = _store.SupabaseBackend(
    "https://test.supabase.co", "test-key",
    client=_httpx.Client(
        transport=_httpx.MockTransport(_mock_supabase_paginado)
    ),
)
check(
    "Supabase pagina más de 1000 filas",
    len(_sb_pag.load("fichas")) == 1500,
)


def _mock_supabase_vacio(request):
    # Simula el modo en que falla una llave anon con RLS: lectura
    # vacía (200) y escritura rechazada... aquí la escritura se acepta
    # para probar el espejo; el 403 de escritura se prueba en vivo.
    if request.method == "GET":
        return _httpx.Response(200, json=[])
    if request.method in ("POST", "DELETE"):
        return _httpx.Response(200, json=[])
    return _httpx.Response(404, json={})


_sb_vacio = _store.SupabaseBackend(
    "https://test.supabase.co", "test-key",
    client=_httpx.Client(
        transport=_httpx.MockTransport(_mock_supabase_vacio)
    ),
)
_store._BACKEND = _sb_vacio
_store.save_collection("registered", {"222": {"nombre": "Yuvitza"}})
check(
    "Supabase activo espeja el guardado en JSON local",
    _store.load_collection("registered", backend=_store.LocalBackend())
    == {"222": {"nombre": "Yuvitza"}},
)
check(
    "lectura vacía de Supabase con local lleno usa el local",
    _store.load_collection("registered") == {"222": {"nombre": "Yuvitza"}},
)
_store.reset_backend()

import threading as _threading  # noqa: E402


def _guardar_borrador(i):
    _store.save_draft(700 + i, {"nombre": f"C{i}"})


_hilos = [
    _threading.Thread(target=_guardar_borrador, args=(i,)) for i in range(20)
]
for _h in _hilos:
    _h.start()
for _h in _hilos:
    _h.join()
_borradores = _store.load_collection("drafts", {})
check(
    "borradores concurrentes no se pierden",
    all(str(700 + i) in _borradores for i in range(20)),
)

# routes.py y bot.py (archivos nuevos/cambiados) sin lo prohibido.
for _f in ["routes.py", "bot.py", "memory.py", "store.py", "handlers.py",
           "config.py"]:
    with open(os.path.join(BASE, _f), encoding="utf-8") as _fh:
        _src = _fh.read()
    check(f"{_f} sin orlando", "orlando" not in _src.lower())
    check(f"{_f} sin 1500", "1500" not in _src and "$1,500" not in _src)

with open(os.path.join(BASE, "supabase_schema.sql"), encoding="utf-8") as _fh:
    _sql = _fh.read()
check("supabase_schema.sql sin orlando", "orlando" not in _sql.lower())
check("supabase_schema.sql sin 1500", "1500" not in _sql and "$1,500" not in _sql)
check(
    "supabase_schema.sql trae 4 tablas",
    all(
        t in _sql
        for t in [
            "create table if not exists registered",
            "create table if not exists recruiters",
            "create table if not exists fichas",
            "create table if not exists ficha_drafts",
        ]
    ),
)
check(
    "supabase_schema.sql trae tabla meta",
    "create table if not exists meta" in _sql,
)
check(
    "supabase_schema.sql trae training_step",
    "training_step" in _sql,
)

# --- Regresiones bug hunt 2026-12-09 ---
check("edad -25 inválida", not valid_edad("-25"))
check("edad 1a8 inválida", not valid_edad("1a8"))
check("teléfono 13 dígitos cualquiera inválido", not valid_telefono("1234567890123"))
check("teléfono +52 1 válido", valid_telefono("+52 1 81 1234 5678"))
check("hora pm válida", normalizar_hora("6:30 pm") == "6:30 p. m.")
check("nombre inicial inválido", not valid_nombre("Juan P"))
from validation import format_ficha as _ff
check("ficha Panduit formato Lenovo/Connect.hr sin líder Nidia",
      "Connect.hr" in _ff({"empresa": "Panduit"}) and "NIDIA" not in _ff({"empresa": "Panduit"}))
check("ficha Brembo sin líder inventado", "LIDER" not in _ff({"empresa": "Brembo Caliper"}))
check("ficha CEDIS con líder Nidia", "NIDIA RAMÍREZ" in _ff({"empresa": "CEDIS Salinas"}))
check("ficha NIDEC trae campos largos", "Papelería completa" in _ff({"empresa": "NIDEC"}))
from companies import recomendar as _rec, puesto_sugerido as _ps
check("12h solo NIDEC/Indalum", [c for c, _ in _rec(30, 2, "12h", "Apodaca", sexo="hombre")] == ["NIDEC", "INDALUM"])
check("rotativo excluye Lenovo", "LENOVO" not in [c for c, _ in _rec(30, 2, "rotativo", "Apodaca")])
check("fijo Valle del Roble con ruta da Lenovo", [c for c, _ in _rec(30, 1, "fijo", "Valle del Roble", requiere_ruta=True)] == ["LENOVO"])
check("Panduit rotativo puesto Planta 3", _ps("PANDUIT", "ensamble", "rotativo") == "Ayudante General Planta 3")
import routes as _routes
check("alcohol no detecta ALCO", _routes.detectar_empresa("ruta alcohol en Apodaca") is None)
check("Soriana Transportes no es CEDIS", _routes.detectar_empresa("ruta Soriana Transportes") is None)
check("ASPEN Santa Catarina sin ruta inventada", "No tengo ruta verificada" in _routes.texto_ruta("ASPEN", "ruta ASPEN en Santa Catarina"))
check("ALCO rutas verificadas", "Salinas Alternativa" in _routes.texto_ruta("ALCO", "ruta ALCO en Ciénega"))

# --- Mejoras 2026-12-09: persistencia PTB + diagnóstico Supabase + guía ---
import asyncio as _asyncio, base64 as _b64, json as _json
from persistence import StorePersistence as _SP
async def _persist_roundtrip():
    _p1 = _SP()
    await _p1.update_user_data(444, {"ficha": {"nombre": "Ana"}, "qa_last": 1.5})
    await _p1.update_conversation("ficha", (444, 444), 6)
    await _p1.update_conversation("ofrezco", (444, 444), 19)
    _p2 = _SP()  # simula reinicio de Render
    return (await _p2.get_user_data(), await _p2.get_conversations("ficha"),
            await _p2.get_conversations("ofrezco"))
_ud, _cf, _co = _asyncio.run(_persist_roundtrip())
check("persistencia PTB sobrevive reinicio (user_data)",
      _ud.get(444, {}).get("ficha", {}).get("nombre") == "Ana")
check("persistencia PTB sobrevive reinicio (conversaciones)",
      _cf.get((444, 444)) == 6 and _co.get((444, 444)) == 19)
def _jwt(role):
    _h = _b64.urlsafe_b64encode(b'{"alg":"HS256"}').decode().rstrip("=")
    _pl = _b64.urlsafe_b64encode(_json.dumps({"role": role}).encode()).decode().rstrip("=")
    return f"{_h}.{_pl}.firma"
check("diagnóstico detecta service_role sin exponer clave",
      _store.supabase_key_role(_jwt("service_role")) == "service_role")
check("diagnóstico detecta anon",
      _store.supabase_key_role(_jwt("anon")) == "anon")
_diag = _store.supabase_diagnostic()
check("diagnóstico sin configurar es seguro",
      _diag["configured"] is False and "SUPABASE" in _diag["detail"])
from texts import GUIA_NUEVO_TEXT as _guia
check("guía nuevo paso a paso completa",
      all(t in _guia for t in ("¿Qué empresa le ofrezco?", "Qué decirle",
          "Qué NO prometer", "Checklist antes de la cita", "día 2")))

print()
if FAILURES:
    print(f"{len(FAILURES)} FALLAS: {FAILURES}")
    sys.exit(1)
print("Todos los tests pasaron.")
