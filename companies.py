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
                  cita_horas=["7:00", "8:00", "9:00", "10:00"],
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

# --- Datos para el filtrado exacto "¿Qué empresa le ofrezco?" ---
# examen: sin_examen | vista (solo vista, no médico) | medico_sin_ayuno | ayuno
# desfasada: semana desfasada / de fondo del trabajador.
# zonas_ruta: zonas con ruta/recorrido verificado en guía/rutas del bot.
# DALTILE no tiene transporte: zonas_ruta vacío a propósito.
_FILTRO = {
    "CEDIS": dict(examen="medico_sin_ayuno", desfasada=False,
                  zonas_ruta={"apodaca", "cienega", "salinas", "el_carmen",
                              "zuazua", "guadalupe", "monterrey", "escobedo",
                              "san_nicolas"}),
    "ASPEN": dict(examen="ayuno", desfasada=True,
                  zonas_ruta={"apodaca", "juarez", "pesqueria", "cienega",
                              "zuazua", "cadereyta"}),
    "BREMBO": dict(examen="ayuno", desfasada=True,
                   zonas_ruta={"escobedo", "apodaca", "zuazua", "cienega",
                               "salinas", "el_carmen"}),
    "INDALUM": dict(examen="ayuno", desfasada=False,
                    zonas_ruta={"apodaca", "juarez", "zuazua",
                                "monterrey"}),
    "LENOVO": dict(examen="vista", desfasada=True,
                   zonas_ruta={"apodaca", "juarez", "zuazua", "pesqueria",
                               "cienega", "monterrey", "guadalupe",
                               "san_nicolas", "cadereyta"}),
    "ALCO": dict(examen="sin_examen", desfasada=True,
                 zonas_ruta={"cienega", "zuazua", "salinas"}),
    "PANDUIT": dict(examen="ayuno", desfasada=True,
                    zonas_ruta={"apodaca", "juarez", "zuazua", "pesqueria",
                                "guadalupe", "monterrey", "cienega",
                                "san_nicolas"}),
    "NIDEC": dict(examen="ayuno", desfasada=True,
                  zonas_ruta={"apodaca", "zuazua"}),
    "DALTILE": dict(examen="ayuno", desfasada=False, zonas_ruta=set()),
}
for _clave, _extra in _FILTRO.items():
    EMPRESAS[_clave].update(_extra)

# Colonia/municipio escrito -> zona canónica (solo lugares verificados).
_ALIAS_ZONA = [
    (("villas de carrizalejo", "carrizalejo", "ruisenor", "bella vista",
      "santa lucia", "real del sol", "cienega"), "cienega"),
    (("bosques de los nogales", "valle del norte", "pilares", "salinas"),
     "salinas"),
    (("villas del arco", "el jaral", "jaral", "el carmen"), "el_carmen"),
    (("real de palmas", "villas de alcala", "real san pedro", "santa clara",
      "valle santa elena", "santa elena", "paseo del roble", "zuazua"),
     "zuazua"),
    (("pueblo nuevo", "cantoral", "treboles", "metroplex",
      "lomas de san martin", "paseo las flores", "colinas del aeropuerto",
      "apodaca"), "apodaca"),
    (("mirador de san antonio", "santa isabel", "valles de santa maria",
      "portal de juarez", "san roque", "juarez"), "juarez"),
    (("villas regina", "villa regina", "pesqueria"), "pesqueria"),
    (("buena vista", "escobedo"), "escobedo"),
    (("san nicolas",), "san_nicolas"),
    (("pablo livas", "guadalupe"), "guadalupe"),
    (("felix u gomez", "santo domingo", "romulo garza", "monterrey"),
     "monterrey"),
    (("san pedro",), "san_pedro"),
    (("santa catarina",), "santa_catarina"),
    (("valle del roble", "cadereyta"), "cadereyta"),
]
_NOMBRE_ZONA = {
    "cienega": "Ciénega", "salinas": "Salinas", "el_carmen": "El Carmen",
    "zuazua": "Zuazua", "apodaca": "Apodaca", "juarez": "Juárez",
    "pesqueria": "Pesquería", "escobedo": "Escobedo",
    "san_nicolas": "San Nicolás", "guadalupe": "Guadalupe",
    "monterrey": "Monterrey", "san_pedro": "San Pedro",
    "santa_catarina": "Santa Catarina", "cadereyta": "Cadereyta",
}


def zona_de_colonia(colonia):
    """Zona canónica de una colonia/municipio, o None si no se reconoce."""
    col = normalizar(colonia or "")
    if not col:
        return None
    for palabras, zona in _ALIAS_ZONA:
        if any(p in col for p in palabras):
            return zona
    return None


def puesto_sugerido(clave, experiencia=None, turno=None):
    """Puesto que aplica según el filtro (Panduit P2/P3), o None."""
    if clave == "PANDUIT":
        # Planta 2 es fijo lun-jue: solo si pidió fijo. Con rotativo
        # va Planta 3 aunque tenga ensamble.
        if turno == "fijo":
            return "Ayudante General Planta 2"
        return "Ayudante General Planta 3"
    return None


def recomendar(edad, escolaridad, turno, colonia, sexo=None,
               experiencia=None, requiere_ruta=False, sin_examen=False,
               sin_desfasada=False):
    """Filtrado exacto. Devuelve [(clave, [motivos])] ordenado.

    turno: 'fijo'|'rotativo'|'12h'|'cualquiera'
    sexo: 'hombre'|'mujer'|None
    experiencia: 'sin'|'fabrica'|'ensamble'|'dc3'|None
    Si pide ruta y la zona se reconoce, solo empresas con ruta
    verificada en esa zona. Si la colonia no se reconoce, no se
    excluye por ruta pero se marca 'por confirmar' (nunca inventar).
    """
    try:
        edad = int(edad)
    except (TypeError, ValueError):
        edad = None
    zona = zona_de_colonia(colonia)
    scores, motivos = {}, {}
    for clave, e in EMPRESAS.items():
        if edad is not None and not (e["edad"][0] <= edad <= e["edad"][1]):
            continue
        if escolaridad is not None and escolaridad < e["escolaridad"]:
            continue
        if sexo == "mujer" and e["sexo"] == "hombres":
            continue
        # Experiencia: Brembo exige fábrica; Panduit fijo (Planta 2)
        # exige 6 meses de ensamble, Planta 3 acepta sin experiencia.
        if experiencia == "sin" and e["experiencia"]:
            continue
        if turno == "12h" and clave not in ("NIDEC", "INDALUM"):
            continue
        if turno == "rotativo" and clave == "LENOVO":
            continue  # Lenovo solo fijo de día, no rota
        if turno == "fijo":
            if clave == "PANDUIT":
                if experiencia != "ensamble":
                    continue
            elif not e["fijo_dia"]:
                continue
        if sin_examen and e["examen"] not in ("sin_examen", "vista"):
            continue
        if sin_desfasada and e["desfasada"]:
            continue
        if requiere_ruta and zona and zona not in e["zonas_ruta"]:
            continue
        s, m = 0, []
        if turno == "12h" and clave not in ("NIDEC", "INDALUM"):
            continue
        if turno == "rotativo" and clave == "LENOVO":
            continue  # Lenovo solo fijo de día, no rota
        if turno == "fijo":
            s += 4
            m.append("☀️ turno fijo de día" if e["fijo_dia"]
                     else "☀️ Planta 2 fijo lun-jue, descansa vie-dom")
        elif turno == "rotativo" and not e["fijo_dia"]:
            s += 2
            m.append("🔄 turno rotativo")
        elif turno == "12h" and clave in ("NIDEC", "INDALUM"):
            s += 4
            m.append("🕛 opción 12 horas")
        if zona and zona in e["zonas_ruta"]:
            s += 4
            m.append(f"🚌 ruta verificada en {_NOMBRE_ZONA.get(zona, zona)}")
        elif requiere_ruta and not zona:
            m.append("🚌 ruta por confirmar con su colonia exacta")
        elif zona and clave == "DALTILE":
            m.append("🚫 sin transporte, llega por su cuenta")
        if experiencia == "sin" and not e["experiencia"]:
            s += 1
            m.append("🌱 acepta sin experiencia")
        if experiencia == "ensamble" and clave == "PANDUIT":
            s += 2
            m.append("🔌 su ensamble le abre Planta 2")
        if experiencia == "dc3" and clave in ("BREMBO", "DALTILE"):
            s += 2
            m.append("🚜 puesto de montacargas")
        if sin_examen:
            s += 2
            m.append("✅ sin examen médico" if e["examen"] == "sin_examen"
                     else "👀 solo examen de la vista")
        if sin_desfasada:
            s += 2
            m.append("💵 sin semana desfasada")
        if e["sexo"] == "hombres":
            m.append("👨 solo hombres")
        scores[clave], motivos[clave] = s, m
    orden = sorted(scores, key=lambda c: (-scores[c], -EMPRESAS[c]["pago"]))
    return [(c, motivos[c]) for c in orden]


def texto_recomendacion(edad, escolaridad, turno, colonia, **filtros):
    recs = recomendar(edad, escolaridad, turno, colonia, **filtros)
    if not recs:
        return ("😕 Con esos datos ninguna de las 9 le queda exacta.\n"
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
