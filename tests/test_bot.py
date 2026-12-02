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
check("edad 71 inválida", not valid_edad("71"))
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
check("hora 13:00 inválida", normalizar_hora("13:00") is None)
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
        "empresa": "PCN",
        "puesto": "Ayudante General",
        "reclutador": "Maribel Guerrero Reyes",
        "lider": "Nidia",
    }
)
check("ficha trae fecha", "Fecha: 02/12" in ficha)
check("ficha trae nombre", "Jesús Emmanuel Medina Rodríguez" in ficha)
check("ficha trae edad", "Edad: 20" in ficha)
check("ficha trae teléfono", "Teléfono: 8116977931" in ficha)
check("ficha trae punto", "AutoZone del centro de Apodaca" in ficha)
check("ficha trae reclutador", "Reclutador: Maribel Guerrero Reyes" in ficha)
check("ficha trae líder", "Líder: Nidia" in ficha)
check("ficha sin líder muestra guion", "Líder: —" in format_ficha({"lider": ""}))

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
check(
    "sin cifra $1,500 (recibe Santiago) en textos del bot",
    "$1,500" not in blob and "1500" not in blob,
)
check("capacitación trae PCN $540", "$540" in blob)
check("capacitación trae PCN $840", "$840" in blob)
check("capacitación trae NIDEC $900 reclutador", "$900 por candidato" in blob)
check("capacitación trae CEDIS $500", "$500 fijo por candidato" in blob)
check("capacitación trae bono $1,200", "$1,200" in blob)
check("experiencia NIDEC marcada sin confirmar", "SIN CONFIRMAR" in blob)
check("punto AutoZone presente", "AutoZone del centro de Apodaca" in blob)
check("sin MASTERBOT para candidatos", "MASTERBOT" not in blob)
check(
    "sin nombres de rutas/puntos en textos visibles",
    not any(p in blob for p in FORBIDDEN_PLACES),
)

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
check("paso 12 trae PCN $540", "$540" in TRAINING_STEPS[11]["text"])
check("paso 12 trae CEDIS $500", "$500" in TRAINING_STEPS[11]["text"])
check("paso 12 trae PIASA $500", "PIASA: $500" in TRAINING_STEPS[11]["text"])
check(
    "paso 1 aclara que el bot no publica",
    "no publico" in TRAINING_STEPS[0]["text"].lower(),
)

# --- Páginas por empresa: prestaciones, horarios, nómina ---
check(
    "4 páginas de empresa",
    set(COMPANY_PAGES) == {"PCN", "NIDEC", "CEDIS", "PIASA"},
)
check(
    "PCN trae aguinaldo 30 días",
    "Aguinaldo 30 días" in COMPANY_PAGES["PCN"]["text"],
)
check(
    "PCN trae horarios 7:00",
    "7:00 a. m. – 3:00 p. m." in COMPANY_PAGES["PCN"]["text"],
)
check(
    "PCN nómina se confirma con coordinador",
    "se confirma con el coordinador" in COMPANY_PAGES["PCN"]["text"],
)
check("NIDEC trae HSBC", "HSBC" in COMPANY_PAGES["NIDEC"]["text"])
check(
    "NIDEC trae semana desfasada",
    "desfasada" in COMPANY_PAGES["NIDEC"]["text"],
)
check("NIDEC trae $2,673", "$2,673" in COMPANY_PAGES["NIDEC"]["text"])
check("CEDIS trae Santander", "Santander" in COMPANY_PAGES["CEDIS"]["text"])
check("CEDIS trae $472.95", "$472.95" in COMPANY_PAGES["CEDIS"]["text"])
check(
    "CEDIS trae horarios rotativos",
    "6:00 a. m. – 2:30 p. m." in COMPANY_PAGES["CEDIS"]["text"],
)
check("PIASA trae Banamex", "Banamex" in COMPANY_PAGES["PIASA"]["text"])
check(
    "PIASA trae semana desfasada",
    "desfasada" in COMPANY_PAGES["PIASA"]["text"],
)
check("PIASA trae $366", "$366" in COMPANY_PAGES["PIASA"]["text"])
for _name, _page in COMPANY_PAGES.items():
    check(
        f"página {_name} sin rutas/puntos",
        not any(p in _page["text"] for p in FORBIDDEN_PLACES),
    )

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

check(
    "base de conocimiento sin rutas/puntos",
    not any(p in GUIDE_KNOWLEDGE for p in FORBIDDEN_PLACES),
)
_piasa = GUIDE_KNOWLEDGE.split(
    "PIASA Kronos (Parque Kronos, Apodaca):", 1
)[1].split("ENTREVISTAS", 1)[0]
check(
    "base de conocimiento: PIASA entrevista en AutoZone lunes-jueves",
    "AutoZone del centro de Apodaca" in _piasa
    and "lunes a jueves 9:00 y 10:00" in _piasa,
)
check(
    "base de conocimiento: PIASA ya no dice que punto y horario se confirman",
    "Punto, horario y documentos de la entrevista: se confirman"
    not in GUIDE_KNOWLEDGE,
)

# --- Rutas de las 4 empresas (routes.py) ---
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
check("detectar PCN", detectar_empresa("¿hay ruta en Juárez para PCN?") == "PCN")
check("detectar PIASA", detectar_empresa("¿hay ruta en Cantoral para PIASA?") == "PIASA")
check("detectar PIASA por Kronos", detectar_empresa("¿hay ruta en Cantoral para Kronos?") == "PIASA")
check("sin empresa -> None", detectar_empresa("¿hay ruta en Apodaca?") is None)
check("dos empresas -> None", detectar_empresa("¿hay ruta en CEDIS y NIDEC?") is None)
# "Soriana" es la planta de CEDIS, pero también parte de paradas de PCN
# ("Soriana Sendero"): solo cuenta como CEDIS si no hay otra empresa.
check("soriana sola -> CEDIS", detectar_empresa("¿hay ruta en Soriana?") == "CEDIS")
check(
    "Soriana Sendero + PCN -> PCN",
    detectar_empresa("¿la ruta Soriana Sendero sirve para PCN?") == "PCN",
)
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

_r = texto_ruta("PCN", "¿Hay ruta en Juárez para PCN?")
check("PCN Juárez trae ruta Juárez–Guadalupe", "Juárez–Guadalupe" in _r)
check("PCN Juárez trae horas 5:00/1:00/8:30", "5:00" in _r and "1:00" in _r and "8:30" in _r)
check("PCN Juárez trae punto AutoZone", "AutoZone" in _r and "9:00" in _r)
_r = texto_ruta("PCN", "¿Hay ruta en Prados de la Cieneguita para PCN?")
check("PCN Prados trae Av. Metroplex 6:10", "Metroplex" in _r and "6:10" in _r)
check("PCN Prados trae 2:15 y 9:45", "2:15" in _r and "9:45" in _r)
_r = texto_ruta("PCN", "¿Hay ruta en El Carmen para PCN?")
check("PCN El Carmen trae Soriana Raúl Salinas 7.6 km", "Soriana Raúl Salinas" in _r and "7.6 km" in _r)
check("PCN El Carmen trae horas 5:30/1:05/8:35", "5:30" in _r and "1:05" in _r and "8:35" in _r)
_r = texto_ruta("PCN", "¿Hay ruta en Lomas de San Martín para PCN?")
check("PCN Lomas no inventa parada cercana", "no hay parada cercana" in _r and "9.3 km" in _r)
check("PCN Lomas no inventa hora de ruta", "5:30" not in _r and "6:10" not in _r)
_r = texto_ruta("PCN", "¿Hay ruta en Zuazua para PCN?")
check("PCN Zuazua trae ruta Zuazua–Pesquería", "Zuazua–Pesquería" in _r)
check("PCN Zuazua trae 7 municipios", "Zuazua" in _r)
_r = texto_ruta("PCN", "¿Hay ruta en Escobedo para PCN?")
check("PCN Escobedo trae Sendero", "Sendero" in _r and "Soriana Raúl Salinas" in _r)
_r = texto_ruta("PCN", "¿Hay ruta en San Nicolás para PCN?")
check("PCN San Nicolás cubre municipio y deriva parada", "San Nicolás" in _r and "se confirman con Santiago" in _r)
_r = texto_ruta("PCN", "¿Hay ruta en Monterrey para PCN?")
check("PCN Monterrey fuera de cobertura", "la ruta se confirma con Santiago" in _r and "Apodaca" in _r)

_r = texto_ruta("PIASA", "¿Hay ruta en Cantoral para PIASA?")
check("PIASA Cantoral trae 4:40", "4:40" in _r)
check("PIASA Cantoral trae llegada a planta 5:45", "5:45" in _r)
_r = texto_ruta("PIASA", "¿Hay ruta en Colinas para PIASA?")
check("PIASA Colinas sin horas en croquis deriva", "Colinas" in _r and "se confirman con Santiago" in _r)
check("PIASA Colinas trae llegada a planta", "5:45" in _r)
_r = texto_ruta("PIASA", "¿Hay ruta en Guadalupe para PIASA?")
check("PIASA Guadalupe trae AutoZone 5:32", "AutoZone" in _r and "5:32" in _r)
_r = texto_ruta("PIASA", "¿Hay ruta en Villa Regina para PIASA?")
check("PIASA Villa Regina no se ofrece sin confirmar", "Villa Regina y Villa Cleopatra" not in _r and "Dime la colonia" in _r)

check("sin empresa pide empresa", "¿Para qué empresa es la ruta?" in TEXTO_SIN_EMPRESA)
check("tiene dato CEDIS Apodaca", tiene_dato_ruta("CEDIS", "¿hay ruta en Apodaca para CEDIS?"))
check("tiene dato PCN Juárez", tiene_dato_ruta("PCN", "¿hay ruta en Juárez para PCN?"))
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

check("PCN 0 fichas no paga", pcn_tier_rate(0) == 0)
check("PCN 1-3 a $540", pcn_tier_rate(1) == 540 and pcn_tier_rate(3) == 540)
check("PCN 4 a $600", pcn_tier_rate(4) == 600)
check("PCN 5-6 a $720", pcn_tier_rate(5) == 720 and pcn_tier_rate(6) == 720)
check("PCN 7+ a $840", pcn_tier_rate(7) == 840 and pcn_tier_rate(10) == 840)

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
_est = estimate_money([_ficha("PIASA"), _ficha("PIASA")])
check("2 PIASA = $1,000", _est["total"] == 1000)
_est = estimate_money([_ficha("PCN"), _ficha("PCN"), _ficha("PCN")])
check("3 PCN misma semana = 3x$540", _est["total"] == 1620)
_est = estimate_money([_ficha("PCN") for _ in range(4)])
check("4 PCN misma semana = 4x$600", _est["total"] == 2400)
_est = estimate_money([_ficha("PCN") for _ in range(7)])
check("7 PCN misma semana = 7x$840", _est["total"] == 5880)
_est = estimate_money(
    [_ficha("PCN", "2026-12-01T10:00:00") for _ in range(3)]
    + [_ficha("PCN", "2026-12-08T10:00:00") for _ in range(4)]
)
check("PCN en 2 semanas: 3x540 + 4x600", _est["total"] == 1620 + 2400)
check("PCN 2 semanas trae 2 semanas", len(_est["pcn_weeks"]) == 2)
_est = estimate_money([])
check("sin fichas = $0", _est["total"] == 0)
_est = estimate_money([_ficha("CEDIS Salinas"), _ficha("NIDEC"), _ficha("PCN")])
check("mixto suma por empresa", _est["total"] == 500 + 900 + 540)
# Semana PCN en fecha CDMX, no UTC: una ficha mandada viernes 18:30 CDMX
# (sábado 00:30 UTC) es de la semana que abrió el sábado anterior.
_est = estimate_money([_ficha("PCN", "2026-12-05T00:30:00+00:00")])
check(
    "PCN viernes 18:30 CDMX cae en semana del 28 nov",
    len(_est["pcn_weeks"]) == 1
    and _est["pcn_weeks"][0]["week"] == "2026-11-28",
)
_est = estimate_money([_ficha("PCN", "2026-12-05T07:30:00+00:00")])
check(
    "PCN sábado 01:30 CDMX cae en semana del 5 dic",
    len(_est["pcn_weeks"]) == 1
    and _est["pcn_weeks"][0]["week"] == "2026-12-05",
)
_est = estimate_money([_ficha("PCN", "2026-12-05T00:30:00")])
check(
    "PCN con fecha sin zona se trata como UTC",
    len(_est["pcn_weeks"]) == 1
    and _est["pcn_weeks"][0]["week"] == "2026-11-28",
)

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
        "colonia": "X", "empresa": "PCN", "puesto": "Ayudante General",
        "fecha": "02/12", "punto": "AutoZone del centro de Apodaca",
        "hora": "9:00 a. m.", "lider": "Nidia",
    }) is None,
)
check(
    "borrador sin punto/hora pide punto_hora",
    next_missing_field({
        "nombre": "Ana", "edad": "20", "telefono": "8112345678",
        "colonia": "X", "empresa": "PCN", "puesto": "Ayudante General",
        "fecha": "02/12",
    }) == "punto_hora",
)
check(
    "borrador con punto sin hora pide punto_hora",
    next_missing_field({
        "nombre": "Ana", "edad": "20", "telefono": "8112345678",
        "colonia": "X", "empresa": "PCN", "puesto": "Ayudante General",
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

print()
if FAILURES:
    print(f"{len(FAILURES)} FALLAS: {FAILURES}")
    sys.exit(1)
print("Todos los tests pasaron.")
