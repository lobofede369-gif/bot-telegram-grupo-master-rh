"""Registro central de las 9 empresas listas (guía 2026-12-09).

Solo pago del RECLUTADOR. Nunca comisiones de Santiago.
PCN y PIASA ya no son activas: no están aquí.
"""
from points import normalizar

EMOJI_AGENCIA = {
    "Grupo Master RH": "💙",
    "Human Element": "🧡",
    "JS Service": "🔧",
    "HUNTER7": "🦁",
    "Connect.hr": "🤝",
}
EMOJI_EMPRESA = {
    "CEDIS": "🛒", "ASPEN": "🚗", "BREMBO": "🛑", "INDALUM": "🏭",
    "LENOVO": "💻", "ALCO": "🥚", "PANDUIT": "🔌", "NIDEC": "⚙️",
    "DALTILE": "🏺",
}

# agencia -> claves de empresa, en orden de presentación
AGENCIAS = {
    "Grupo Master RH": ["NIDEC", "DALTILE"],
    "Human Element": ["CEDIS", "ASPEN"],
    "JS Service": ["BREMBO", "INDALUM"],
    "HUNTER7": ["LENOVO", "ALCO"],
    "Connect.hr": ["PANDUIT"],
}

# escolaridad: 0 sin mínimo, 1 primaria, 2 secundaria, 3 preparatoria técnica
EMPRESAS = {
    "CEDIS": dict(nombre="CEDIS Salinas", agencia="Human Element",
                  puestos=["Picker", "Picker en banda", "Maniobras de armado"],
                  pago=500, garantia="2 días", pago_dia="domingo",
                  cita_punto=None, cita_horas=[],
                  edad=(18, 99), sexo="ambos", escolaridad=0,
                  experiencia=False, fijo_dia=False),
    "ASPEN": dict(nombre="ASPEN", agencia="Human Element",
                  puestos=["Encapsulado Producción", "Calidad visual",
                           "Materialista", "Corte"],
                  pago=500, garantia="2 días", pago_dia="domingo",
                  cita_punto="Punto Human Element / oficina Apodaca Centro",
                  cita_horas=["7:00"],
                  edad=(18, 99), sexo="ambos", escolaridad=2,
                  experiencia=False, fijo_dia=False),
    "BREMBO": dict(nombre="Brembo Caliper", agencia="JS Service",
                   puestos=["Ensamble", "Corte/Moldeo/Acabado/Fundición",
                            "Montacarguista DC3"],
                   pago=1450, garantia="2 días contando inducción",
                   pago_dia="se confirma con coordinación",
                   cita_punto="Transporte de reclutamiento JS Service",
                   cita_horas=[],
                   edad=(19, 58), sexo="hombres", escolaridad=1,
                   experiencia=True, fijo_dia=False),
    "INDALUM": dict(nombre="Indalum", agencia="JS Service",
                    puestos=["Ayudante General"],
                    pago=700, garantia="2 días",
                    pago_dia="se confirma con coordinación",
                    cita_punto="Transporte a entrevista (parada oficial)",
                    cita_horas=[],
                    edad=(18, 57), sexo="hombres", escolaridad=2,
                    experiencia=False, fijo_dia=False),
    "LENOVO": dict(nombre="Lenovo", agencia="HUNTER7",
                   puestos=["Ayudante General"],
                   pago=500, garantia="se confirma con coordinación",
                   pago_dia="se confirma con coordinación",
                   cita_punto="Agencia HUNTER7, Miguel Hidalgo 122, Apodaca Centro",
                   cita_horas=["6:30"],
                   edad=(18, 58), sexo="ambos", escolaridad=1,
                   experiencia=False, fijo_dia=True),
    "ALCO": dict(nombre="ALCO", agencia="HUNTER7",
                 puestos=["Ayudante General"],
                 pago=500, garantia="2 días",
                 pago_dia="se confirma con coordinación",
                 cita_punto="Transporte a entrevista (confirmar punto)",
                 cita_horas=[],
                 edad=(18, 60), sexo="ambos", escolaridad=1,
                 experiencia=False, fijo_dia=False),
    "PANDUIT": dict(nombre="Panduit", agencia="Connect.hr",
                    puestos=["Ayudante General Planta 3",
                             "Ayudante General Planta 2"],
                    pago=500, garantia="2 días",
                    pago_dia="se confirma con coordinación",
                    cita_punto="Oficina HR Connect (Connect.hr)",
                    cita_horas=["7:00"],
                    edad=(18, 50), sexo="ambos", escolaridad=2,
                    experiencia=False, fijo_dia=False),
    "NIDEC": dict(nombre="NIDEC", agencia="Grupo Master RH",
                  puestos=["Ayudante General"],
                  pago=900, garantia="válido que llega a día 2",
                  pago_dia="se confirma con coordinación",
                  cita_punto="AutoZone del centro de Apodaca",
                  cita_horas=["9:00", "10:00"],
                  edad=(18, 99), sexo="ambos", escolaridad=2,
                  experiencia=False, fijo_dia=False),
    "DALTILE": dict(nombre="DALTILE", agencia="Grupo Master RH",
                    puestos=["Ayudante General", "Montacarguista HS",
                             "Operador Técnico", "Electromecánico",
                             "Guardia Interno"],
                    pago=800, garantia="2 días",
                    pago_dia="se confirma con coordinación",
                    cita_punto="AutoZone (confirmar hora con coordinación)",
                    cita_horas=[],
                    edad=(18, 99), sexo="ambos", escolaridad=1,
                    experiencia=False, fijo_dia=False),
}

# nombre en ficha -> clave
CLAVE_POR_NOMBRE = {v["nombre"]: k for k, v in EMPRESAS.items()}
# compatibilidad fichas viejas
CLAVE_POR_NOMBRE.update({"CEDIS": "CEDIS", "Brembo": "BREMBO"})

PAGO_POR_NOMBRE = {v["nombre"]: v["pago"] for v in EMPRESAS.values()}

_ZONAS = [
    (("juarez", "zuazua", "pesqueria", "cantoral", "pueblo nuevo",
      "mirador de san antonio", "santa isabel", "valles de santa maria"),
     {"LENOVO": 3, "ASPEN": 1, "PANDUIT": 1}),
    (("san pedro", "santa catarina", "garcia", "el obispo", "la fama"),
     {"DALTILE": 4}),
    (("san nicolas",), {"INDALUM": 3, "LENOVO": 1}),
    (("salinas", "cienega", "el carmen", "jaral", "villas del arco",
      "real de palmas", "carrizalejo", "ruisenores"),
     {"CEDIS": 2, "ALCO": 2, "ASPEN": 1, "BREMBO": 1, "PANDUIT": 1}),
    (("apodaca", "pueblo nuevo", "treboles", "santa elena", "metroplex"),
     {"ASPEN": 2, "LENOVO": 2, "PANDUIT": 1, "NIDEC": 1, "CEDIS": 1}),
    (("escobedo", "buena vista", "san miguel"), {"BREMBO": 2, "CEDIS": 1}),
    (("guadalupe", "monterrey", "felix u gomez"), {"LENOVO": 1, "PANDUIT": 1}),
]


def recomendar(edad, escolaridad, turno, colonia):
    """Devuelve [(clave, [motivos])] ordenado. escolaridad 0-3,
    turno 'fijo'|'rotativo'|'12h'. Nunca inventa: si nada queda, []."""
    try:
        edad = int(edad)
    except (TypeError, ValueError):
        edad = None
    col = normalizar(colonia or "")
    scores, motivos = {}, {}
    for clave, e in EMPRESAS.items():
        if edad is not None and not (e["edad"][0] <= edad <= e["edad"][1]):
            continue
        if escolaridad is not None and escolaridad < e["escolaridad"]:
            continue
        if turno == "fijo" and not (e["fijo_dia"] or clave == "PANDUIT"):
            continue
        s, m = 0, []
        if turno == "fijo":
            s += 3
            m.append("☀️ turno fijo de día" if e["fijo_dia"]
                     else "☀️ Planta 2 fijo lun-jue (pide 6 meses ensamble)")
        if turno == "12h" and clave in ("NIDEC", "INDALUM"):
            s += 3
            m.append("🕛 opción 12 horas")
        if not e["experiencia"]:
            s += 1
            m.append("🌱 con o sin experiencia")
        if e["sexo"] == "hombres":
            m.append("👨 solo hombres")
        scores[clave], motivos[clave] = s, m
    for palabras, bonus in _ZONAS:
        if any(p in col for p in palabras):
            for clave, b in bonus.items():
                if clave in scores:
                    scores[clave] += b
                    motivos[clave].append("🚌 ruta/recorrido por su zona")
            break
    orden = sorted(scores, key=lambda c: -scores[c])
    return [(c, motivos[c]) for c in orden[:4]]


def texto_recomendacion(edad, escolaridad, turno, colonia):
    recs = recomendar(edad, escolaridad, turno, colonia)
    if not recs:
        return ("😕 Con esos datos ninguna de las 9 le queda segura.\n"
                "No fuerces la cita: guarda sus datos y confirma con Santiago 🙏")
    lineas = ["✨ ¡Estas empresas le quedan! En orden:"]
    for clave, motivos in recs:
        e = EMPRESAS[clave]
        extra = (" — " + "; ".join(motivos)) if motivos else ""
        lineas.append(
            f"{EMOJI_EMPRESA.get(clave, '🏭')} {e['nombre']} ({e['agencia']}): "
            f"💰 tu pago ${e['pago']:,}, garantía {e['garantia']}{extra}")
    lineas.append("\n📌 Antes de citar confirma colonia exacta, papelería y "
                  "reingreso. Toca una empresa para verla o hacer su ficha 👇")
    return "\n".join(lineas)
