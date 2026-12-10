"""Validadores puros (sin Telegram) para registro y fichas. Testeables."""
import datetime
import re


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text or "")


def valid_nombre(text: str) -> bool:
    """Nombre completo: al menos dos palabras, solo letras y espacios."""
    t = (text or "").strip()
    if len(t) < 5:
        return False
    parts = t.split()
    if len(parts) < 2:
        return False
    # Nombre y apellido reales: nada de iniciales sueltas ("Juan P").
    if len(parts[0]) < 2 or len(parts[-1].strip(".'-")) < 2:
        return False
    return all(re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ.'-]+", p) for p in parts)


def valid_cuenta(text: str) -> bool:
    """Número de cuenta o CLABE: 10 a 18 dígitos (se ignoran espacios/guiones)."""
    d = _digits(text)
    return 10 <= len(d) <= 18


def valid_ciudad(text: str) -> bool:
    return len((text or "").strip()) >= 3


def valid_edad(text: str) -> bool:
    # Solo el número (con "años" opcional): "1a8" o "-25" no valen.
    # Tope amplio: ASPEN/CEDIS/NIDEC/DALTILE son 18+ sin límite
    # confirmado; el filtrado por empresa recorta después.
    m = re.fullmatch(r"(\d{1,3})\s*(años|anos)?", (text or "").strip().lower())
    if not m:
        return False
    return 18 <= int(m.group(1)) <= 99


def valid_telefono(text: str) -> bool:
    """Teléfono/WhatsApp: 10 a 13 dígitos (se acepta +52 y espacios)."""
    d = _digits(text)
    if len(d) == 13 and d.startswith("521"):
        d = d[3:]
    elif len(d) == 12 and d.startswith("52"):
        d = d[2:]
    return len(d) == 10


def valid_fecha(text: str) -> bool:
    """Fecha DD/MM o DD/MM/AAAA. El día debe existir en ese mes
    (31/02 o 31/04 no valen); 29/02 se acepta sin año porque hay años
    bisiestos."""
    t = (text or "").strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", t)
    if not m:
        return False
    dia, mes = int(m.group(1)), int(m.group(2))
    if not 1 <= mes <= 12:
        return False
    anio = m.group(3)
    if anio is not None:
        anio = int(anio)
        if anio < 100:
            anio += 2000
        try:
            datetime.date(anio, mes, dia)
        except ValueError:
            return False
        return True
    # Sin año: se valida contra un año bisiesto para no rechazar 29/02.
    try:
        datetime.date(2024, mes, dia)
    except ValueError:
        return False
    return True


def normalizar_hora(text):
    """Hora de cita escrita a mano: '9:30', '9:30 a.m.', '09:30 am'
    -> '9:30 a. m.'; cualquier otra cosa -> None."""
    t = (text or "").strip().lower().replace(".", "")
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(a\s*m|p\s*m)?", t)
    if not m:
        return None
    hora, minuto = int(m.group(1)), int(m.group(2) or 0)
    sufijo = (m.group(3) or "").replace(" ", "")
    if not (0 <= minuto <= 59):
        return None
    if sufijo:
        if not (1 <= hora <= 12):
            return None
        return f"{hora}:{minuto:02d} {'p. m.' if sufijo == 'pm' else 'a. m.'}"
    if hora == 0 or hora > 23:
        return None
    if hora > 12:
        return f"{hora - 12}:{minuto:02d} p. m."
    if hora == 12:
        return f"12:{minuto:02d} p. m."
    return f"{hora}:{minuto:02d} a. m."


def format_ficha(d: dict) -> str:
    """Ficha texto plano según empresa (guía 2026-12-09)."""
    empresa = d.get("empresa") or ""
    # Líder Nidia solo confirmado en formato CEDIS; en las demás
    # empresas no se inventa: solo va si el reclutador lo capturó.
    lider = d.get("lider") or ("NIDIA RAMÍREZ" if empresa == "CEDIS Salinas" else "")
    fecha = d.get("fecha", "")
    reagendo = " (REAGENDO)" if d.get("reagendo") else ""
    if empresa in ("Lenovo", "Panduit"):
        agencia = "HUNTER7" if empresa == "Lenovo" else "Connect.hr"
        return (
            f"📌NOMBRE: {d.get('nombre','')}\n🏭EMPRESA: {empresa}\n🤝AGENCIA: {agencia}\n"
            f"💼VACANTE: {d.get('puesto','Ayudante General')}\n🎂EDAD: {d.get('edad','')}\n"
            f"📱TELÉFONO: {d.get('telefono','')}\n📍COLONIA: {d.get('colonia','')}\n"
            f"📍PUNTO DE RECLUTAMIENTO: {d.get('punto','')}\n⏰HORA: {d.get('hora','')}\n"
            f"📅FECHA: {fecha}{reagendo}\n👤RECLUTADOR: {d.get('reclutador','')}"
        )
    if empresa in ("NIDEC", "DALTILE"):
        return (
            f"👤 Nombre del Reclutador: {d.get('reclutador','')}\n"
            f"📱 Teléfono del Reclutador: {d.get('telefono_reclutador','—')}\n"
            f"🏭 Empresa para la que citan a sus candidatos: {empresa}\n"
            f"📱 Número de contacto del candidato: {d.get('telefono','')}\n"
            f"📌 Nombre: {d.get('nombre','')}\n🎂 Edad: {d.get('edad','')}\n"
            f"📍 Dirección: {d.get('colonia','')}\n🚌 Ruta: {d.get('punto','')}\n"
            f"💼 Puesto: {d.get('puesto','')}\n"
            f"🧰 Experiencia: {d.get('experiencia','—')}\n"
            f"📁 Papelería completa: {d.get('papeleria','—')}\n"
            f"🕐 Disponibilidad: {d.get('disponibilidad','—')}\n"
            f"🔁 Reingreso: {d.get('reingreso','—')}\n"
            f"📅 Día y Horario: {fecha}{reagendo} {d.get('hora','')}"
        )
    # CEDIS/Brembo/Indalum y ASPEN/Panduit/ALCO adaptado
    titulo = "CEDIS SORIANA SALINAS" if empresa == "CEDIS Salinas" else empresa.upper()
    return (
        f"❗️{titulo} ❗️\n✅ENTREVISTA {fecha}{reagendo}\n"
        f"📌NOMBRE: {d.get('nombre','')}\n📌EDAD: {d.get('edad','')}\n"
        f"📌TEL: {d.get('telefono','')}\n📌DOMICILIO: {d.get('colonia','')}\n"
        f"📌PUESTO: {d.get('puesto','')}\n"
        f"📌RUTA RECLUTAMIENTO: {d.get('punto','')}\n"
        f"📌Hora: {d.get('hora','')}\n📌RECLUTADOR: {d.get('reclutador','')}"
        + (f"\n📌LIDER: {lider}" if lider else "")
    )
