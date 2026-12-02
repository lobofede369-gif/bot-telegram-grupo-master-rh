"""Memoria del bot: lo que recuerda de cada reclutador.

Dos capas, ambas por telegram_id del reclutador:
- CORTO PLAZO: el borrador de la ficha en curso (empresa activa + datos
  ya dados). Si el reclutador se queda a medias, al volver se retoma
  donde iba y NUNCA se le vuelve a preguntar un dato ya dado.
- LARGO PLAZO: avance de la capacitación (paso 0-11 o completa),
  fichas enviadas y dinero estimado por esas fichas.

REGLA DURA: aquí solo van las cifras del RECLUTADOR (guía oficial).
Nunca las cifras de lo que recibe Santiago de Grupo Master RH.
El dinero es un ESTIMADO: solo cuentan los candidatos válidos (que se
presenten a su 2.º día de trabajo), y eso el bot no lo sabe — por eso
el texto siempre dice "estimado" y "si se quedan los 2 días".

Semana de pago: abre el sábado y cierra el viernes (paso 12 de la
capacitación). La tarifa de PCN depende del nivel de ESA semana y
aplica a TODOS los de esa empresa y semana.
"""
import datetime

from points import normalizar

# --- Pago del reclutador por candidato válido (guía oficial) ---
# Nombres tal como quedan en la ficha (campo "empresa").
PAGO_FIJO = {
    "CEDIS Salinas": 500,
    "NIDEC": 900,
    "PIASA": 500,
}

# PCN: (máximo de candidatos en la semana, pago por candidato).
# 1-3: $540 · 4: $600 · 5-6: $720 · 7 en adelante: $840.
# El nivel 7 no dice nada de 8 o más en la guía: se usa la tarifa de 7
# y el texto aclara que se confirma con Santiago.
PCN_TIERS = [(3, 540), (4, 600), (6, 720), (7, 840)]

TOTAL_TRAINING_STEPS = 12

# Campos de la ficha en el orden en que se piden (sin "reclutador",
# que el bot lo pone solo, ni "lider", que es el último).
FICHA_FIELD_ORDER = [
    "nombre",
    "edad",
    "telefono",
    "colonia",
    "empresa",
    "puesto",
    "fecha",
    "punto_hora",
    "lider",
]

FICHA_FIELD_LABELS = {
    "nombre": "nombre del candidato",
    "edad": "edad",
    "telefono": "teléfono",
    "colonia": "colonia",
    "empresa": "empresa",
    "puesto": "puesto",
    "fecha": "fecha de entrevista",
    "punto_hora": "punto y hora de la cita",
    "lider": "líder",
}


def pcn_tier_rate(count: int) -> int:
    """Tarifa PCN por candidato según cuántos van en la semana."""
    if count <= 0:
        return 0
    for max_count, rate in PCN_TIERS:
        if count <= max_count:
            return rate
    return PCN_TIERS[-1][1]


def week_start(day: datetime.date) -> datetime.date:
    """Sábado que abre la semana (sábado a viernes) que contiene `day`."""
    days_since_saturday = (day.weekday() - 5) % 7
    return day - datetime.timedelta(days=days_since_saturday)


def _ficha_date(ficha: dict) -> datetime.date:
    """Fecha de envío de la ficha (campo 'enviado_en'); si no se puede
    leer, hoy (la ficha queda en la semana en curso)."""
    raw = ficha.get("enviado_en") or ""
    try:
        return datetime.datetime.fromisoformat(str(raw)).date()
    except (ValueError, TypeError):
        return datetime.date.today()


def estimate_money(fichas: list[dict]) -> dict:
    """Estima lo que lleva ganado un reclutador por sus fichas enviadas.

    Devuelve {"total": int, "by_company": {empresa: {"count": n,
    "amount": m}}, "pcn_weeks": [{"week": "YYYY-MM-DD", "count": n,
    "rate": r, "amount": m}]}. Las fichas de empresas desconocidas se
    cuentan pero no suman dinero (no se inventa tarifa).
    """
    by_company: dict[str, dict] = {}
    pcn_by_week: dict[datetime.date, int] = {}
    for ficha in fichas or []:
        empresa = ficha.get("empresa") or ""
        entry = by_company.setdefault(empresa, {"count": 0, "amount": 0})
        entry["count"] += 1
        if empresa in PAGO_FIJO:
            entry["amount"] += PAGO_FIJO[empresa]
        elif empresa == "PCN":
            pcn_by_week.setdefault(week_start(_ficha_date(ficha)), 0)
            pcn_by_week[week_start(_ficha_date(ficha))] += 1
    pcn_weeks = []
    for week in sorted(pcn_by_week):
        count = pcn_by_week[week]
        rate = pcn_tier_rate(count)
        amount = count * rate
        pcn_weeks.append(
            {"week": week.isoformat(), "count": count, "rate": rate, "amount": amount}
        )
        by_company["PCN"]["amount"] += amount
    total = sum(entry["amount"] for entry in by_company.values())
    return {"total": total, "by_company": by_company, "pcn_weeks": pcn_weeks}


def _fmt_money(amount: int) -> str:
    return f"${amount:,}"


def texto_dinero(fichas: list[dict]) -> str:
    """Respuesta a "¿cuánto llevo ganado?". Solo fichas enviadas, con el
    estimado marcado como tal."""
    fichas = fichas or []
    if not fichas:
        return (
            "Todavía no tienes fichas registradas. Cuando mandes tu "
            "primera ficha con /ficha, aquí te llevo la cuenta."
        )
    est = estimate_money(fichas)
    lines = [f"Llevas {len(fichas)} ficha(s) enviada(s):"]
    for empresa, entry in est["by_company"].items():
        if empresa == "PCN":
            lines.append(
                f"• {empresa}: {entry['count']} — estimado "
                f"{_fmt_money(entry['amount'])} (tarifa por nivel de la semana)"
            )
        elif empresa in PAGO_FIJO:
            lines.append(
                f"• {empresa}: {entry['count']} x "
                f"{_fmt_money(PAGO_FIJO[empresa])} = {_fmt_money(entry['amount'])}"
            )
        else:
            lines.append(f"• {empresa}: {entry['count']} (sin tarifa registrada)")
    lines.append("")
    lines.append(
        f"Estimado total: {_fmt_money(est['total'])}. Es estimado: solo "
        "cuentan los candidatos válidos, los que se queden sus 2 días de "
        "trabajo. El pago real lo confirma Santiago."
    )
    return "\n".join(lines)


def texto_avance(nombre: str, training_step: int, training_done: bool,
                 fichas: list[dict]) -> str:
    """Texto de /avance: capacitación + fichas + dinero estimado."""
    fichas = fichas or []
    if training_done:
        cap = "✅ Capacitación completa (12 de 12)."
    elif training_step and training_step > 0:
        cap = f"📚 Capacitación: vas en el paso {training_step + 1} de 12."
    else:
        cap = "📚 Capacitación: todavía no empiezas (usa /capacitacion)."
    lines = [f"Tu avance, {nombre}:", "", cap, ""]
    if not fichas:
        lines.append("📋 Fichas enviadas: ninguna todavía.")
    else:
        lines.append(f"📋 Fichas enviadas: {len(fichas)}.")
        recientes = fichas[-3:]
        for ficha in recientes:
            lines.append(
                f"• {ficha.get('nombre', '')} — {ficha.get('empresa', '')} "
                f"({ficha.get('fecha', '')})"
            )
        lines.append("")
        est = estimate_money(fichas)
        lines.append(f"💰 Estimado por tus fichas: {_fmt_money(est['total'])}.")
        lines.append(
            "Es estimado: solo cuentan los candidatos válidos (2 días). "
            "Pregúntame «¿cuánto llevo ganado?» para el detalle."
        )
    return "\n".join(lines)


# --- Detección de preguntas de avance/dinero (Q&A determinista) ---
_AVANCE_PATTERNS = [
    "cuanto llevo ganado",
    "cuanto llevo",
    "cuanto gano",
    "cuanto he ganado",
    "cuanto voy ganando",
    "cuanto me van a pagar",
    "cuanto me toca",
    "cuantas fichas llevo",
    "cuantas fichas",
    "mis fichas",
    "mi avance",
    "mis candidatos",
]


def es_pregunta_avance(texto: str) -> bool:
    """¿Pregunta el reclutador por su avance, sus fichas o su dinero?"""
    t = normalizar(texto or "")
    return any(p in t for p in _AVANCE_PATTERNS)


# --- Borrador de ficha (corto plazo) ---
def _draft_has(draft: dict, field: str) -> bool:
    if field == "punto_hora":
        return bool((draft.get("punto") or "").strip()) and bool(
            (draft.get("hora") or "").strip()
        )
    value = draft.get(field)
    return bool(value and str(value).strip())


def next_missing_field(draft: dict) -> str | None:
    """Primer campo de la ficha que falta en el borrador, o None si está
    completo."""
    draft = draft or {}
    for field in FICHA_FIELD_ORDER:
        if not _draft_has(draft, field):
            return field
    return None


def draft_summary(draft: dict) -> str:
    """Lista en español de los datos que ya tiene el borrador."""
    draft = draft or {}
    given = []
    for field in FICHA_FIELD_ORDER:
        if _draft_has(draft, field):
            if field == "punto_hora":
                given.append(
                    f"punto y hora ({draft.get('punto')}, {draft.get('hora')})"
                )
            else:
                given.append(
                    f"{FICHA_FIELD_LABELS[field]} ({draft.get(field)})"
                )
    return ", ".join(given)
