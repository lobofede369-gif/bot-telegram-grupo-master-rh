"""Tests del bot. Se corren sin Telegram ni claves:
    python tests/test_bot.py
Sale con código 0 si todo pasa.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from validation import (  # noqa: E402
    format_ficha,
    valid_ciudad,
    valid_cuenta,
    valid_edad,
    valid_fecha,
    valid_nombre,
    valid_telefono,
)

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
# 3) Las cifras del reclutador sí están: PCN $540/$600/$720/$840, NIDEC $900.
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
check("capacitación trae bono $1,200", "$1,200" in blob)
check("experiencia NIDEC marcada sin confirmar", "SIN CONFIRMAR" in blob)
check("punto AutoZone presente", "AutoZone del centro de Apodaca" in blob)
check("sin MASTERBOT para candidatos", "MASTERBOT" not in blob)

print()
if FAILURES:
    print(f"{len(FAILURES)} FALLAS: {FAILURES}")
    sys.exit(1)
print("Todos los tests pasaron.")
