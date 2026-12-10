"""Handlers del bot: menú, registro, capacitación, fichas, preguntas y admin.

Solo reclutadores (allowlist). Los candidatos nunca usan este bot.
En grupos el bot solo responde a comandos y a menciones directas.
"""
import datetime
import logging
import re
import time
from zoneinfo import ZoneInfo

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    MessageEntity,
    ReplyKeyboardMarkup,
    Update,
)
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

import ai
import config
import routes
from memory import (
    count_draft_fields,
    draft_summary,
    es_pregunta_avance,
    next_missing_field,
    texto_avance,
    texto_dinero,
    ficha_fecha_cdmx,
    texto_resumen,
)
from companies import (AGENCIAS, CLAVE_POR_NOMBRE, EMPRESAS, EMOJI_AGENCIA,
                       EMOJI_EMPRESA, puesto_sugerido, recomendar,
                       texto_recomendacion, zona_de_colonia)
from points import normalizar, suggest_cedis_point, suggest_point, texto_sugerencia
from store import (
    clear_draft,
    get_meta,
    get_training_step,
    load_collection,
    load_draft,
    save_collection,
    save_draft,
    set_meta,
    set_training_step,
    supabase_diagnostic,
)
from texts import (
    BOT_DISPLAY_NAME,
    CHECKLIST_CITA_TEXT,
    GUIA_NUEVO_TEXT,
    NO_PROMETER_TEXT,
    QUE_DECIR_TEXT,
    COMPANY_PAGES,
    PAPELERIA_GENERAL,
    NOT_REGISTERED_TEXT,
    TRAINING_STEPS,
    main_menu_text,
    texto_sugerido_candidato,
)
from validation import (
    format_ficha,
    normalizar_hora,
    valid_ciudad,
    valid_cuenta,
    valid_edad,
    valid_fecha,
    valid_nombre,
    valid_telefono,
)

# Estados de conversación
(REG_NOMBRE, REG_CUENTA, REG_CIUDAD, REG_CONFIRMAR) = range(4)
(
    FICHA_NOMBRE,
    FICHA_EDAD,
    FICHA_TELEFONO,
    FICHA_COLONIA,
    FICHA_EMPRESA,
    FICHA_PUESTO,
    FICHA_FECHA,
    FICHA_HORA,
    FICHA_PUNTO,
    FICHA_LIDER,
    FICHA_CONFIRMAR,
    FICHA_HORA_MANUAL,
    FICHA_CORREGIR,
) = range(4, 17)
(REC_EDAD, REC_SEXO, REC_ESCOLARIDAD, REC_EXPERIENCIA, REC_TURNO,
 REC_COLONIA, REC_RUTA, REC_RESTRICCIONES) = range(17, 25)

QA_COOLDOWN_SECONDS = 5

logger = logging.getLogger(__name__)

TZ_CDMX = ZoneInfo("America/Mexico_City")


def _hoy_cdmx_iso(now=None) -> str:
    """Fecha de hoy en Ciudad de México (el servidor corre en UTC:
    `date.today()` sería mañana entre las 18:00 y las 23:59 CDMX)."""
    if now is None:
        now = datetime.datetime.now(TZ_CDMX)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=TZ_CDMX)
    return now.astimezone(TZ_CDMX).date().isoformat()


# ---------------------------------------------------------------------------
# Allowlist
# ---------------------------------------------------------------------------
def is_santiago(user_id: int) -> bool:
    return config.SANTIAGO_TELEGRAM_ID is not None and user_id == config.SANTIAGO_TELEGRAM_ID


def load_registered() -> dict:
    return load_collection("registered", {})


def load_recruiters() -> dict:
    return load_collection("recruiters", {})


def save_recruiters(recs: dict) -> None:
    save_collection("recruiters", recs)


def load_fichas() -> list:
    return load_collection("fichas", [])


def save_fichas(fichas: list) -> None:
    save_collection("fichas", fichas)


def is_allowed(user_id: int) -> bool:
    if is_santiago(user_id):
        return True
    return str(user_id) in load_registered()


def recruiter_name(user_id: int) -> str:
    recs = load_recruiters()
    rec = recs.get(str(user_id)) or {}
    nombre = str(rec.get("nombre") or "").strip()
    if nombre:
        return nombre
    # El registro de capacitación puede existir sin nombre (el paso se
    # guarda antes de completar el registro): en ese caso el nombre
    # de la allowlist es el válido.
    reg = load_registered().get(str(user_id), {})
    return reg.get("nombre", "")


# ---------------------------------------------------------------------------
# Menú principal
# ---------------------------------------------------------------------------
def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Menú simple: lo de todos los días primero, sin saturar.
    Registrarme sigue disponible con /registrarme."""
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🏭 Vacantes", callback_data="menu:vac"),
             InlineKeyboardButton("📋 Nueva ficha", callback_data="menu:ficha")],
            [InlineKeyboardButton("🤔 ¿Qué empresa le ofrezco?", callback_data="menu:ofrezco")],
            [InlineKeyboardButton("📊 Mi avance", callback_data="menu:avance"),
             InlineKeyboardButton("❓ Ayuda", callback_data="menu:ayuda")],
            [InlineKeyboardButton("🎓 Capacitación", callback_data="menu:cap")],
        ]
    )


# ---------------------------------------------------------------------------
# Teclado persistente + lenguaje natural (uso intuitivo, sin comandos).
#
# El menú de arriba es inline: queda pegado a un mensaje y se pierde
# cuando la conversación avanza. El teclado de abajo (ReplyKeyboardMarkup)
# siempre está visible en el chat privado, así el reclutador solo toca
# un botón o escribe normal, sin acordarse de ningún comando.
# ---------------------------------------------------------------------------
BTN_FICHA = "📋 Nueva ficha"
BTN_CAP = "🎓 Capacitación"
BTN_VAC = "🏭 Vacantes"
BTN_AVANCE = "📊 Mi avance"
BTN_AYUDA = "❓ Ayuda"
BTN_RESUMEN = "📊 Resumen del día"
BTN_FICHAS_HOY = "🏭 Fichas de hoy"
BTN_OFREZCO = "🤔 ¿Qué empresa le ofrezco?"

# Texto exacto del botón -> flujo que arranca.
MENU_BUTTONS = {
    BTN_FICHA: "ficha",
    BTN_CAP: "capacitacion",
    BTN_VAC: "vacantes",
    BTN_AVANCE: "avance",
    BTN_AYUDA: "ayuda",
    BTN_RESUMEN: "resumen",
    BTN_FICHAS_HOY: "fichashoy",
    BTN_OFREZCO: "ofrezco",
}

_MENU_BUTTONS_RE = r"\A(" + "|".join(re.escape(b) for b in MENU_BUTTONS) + r")\Z"


def reply_keyboard(user_id: int) -> ReplyKeyboardMarkup:
    """Teclado persistente: siempre visible en el chat privado.
    Santiago ve un botón extra, Resumen."""
    rows = [
        [KeyboardButton(BTN_VAC), KeyboardButton(BTN_FICHA)],
        [KeyboardButton(BTN_OFREZCO)],
        [KeyboardButton(BTN_AVANCE), KeyboardButton(BTN_AYUDA)],
        [KeyboardButton(BTN_CAP)],
    ]
    if is_santiago(user_id):
        rows.append([KeyboardButton(BTN_RESUMEN),
                     KeyboardButton(BTN_FICHAS_HOY)])
    return ReplyKeyboardMarkup(
        rows, resize_keyboard=True, one_time_keyboard=False
    )


MENU_FOOTER_TEXT = "😊 ¿Qué más necesitas?"

AYUDA_TEXT = GUIA_NUEVO_TEXT + "\n\n" + (
    "😊 Esto es lo que puedo hacer por ti:\n"
    "• 🏭 Vacantes — las 9 empresas por agencia, con sueldo y tu pago\n"
    "• 📋 Nueva ficha — te pido los datos uno por uno y se la mando a Santiago\n"
    "• 🤔 ¿Qué empresa le ofrezco? — preguntas rápidas con botones y te filtro la empresa exacta\n"
    "• 📊 Mi avance — tus fichas y cuánto llevas ganado\n"
    "• 🎓 Capacitación — la inducción en 12 pasos, a tu ritmo\n"
    "• ❓ Ayuda — este mensaje\n\n"
    "También puedes escribirme tu duda directamente. Por ejemplo:\n"
    "• «¿Hay ruta en Apodaca para CEDIS?»\n"
    "• «¿Hay ruta en Mirador de San Antonio para Lenovo?»\n• «¿Cuánto pagan en Brembo?»\n"
    "• «¿Qué documentos piden para CEDIS?»\n\n"
    "👇 Toca un botón de abajo o escríbeme normal, como si platicáramos 💬"
)


async def send_menu_footer(message, user_id: int, extra: str = "") -> None:
    """Regreso al menú: pregunta corta + teclado persistente, para que
    el usuario nunca se quede sin saber qué sigue."""
    text = MENU_FOOTER_TEXT
    if extra:
        text += f"\n\n{extra}"
    await message.reply_text(text, reply_markup=reply_keyboard(user_id))


# Intenciones por palabras (frases y palabras sueltas, ya normalizadas:
# minúsculas, sin acentos). Se revisan en este orden: el flujo concreto
# gana sobre la ayuda genérica ("ayúdame a hacer una ficha" -> ficha).
_INTENCIONES: list[tuple[str, list[str], set[str]]] = [
    (
        "ofrezco",
        ["que empresa le ofrezco", "que le ofrezco", "cual empresa le queda",
         "que empresa le queda", "donde lo mando", "donde la mando"],
        set(),
    ),
    (
        "ficha",
        [
            "hacer una ficha", "hacer ficha", "nueva ficha", "mandar ficha",
            "mandar una ficha", "mandar la ficha", "quiero una ficha",
            "armar una ficha", "armar ficha", "llenar una ficha",
            "llenar ficha", "crear una ficha", "empezar una ficha",
            "ficha de candidato", "ficha del candidato", "pasar una ficha",
        ],
        {"ficha"},
    ),
    (
        "capacitacion",
        [
            "quiero capacitarme", "quiero capacitar", "capacitarme",
            "la capacitacion", "empezar la capacitacion",
            "hacer la capacitacion", "terminar la capacitacion",
        ],
        {"capacitacion", "entrenamiento", "curso"},
    ),
    (
        "vacantes",
        [
            "ver vacantes", "ver las vacantes", "que vacantes hay",
            "cuales vacantes hay", "que empresas hay",
        ],
        {"vacantes", "empresas"},
    ),
    (
        "avance",
        [
            "mi avance", "cuanto llevo", "cuanto llevo ganado",
            "mis fichas", "cuantas fichas", "mis candidatos",
            "cuanto gano", "cuanto voy ganando", "cuanto me van a pagar",
        ],
        {"avance"},
    ),
    (
        "fichashoy",
        ["fichas de hoy", "fichas hoy", "fichas por empresa"],
        set(),
    ),
    (
        "resumen",
        ["el resumen", "ver el resumen", "mandame el resumen",
         "pasame el resumen"],
        {"resumen"},
    ),
    (
        "ayuda",
        [
            "que puedes hacer", "que sabes hacer", "como funciona",
            "como se usa", "para que sirves",
        ],
        {"ayuda", "ayudame"},
    ),
]


def detectar_intencion(texto: str) -> str | None:
    """Intención de flujo en un mensaje libre, o None si es una
    pregunta (que debe contestar el Q&A). Solo intenciones claras:
    ante la duda, se deja pasar al Q&A y no se secuestra la pregunta."""
    t = normalizar(texto or "")
    if not t:
        return None
    palabras = set(t.split())
    for intent, frases, words in _INTENCIONES:
        if any(f in t for f in frases):
            return intent
        if palabras & words:
            return intent
    return None


# --- Cambio de flujo: terminar la conversación activa ----------------------
# python-telegram-bot no expone una API pública para terminar una
# conversación desde fuera de su propio handler, y los ConversationHandler
# se comen cualquier texto como dato del flujo activo. Por eso el cambio
# de flujo (botón o palabra clave) termina las conversaciones vivas con
# _update_state(END) y registra el estado nuevo del flujo que arranca.
# Versión fijada: python-telegram-bot 21.x (ver requirements.txt).
_CONVERSATIONS: list = []
_FICHA_CONV = None
_REG_CONV = None
_OFREZCO_CONV = None


def _conversation_key(update) -> tuple | None:
    chat = update.effective_chat
    user = update.effective_user
    if chat is None or user is None:
        return None
    chat_id = getattr(chat, "id", None)
    user_id = getattr(user, "id", None)
    if chat_id is None or user_id is None:
        return None
    return (chat_id, user_id)


def _cancel_active_conversations(update) -> None:
    """Termina cualquier ficha o registro a medias para este chat y
    usuario, para que el siguiente mensaje no se lo coma un flujo viejo.
    El borrador de la ficha NO se borra: sigue guardado y /ficha lo
    retoma donde iba."""
    key = _conversation_key(update)
    if key is None:
        return
    for conv in _CONVERSATIONS:
        conv._update_state(ConversationHandler.END, key)


def _record_conversation_state(conv, update, state) -> None:
    """Registra el estado de una conversación arrancada desde fuera del
    ConversationHandler (botón del teclado o palabra clave)."""
    key = _conversation_key(update)
    if conv is None or key is None:
        return
    conv._update_state(state, key)


async def _start_flow(intent: str, update, context) -> None:
    """Arranca el flujo de una intención (botón o palabra clave)."""
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    if intent == "ficha":
        state = await ficha_start(update, context)
        _record_conversation_state(_FICHA_CONV, update, state)
    elif intent == "capacitacion":
        await start_training(update, context)
    elif intent == "vacantes":
        await cmd_vacantes(update, context)
    elif intent == "avance":
        await cmd_avance(update, context)
    elif intent == "ayuda":
        await cmd_ayuda(update, context)
    elif intent == "resumen":
        await cmd_resumen(update, context)
    elif intent == "fichashoy":
        await cmd_fichas_hoy(update, context)
    elif intent == "ofrezco":
        state = await ofrezco_start(update, context)
        _record_conversation_state(_OFREZCO_CONV, update, state)


async def menu_button_handler(update, context) -> None:
    """Botones del teclado persistente: ganan siempre, incluso a mitad
    de una ficha o un registro. Termina el flujo anterior y arranca el
    elegido. Solo chat privado: en grupos nunca se manda el teclado."""
    if update.effective_chat.type != "private":
        return
    text = (update.message.text or "").strip()
    intent = MENU_BUTTONS.get(text)
    if intent is None:
        return
    _cancel_active_conversations(update)
    await _start_flow(intent, update, context)


async def keyword_router(update, context) -> None:
    """Texto libre en privado: intenciones por palabras (sin comandos) o
    preguntas a la IA. Va DESPUÉS de los ConversationHandler: si hay una
    conversación activa, el texto se lo come ella como dato y el router
    ni lo ve. En estados que solo esperan botones, una pregunta sí llega
    aquí y se contesta sin cancelar la conversación."""
    if update.effective_chat.type != "private":
        return
    text = (update.message.text or "").strip()
    intent = detectar_intencion(text)
    if intent is None:
        await qa_text(update, context)
        return
    _cancel_active_conversations(update)
    await _start_flow(intent, update, context)


def companies_keyboard() -> InlineKeyboardMarkup:
    """Vacantes -> agencia."""
    rows = [[InlineKeyboardButton(f"{EMOJI_AGENCIA.get(a, '🏢')} {a}", callback_data=f"agency:{a}")] for a in AGENCIAS]
    rows.append([InlineKeyboardButton("🤔 ¿Qué empresa le ofrezco?", callback_data="menu:ofrezco")])
    rows.append([InlineKeyboardButton("⬅️ Menú principal", callback_data="menu:main")])
    return InlineKeyboardMarkup(rows)


def agency_keyboard(agencia: str) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(f"{EMOJI_EMPRESA.get(c, '🏭')} {EMPRESAS[c]['nombre']}", callback_data=f"company:{c}")]
            for c in AGENCIAS.get(agencia, [])]
    rows.append([InlineKeyboardButton("⬅️ Volver a agencias", callback_data="vac:list"),
                 InlineKeyboardButton("🏠 Menú principal", callback_data="menu:main")])
    return InlineKeyboardMarkup(rows)


def company_back_keyboard(clave: str | None = None) -> InlineKeyboardMarkup:
    rows = []
    if clave:
        rows.append([InlineKeyboardButton("📅 Agendar ficha de esta empresa",
                                          callback_data=f"fichaauto:{clave}")])
        rows.append([InlineKeyboardButton(
            "📋 Copiar texto para WhatsApp",
            callback_data=_copiar_callback_data(clave))])
        agencia = EMPRESAS.get(clave, {}).get("agencia")
        if agencia:
            rows.append([InlineKeyboardButton(
                f"⬅️ Volver a {agencia}", callback_data=f"agency:{agencia}")])
    rows.append([InlineKeyboardButton("🏭 Ver todas las vacantes", callback_data="vac:list")])
    return InlineKeyboardMarkup(rows)



def _entidad_copiable(texto: str, fragmento: str):
    """Bloque de código copiable (tocar para copiar) sobre `fragmento`.
    Telegram cuenta offsets en unidades UTF-16."""
    if not fragmento or fragmento not in texto:
        return None
    antes = texto[:texto.index(fragmento)]
    offset = len(antes.encode("utf-16-le")) // 2
    length = len(fragmento.encode("utf-16-le")) // 2
    return [MessageEntity(type="pre", offset=offset, length=length)]


def _seccion_texto_sugerido(clave: str, puesto: str | None = None) -> str:
    """Sección con el texto listo para WhatsApp del candidato."""
    sugerido = texto_sugerido_candidato(clave, puesto)
    if not sugerido:
        return ""
    return ("\n\n📲 Texto sugerido para tu candidato\n"
            "Toca el bloque para copiarlo y pégalo en WhatsApp 👇\n"
            + sugerido)


def _copiar_callback_data(clave: str, puesto: str | None = None) -> str:
    if clave == "PANDUIT" and puesto and "Planta 2" in puesto:
        return "copiar:PANDUIT:P2"
    if clave == "PANDUIT" and puesto and "Planta 3" in puesto:
        return "copiar:PANDUIT:P3"
    return f"copiar:{clave}"


async def copiar_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Botón copiar: reenvía SOLO el texto sugerido, listo para copiar."""
    query = update.callback_query
    await query.answer()
    if not is_allowed(update.effective_user.id):
        await query.message.reply_text(NOT_REGISTERED_TEXT)
        return
    partes = (query.data or "").split(":")
    clave = partes[1] if len(partes) > 1 else ""
    puesto = None
    if clave == "PANDUIT" and len(partes) > 2:
        puesto = "Ayudante General Planta " + partes[2][-1]
    sugerido = texto_sugerido_candidato(clave, puesto)
    if not sugerido:
        await query.message.reply_text(
            "🤔 Ese texto ya venció, vuelve a abrir la vacante 😊")
        return
    await query.message.reply_text(
        sugerido, entities=_entidad_copiable(sugerido, sugerido))


VACANTES_INTRO = (
    "🏭 ¡Vacantes listas para trabajar! Son 9 empresas ✨\n"
    "🌱 ¿No sabes cuál ofrecer? Toca 🤔 ¿Qué empresa le ofrezco? y yo filtro por ti.\n"
    "Elige la agencia y te muestro todo 👇\n"
    "💙 Grupo Master RH · 🧡 Human Element · 🔧 JS Service · "
    "🦁 HUNTER7 · 🤝 Connect.hr"
)


def santiago_menu_text() -> str:
    return (
        f"¡Hola, Santiago! 👋 Soy {BOT_DISPLAY_NAME} 😊\n\n"
        "🛠️ Comandos de admin:\n"
        "• /registrar <id de Telegram> [nombre] — da acceso a un reclutador\n"
        "• /resumen — resumen del día (también te lo mando solo a las "
        "9 de la noche)\n"
        "• /fichashoy — fichas de hoy por empresa 🏭\n"
        "• /diagnostico — estado de Supabase (sin secretos) 🩺\n"
        "• /miid — ver tu propio ID\n\n"
        "Los reclutadores usan: /capacitacion, /vacantes, /ficha, "
        "/avance, /registrarme, /ayuda."
    )


def avance_text_for(user_id: int) -> str:
    """Texto de /avance: capacitación + fichas + dinero estimado."""
    recs = load_recruiters()
    rec = recs.get(str(user_id)) or {}
    done = rec.get("capacitacion") == "completa"
    step = get_training_step(user_id)
    if done:
        step = 12
    fichas = [f for f in load_fichas() if str(f.get("telegram_id")) == str(user_id)]
    nombre = recruiter_name(user_id) or "reclutador"
    return texto_avance(nombre, step, done, fichas)


async def cmd_avance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "📊 Tu avance se ve en privado, escríbeme directo 😊"
        )
        return
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    await update.message.reply_text(avance_text_for(update.effective_user.id))
    await send_menu_footer(update.message, update.effective_user.id)


# ---------------------------------------------------------------------------
# Resumen para Santiago (/resumen + envío nocturno automático)
# ---------------------------------------------------------------------------
def build_resumen_text(today=None) -> str:
    """Texto del resumen para Santiago (fecha en Ciudad de México)."""
    if today is None:
        today = datetime.datetime.now(ZoneInfo("America/Mexico_City")).date()
    texto = texto_resumen(
        load_fichas(),
        load_recruiters(),
        load_registered(),
        load_collection("drafts", {}),
        today,
    )
    if len(texto) > 4000:
        texto = texto[:3950] + "\n… (resumen recortado, hay más movimiento)"
    return texto


async def cmd_resumen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_santiago(update.effective_user.id):
        await update.message.reply_text("🔒 Ese comando es solo para Santiago.")
        return
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "📊 El resumen es en privado, escríbeme directo 😊"
        )
        return
    await update.message.reply_text(build_resumen_text())


def build_fichas_hoy_text(today=None, fichas=None) -> str:
    """🏭 Fichas enviadas hoy (CDMX), agrupadas por empresa."""
    if today is None:
        today = datetime.datetime.now(TZ_CDMX).date()
    hoy = [f for f in (load_fichas() if fichas is None else fichas)
           if ficha_fecha_cdmx(f) == today]
    if not hoy:
        return "🏭 Hoy todavía no hay fichas enviadas 😴"
    por_empresa: dict[str, list] = {}
    for f in hoy:
        por_empresa.setdefault(f.get("empresa") or "Sin empresa", []).append(f)
    lines = [f"🏭 Fichas de hoy por empresa ({len(hoy)} en total):", ""]
    for empresa in sorted(por_empresa):
        fs = por_empresa[empresa]
        lines.append(f"• {empresa}: {len(fs)}")
        for f in fs:
            detalle = str(f.get("nombre") or "Sin nombre")
            if f.get("puesto"):
                detalle += f" — {f['puesto']}"
            if f.get("reclutador"):
                detalle += f" · reclutador: {f['reclutador']}"
            if f.get("hora"):
                detalle += f" · {f['hora']}"
            if f.get("punto"):
                detalle += f" en {f['punto']}"
            lines.append(f"  – {detalle}")
    texto = "\n".join(lines)
    if len(texto) > 4000:
        texto = texto[:3950] + "\n… (lista recortada, hay más fichas)"
    return texto


async def cmd_fichas_hoy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_santiago(update.effective_user.id):
        await update.message.reply_text("🔒 Ese botón es solo para Santiago.")
        return
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "🏭 Las fichas de hoy se ven en privado, escríbeme directo 😊")
        return
    await update.message.reply_text(build_fichas_hoy_text())
    await send_menu_footer(update.message, update.effective_user.id)


async def cmd_diagnostico(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """🩺 Estado de Supabase para Santiago, sin URL ni clave."""
    if not is_santiago(update.effective_user.id):
        await update.message.reply_text("🔒 Ese comando es solo para Santiago.")
        return
    if update.effective_chat.type != "private":
        await update.message.reply_text("🩺 El diagnóstico es en privado 😊")
        return
    diag = supabase_diagnostic(probe_write=True)
    def _si_no(v):
        return "✅ sí" if v is True else ("❌ no" if v is False else "—")
    await update.message.reply_text(
        "🩺 Diagnóstico de memoria:\n"
        f"• Backend: {'Supabase ☁️' if diag['backend'] == 'supabase' else 'JSON local 📁'}\n"
        f"• Supabase configurado: {_si_no(diag['configured'])}\n"
        f"• Tipo de clave: {diag['key_role']}\n"
        f"• Lectura: {_si_no(diag['read_ok'])}\n"
        f"• Escritura: {_si_no(diag['write_ok'])}\n"
        f"• {diag['detail']}"
    )
    await send_menu_footer(update.message, update.effective_user.id)


async def _avisar_fin_capacitacion(context, user_id: int) -> bool:
    """Avisa a Santiago (en privado) que un reclutador terminó la
    capacitación. Devuelve True si se mandó. La marca en meta se pone
    solo tras mandar bien: si el envío falla, la próxima vez que el
    reclutador pulse 'Terminé' se reintenta. Nunca levanta
    excepciones."""
    if config.SANTIAGO_TELEGRAM_ID is None or is_santiago(user_id):
        return False
    try:
        nombre = recruiter_name(user_id) or "Un reclutador"
        await context.bot.send_message(
            chat_id=config.SANTIAGO_TELEGRAM_ID,
            text=f"🎓 {nombre} terminó la capacitación.",
        )
        set_meta(
            f"aviso_capacitacion_{user_id}",
            _hoy_cdmx_iso(),
        )
        return True
    except Exception:
        logger.warning("No se pudo avisar fin de capacitación.", exc_info=True)
        return False


async def maybe_send_nightly_resumen(bot, now=None) -> bool:
    """Envía el resumen nocturno a Santiago si toca y aún no se mandó
    hoy. El ping de /health de UptimeRobot (cada 5 min) es el reloj.
    La ventana es RESUMEN_HOUR:00–RESUMEN_HOUR:29: con 5 minutos
    (antes) el ping podía no caer nunca dentro de la ventana — el
    intervalo del monitor tiene fase fija y si no coincidía, el
    resumen no se mandaba ningún día. Con 30 minutos siempre cae
    algún ping, y la fecha guardada en meta evita mandarlo dos veces.
    Nunca levanta excepciones: /health no debe fallar por esto."""
    try:
        if bot is None or config.SANTIAGO_TELEGRAM_ID is None:
            return False
        tz = ZoneInfo("America/Mexico_City")
        if now is None:
            now = datetime.datetime.now(tz)
        elif now.tzinfo is None:
            now = now.replace(tzinfo=tz)
        now = now.astimezone(tz)
        if now.hour != config.RESUMEN_HOUR or now.minute >= 30:
            return False
        today = now.date()
        if get_meta("resumen_enviado") == today.isoformat():
            return False
        await bot.send_message(
            chat_id=config.SANTIAGO_TELEGRAM_ID,
            text=build_resumen_text(today),
        )
        set_meta("resumen_enviado", today.isoformat())
        logger.info("Resumen nocturno enviado (%s).", today.isoformat())
        return True
    except Exception:
        logger.warning("No se pudo mandar el resumen nocturno.", exc_info=True)
        return False


# Recordatorio de ficha a medias: solo si el borrador lleva 4+ horas
# sin tocarse, solo entre 08:00 y 21:00 (CDMX), una sola vez por
# versión del borrador.
FICHA_REMINDER_HOURS = 4
FICHA_REMINDER_START_HOUR = 8
FICHA_REMINDER_END_HOUR = 21


def _ficha_reminder_text(draft: dict) -> str:
    nombre = str((draft or {}).get("nombre") or "").strip()
    if nombre:
        return (
            f"👋 Te quedó una ficha a medias de {nombre} — ¿la terminamos? "
            "Toca 📋 Nueva ficha para seguir donde ibas."
        )
    return (
        "👋 Te quedó una ficha a medias — ¿la terminamos? "
        "Toca 📋 Nueva ficha para seguir donde ibas."
    )


async def maybe_send_ficha_reminders(bot, now=None) -> int:
    """Recuerda en privado a cada reclutador con un borrador de ficha
    parado 4+ horas. El ping de /health de UptimeRobot (cada 5 min)
    es el reloj, igual que el resumen nocturno. Solo entre 08:00 y
    21:00 (CDMX) y una vez por versión del borrador: la marca es la
    hora de la última actualización (meta ficha_actualizada_<id>), así
    que si el reclutador toca el borrador la marca cambia y se puede
    volver a recordar; si la ficha se envió, se canceló o se reinició
    ya no hay borrador y no se recuerda. Devuelve cuántos recordatorios
    se mandaron. Nunca levanta excepciones: /health no debe fallar
    por esto."""
    try:
        if bot is None:
            return 0
        tz = ZoneInfo("America/Mexico_City")
        if now is None:
            now = datetime.datetime.now(tz)
        elif now.tzinfo is None:
            now = now.replace(tzinfo=tz)
        now = now.astimezone(tz)
        if now.hour < FICHA_REMINDER_START_HOUR or now.hour >= FICHA_REMINDER_END_HOUR:
            return 0
        drafts = load_collection("drafts", {})
        # La meta se carga UNA vez: antes, cada borrador hacía 2
        # lecturas completas (ficha_actualizada + ficha_recordatorio)
        # por ping de /health, y con Supabase cada una es una
        # petición HTTP.
        meta = load_collection("meta", {})

        def _meta_val(clave: str) -> str | None:
            value = (meta or {}).get(clave)
            if isinstance(value, dict):
                value = value.get("valor")
            return value if isinstance(value, str) else None

        enviados = 0
        for uid_str, draft in (drafts or {}).items():
            try:
                if not draft or count_draft_fields(draft) == 0:
                    continue
                try:
                    uid = int(uid_str)
                except (TypeError, ValueError):
                    continue
                actualizada = _meta_val(f"ficha_actualizada_{uid}")
                if actualizada is None:
                    # Borrador de antes de este cambio (sin marca de
                    # hora): le pongo la hora actual como base y se
                    # podrá recordar en 4 horas.
                    stamp = now.astimezone(datetime.timezone.utc).isoformat()
                    set_meta(f"ficha_actualizada_{uid}", stamp)
                    meta[f"ficha_actualizada_{uid}"] = {"valor": stamp}
                    continue
                try:
                    ultima = datetime.datetime.fromisoformat(actualizada)
                except ValueError:
                    continue
                if ultima.tzinfo is None:
                    ultima = ultima.replace(tzinfo=datetime.timezone.utc)
                if (now - ultima) < datetime.timedelta(hours=FICHA_REMINDER_HOURS):
                    continue
                if _meta_val(f"ficha_recordatorio_{uid}") == actualizada:
                    continue
                await bot.send_message(
                    chat_id=uid, text=_ficha_reminder_text(draft)
                )
                set_meta(f"ficha_recordatorio_{uid}", actualizada)
                meta[f"ficha_recordatorio_{uid}"] = {"valor": actualizada}
                enviados += 1
                logger.info("Recordatorio de ficha a medias enviado a %s.", uid)
            except Exception:
                logger.warning(
                    "Recordatorio de ficha falló para %s.", uid_str, exc_info=True
                )
        return enviados
    except Exception:
        logger.warning(
            "No se pudieron mandar los recordatorios de ficha.", exc_info=True
        )
        return 0


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "¡Hola! 👋 Soy el asistente de Grupo Master RH. Escríbeme en privado "
            "para capacitarte, preguntar o mandar fichas."
        )
        return
    if is_santiago(user.id):
        await update.message.reply_text(
            santiago_menu_text(),
            reply_markup=main_menu_keyboard(),
        )
        await update.message.reply_text(
            "👇 Estos botones siempre están abajo, tócalos cuando quieras.",
            reply_markup=reply_keyboard(user.id),
        )
        return
    if not is_allowed(user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    nombre = recruiter_name(user.id) or (user.first_name or "reclutador")
    await update.message.reply_text(
        main_menu_text(nombre), reply_markup=main_menu_keyboard()
    )
    await update.message.reply_text(
        "👇 Estos botones siempre están abajo, tócalos cuando quieras.",
        reply_markup=reply_keyboard(user.id),
    )


async def cmd_miid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await update.message.reply_text(
        f"Tu ID de Telegram es: `{user.id}`\n"
        "Pásaselo a Santiago para que te registre.",
        parse_mode="Markdown",
    )


async def cmd_ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type != "private":
        return
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    await update.message.reply_text(AYUDA_TEXT)
    await send_menu_footer(update.message, update.effective_user.id)


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    _cancel_active_conversations(update)
    if not is_allowed(update.effective_user.id):
        await query.message.reply_text(NOT_REGISTERED_TEXT)
        return
    action = query.data.split(":", 1)[1]
    if action == "cap":
        await start_training(update, context, query)
    elif action == "avance":
        await query.edit_message_text(
            avance_text_for(update.effective_user.id),
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("⬅️ Menú principal", callback_data="menu:main")]]
            ),
        )
        await send_menu_footer(query.message, update.effective_user.id)
    elif action == "ayuda":
        await update.effective_message.reply_text(AYUDA_TEXT)
        await send_menu_footer(update.effective_message, update.effective_user.id)
    elif action == "ofrezco":
        state = await ofrezco_start(update, context)
        _record_conversation_state(_OFREZCO_CONV, update, state)
    elif action == "fichashoy":
        await cmd_fichas_hoy(update, context)
    elif action == "vac":
        await query.edit_message_text(
            VACANTES_INTRO, reply_markup=companies_keyboard()
        )
    elif action == "main":
        user = update.effective_user
        if is_santiago(user.id):
            await query.edit_message_text(
                santiago_menu_text(), reply_markup=main_menu_keyboard()
            )
        else:
            nombre = recruiter_name(user.id) or (user.first_name or "reclutador")
            await query.edit_message_text(
                main_menu_text(nombre), reply_markup=main_menu_keyboard()
            )


# ---------------------------------------------------------------------------
# Vacantes: una página por empresa (prestaciones, horarios, nómina).
# Sin rutas ni puntos de reclutamiento.
# ---------------------------------------------------------------------------
async def cmd_vacantes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "🏭 Las vacantes se ven en privado, escríbeme directo 😊"
        )
        return
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    await update.message.reply_text(
        VACANTES_INTRO, reply_markup=companies_keyboard()
    )


async def vacantes_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_allowed(update.effective_user.id):
        await query.message.reply_text(NOT_REGISTERED_TEXT)
        return
    _cancel_active_conversations(update)
    if query.data == "vac:list":
        await query.edit_message_text(VACANTES_INTRO, reply_markup=companies_keyboard())
        return
    if query.data.startswith("agency:"):
        agencia = query.data.split(":", 1)[1]
        await query.edit_message_text(
            f"{EMOJI_AGENCIA.get(agencia, '🏢')} {agencia} — elige empresa 👇", reply_markup=agency_keyboard(agencia))
        return
    clave = query.data.split(":")[1]
    page = COMPANY_PAGES.get(clave)
    if page is None:
        await query.edit_message_text(VACANTES_INTRO, reply_markup=companies_keyboard())
        return
    texto_tarjeta = (
        f"{page['title']}\n\n{page['text']}\n\n{PAPELERIA_GENERAL}\n\n"
        f"{QUE_DECIR_TEXT}\n\n{NO_PROMETER_TEXT}\n\n{CHECKLIST_CITA_TEXT}"
        + _seccion_texto_sugerido(clave))
    await query.edit_message_text(
        texto_tarjeta,
        reply_markup=company_back_keyboard(clave),
        entities=_entidad_copiable(
            texto_tarjeta, texto_sugerido_candidato(clave)),
    )


# ---------------------------------------------------------------------------
# Admin: /registrar
# ---------------------------------------------------------------------------
async def cmd_registrar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_santiago(user.id):
        await update.message.reply_text("🔒 Ese comando es solo para Santiago.")
        return
    if len(context.args) < 1 or not context.args[0].isdigit():
        await update.message.reply_text(
            "Uso: /registrar <id de Telegram> [nombre]\n"
            "El reclutador te pasa su ID con /miid."
        )
        return
    target_id = context.args[0]
    nombre = " ".join(context.args[1:]) if len(context.args) > 1 else ""
    reg = load_registered()
    anterior = reg.get(target_id) or {}
    # Sin nombre nuevo, se conserva el que ya tenía: re-registrar sin
    # nombre borraba el nombre y el reclutador quedaba bloqueado en
    # /ficha ("usa /registrarme primero").
    if not nombre:
        nombre = str(anterior.get("nombre") or "")
    reg[target_id] = {
        "nombre": nombre,
        "username": str(anterior.get("username") or ""),
        "registrado_en": _hoy_cdmx_iso(),
    }
    save_collection("registered", reg)
    await update.message.reply_text(
        f"Listo: {target_id} ya puede usar el bot"
        + (f" ({nombre})" if nombre else "")
        + ".\nDile que me escriba y use /registrarme para dejar sus datos "
        "de nómina."
    )


# ---------------------------------------------------------------------------
# Registro de reclutador (/registrarme)
# ---------------------------------------------------------------------------
async def _entry_message(update: Update):
    """Mensaje al que responder, funcione por comando o por botón."""
    if update.callback_query:
        await update.callback_query.answer()
        return update.callback_query.message
    return update.message


async def reg_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.effective_chat.type != "private":
        return ConversationHandler.END
    _cancel_active_conversations(update)
    msg = await _entry_message(update)
    if not is_allowed(update.effective_user.id):
        await msg.reply_text(NOT_REGISTERED_TEXT)
        return ConversationHandler.END
    context.user_data["reg"] = {}
    await msg.reply_text(
        "¡Vamos a registrarte para nómina! 📝 Te pido 3 datos, uno por uno.\n\n"
        "1️⃣ de 3 · ¿Cuál es tu nombre completo? 😊"
    )
    return REG_NOMBRE


async def reg_nombre(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_nombre(text):
        await update.message.reply_text(
            "🤔 Ese nombre no me suena completo. Escríbeme tu nombre completo, "
            "nombre y apellidos."
        )
        return REG_NOMBRE
    context.user_data.setdefault("reg", {})["nombre"] = text
    await update.message.reply_text(
        "2️⃣ de 3 · ¿Cuál es tu número de cuenta o CLABE para pagarte? 💳\n"
        "(Solo dígitos, sin espacios.)"
    )
    return REG_CUENTA


async def reg_cuenta(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_cuenta(text):
        await update.message.reply_text(
            "🤔 Ese número no me cuadra: la cuenta o CLABE son de 10 a 18 dígitos. "
            "Escríbelo de nuevo, solo números."
        )
        return REG_CUENTA
    context.user_data.setdefault("reg", {})["cuenta"] = "".join(c for c in text if c.isdigit())
    await update.message.reply_text("3️⃣ de 3 · ¿En qué ciudad vives actualmente? 📍")
    return REG_CIUDAD


async def reg_ciudad(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_ciudad(text):
        await update.message.reply_text(
            "🤔 No te entendí. ¿En qué ciudad vives? Por ejemplo: Apodaca."
        )
        return REG_CIUDAD
    context.user_data.setdefault("reg", {})["ciudad"] = text
    reg = context.user_data["reg"]
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Confirmar", callback_data="reg:confirm")],
            [InlineKeyboardButton("✏️ Empezar de nuevo", callback_data="reg:restart")],
            [InlineKeyboardButton("❌ Cancelar", callback_data="reg:cancel")],
        ]
    )
    await update.message.reply_text(
        "👀 Revisa tus datos:\n\n"
        f"👤 Nombre: {reg['nombre']}\n"
        f"💳 Cuenta/CLABE: {reg['cuenta']}\n"
        f"📍 Ciudad: {reg['ciudad']}\n\n"
        "¿Están bien? 😊",
        reply_markup=keyboard,
    )
    return REG_CONFIRMAR


async def reg_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    action = query.data.split(":", 1)[1]
    user = update.effective_user
    if not is_allowed(user.id):
        # Teclado viejo de alguien que ya no está registrado: no se
        # registra solo ni se avisa a Santiago.
        await query.edit_message_text(NOT_REGISTERED_TEXT)
        return ConversationHandler.END
    if action == "restart":
        context.user_data["reg"] = {}
        await query.edit_message_text(
            "Va de nuevo 🔁\n\n1️⃣ de 3 · ¿Cuál es tu nombre completo? 😊"
        )
        return REG_NOMBRE
    if action == "cancel":
        context.user_data.pop("reg", None)
        await query.edit_message_text("❌ Cancelado, no guardé nada.")
        return ConversationHandler.END
    # confirm
    reg = context.user_data.get("reg", {})
    if not reg.get("nombre") or not reg.get("cuenta"):
        await query.edit_message_text(
            "🙂 Ese registro ya venció. Usa /registrarme para hacerlo de nuevo.")
        return ConversationHandler.END
    recs = load_recruiters()
    # Se fusiona con el registro que ya tenía: re-registrarse para
    # cambiar la CLABE borraba el avance de la capacitación
    # (training_step, capacitacion, capacitacion_en).
    recs[str(user.id)] = {
        **(recs.get(str(user.id)) or {}),
        **reg,
        "username": user.username or "",
        "registrado_en": _hoy_cdmx_iso(),
    }
    save_recruiters(recs)
    registered = load_registered()
    if str(user.id) in registered:
        registered[str(user.id)]["nombre"] = reg.get("nombre", "")
        save_collection("registered", registered)
    context.user_data.pop("reg", None)
    await query.edit_message_text(
        "🎉 ¡Listo! Ya quedaste registrado. Santiago ya tiene tus datos para "
        "nómina."
    )
    if query.message is not None:
        await send_menu_footer(
            query.message, user.id, "Empieza por la capacitación 🎓"
        )
    if config.SANTIAGO_TELEGRAM_ID:
        try:
            await context.bot.send_message(
                chat_id=config.SANTIAGO_TELEGRAM_ID,
                text=(
                    "🆕 Nuevo reclutador registrado:\n"
                    f"Nombre: {reg.get('nombre', '')}\n"
                    f"Cuenta/CLABE: {reg.get('cuenta', '')}\n"
                    f"Ciudad: {reg.get('ciudad', '')}\n"
                    f"Telegram: @{user.username or 'sin usuario'} (id {user.id})"
                ),
            )
        except Exception:
            pass
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# Capacitación
# ---------------------------------------------------------------------------
def training_keyboard(step: int) -> InlineKeyboardMarkup:
    if step < len(TRAINING_STEPS) - 1:
        return InlineKeyboardMarkup(
            [[InlineKeyboardButton("Siguiente ➡️", callback_data=f"train:next:{step + 1}")]]
        )
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("✅ Terminé la capacitación", callback_data="train:done")]]
    )


def training_text(step: int) -> str:
    s = TRAINING_STEPS[step]
    return f"{s['title']}\n\n{s['text']}"


async def start_training(update, context, query=None) -> None:
    target = query.message if query else update.message
    user = update.effective_user
    recs = load_recruiters()
    rec = recs.get(str(user.id)) or {}
    done = rec.get("capacitacion") == "completa"
    step = get_training_step(user.id)
    # Un paso guardado fuera de rango (dato corrupto) nunca debe
    # romper el texto del paso.
    step = max(0, min(step, len(TRAINING_STEPS) - 1))
    if done:
        await target.reply_text(
            "🎓 Ya terminaste la capacitación. Te la repaso desde el inicio, "
            "por si quieres repasar algún paso."
        )
        step = 0
    elif step > 0:
        await target.reply_text(
            f"📚 Vas en el paso {step + 1} de 12, seguimos ahí 💪"
        )
    else:
        step = 0
    await target.reply_text(training_text(step), reply_markup=training_keyboard(step))


async def cmd_capacitacion(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "🎓 La capacitación es en privado, escríbeme directo 😊"
        )
        return
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    await start_training(update, context)


async def train_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    parts = query.data.split(":")
    user = update.effective_user
    if not is_allowed(user.id):
        # Teclado viejo de alguien que ya no está registrado: no
        # avanza la capacitación ni avisa a Santiago.
        await query.edit_message_text(NOT_REGISTERED_TEXT)
        return
    if len(parts) > 1 and parts[1] == "done":
        recs = load_recruiters()
        rec = recs.get(str(user.id), {})
        # Aviso a Santiago una sola vez: si ya estaba completa o ya se
        # avisó, un segundo 'Terminé' (o repasar y terminar de nuevo)
        # no vuelve a avisar.
        ya_completa = rec.get("capacitacion") == "completa"
        ya_avisado = get_meta(f"aviso_capacitacion_{user.id}") is not None
        rec["capacitacion"] = "completa"
        # Fecha en CDMX, no del servidor (UTC): el resumen compara
        # con la fecha de hoy en CDMX, y terminar a las 19:00 CDMX
        # quedaba registrado como "mañana".
        rec["capacitacion_en"] = _hoy_cdmx_iso()
        rec["training_step"] = 12
        recs[str(user.id)] = rec
        save_recruiters(recs)
        await query.edit_message_text(
            "🎉 ¡Listo! Terminaste la capacitación 🎓\n\n"
            "Recuerda el protocolo: publica, únete a grupos, informa, valida, "
            "captura la ficha, confirma asistencia, recuerda por quién va y da "
            "seguimiento hasta tu pago. Si te queda alguna duda, pregúntame "
            "aquí mismo."
        )
        if query.message is not None:
            await send_menu_footer(query.message, user.id)
        if not ya_completa and not ya_avisado:
            await _avisar_fin_capacitacion(context, user.id)
        return
    # Un botón viejo o manipulado con un paso fuera de rango no debe
    # romper el handler: se limita al último paso.
    try:
        step = int(parts[2])
    except (IndexError, ValueError):
        step = 0
    step = max(0, min(step, len(TRAINING_STEPS) - 1))
    set_training_step(user.id, step)
    await query.edit_message_text(
        training_text(step), reply_markup=training_keyboard(step)
    )


# ---------------------------------------------------------------------------
# Ficha de candidato (/ficha) — la llena el RECLUTADOR, no el candidato.
# ---------------------------------------------------------------------------
def _ficha(context) -> dict:
    """Ficha en curso; nunca KeyError con botones viejos tras cancelar."""
    return context.user_data.setdefault("ficha", {})


def _save_ficha_draft(update, context) -> None:
    """Guarda el borrador de la ficha (corto plazo) tras cada dato."""
    ficha = context.user_data.get("ficha")
    if ficha:
        save_draft(update.effective_user.id, ficha)
        # Marca de última actividad del borrador (recordatorio de
        # ficha a medias): cada dato nuevo reinicia el conteo de 4
        # horas, y como la marca cambia, un borrador ya recordado se
        # puede volver a recordar si se vuelve a quedar parado.
        set_meta(
            f"ficha_actualizada_{update.effective_user.id}",
            datetime.datetime.now(datetime.timezone.utc).isoformat(),
        )


# Preguntas de la ficha: una por una, con ejemplo para que nadie se pierda.
FICHA_PROMPTS = {
    FICHA_NOMBRE: "1 de 10 · 👤 Nombre completo del candidato\nEjemplo: María López García",
    FICHA_EDAD: "2 de 10 · 🎂 ¿Qué edad tiene?\nEjemplo: 25",
    FICHA_TELEFONO: "3 de 10 · 📱 Teléfono / WhatsApp del candidato\nEjemplo: 81 1234 5678",
    FICHA_COLONIA: "4 de 10 · 📍 ¿En qué colonia y municipio vive?\nEjemplo: Pueblo Nuevo, Apodaca",
    FICHA_EMPRESA: "5 de 10 · 🏭 ¿Para qué empresa es la entrevista? Toca una 👇",
    FICHA_FECHA: "7 de 10 · 📅 ¿Qué fecha es la entrevista?\nEjemplo: 05/12 (día/mes)",
    FICHA_HORA_MANUAL: "9 de 10 · ⏰ ¿A qué hora es la cita?\nEjemplo: 9:30",
    FICHA_LIDER: "10 de 10 · 👑 ¿Quién es el líder de este candidato?\nEjemplo: Nidia Ramírez. Si no hay líder, escribe «no».",
}

# A qué paso regresa el botón Volver de cada paso.
_FICHA_BACK = {
    FICHA_EDAD: FICHA_NOMBRE,
    FICHA_TELEFONO: FICHA_EDAD,
    FICHA_COLONIA: FICHA_TELEFONO,
    FICHA_EMPRESA: FICHA_COLONIA,
    FICHA_PUESTO: FICHA_EMPRESA,
    FICHA_FECHA: FICHA_PUESTO,
    FICHA_HORA: FICHA_FECHA,
    FICHA_PUNTO: FICHA_FECHA,
    FICHA_HORA_MANUAL: FICHA_PUNTO,
    FICHA_LIDER: FICHA_PUNTO,
}


def _back_row(state: int) -> list:
    """Fila con botón Volver para el paso `state` (vacía en el primero)."""
    target = _FICHA_BACK.get(state)
    if target is None:
        return []
    return [InlineKeyboardButton("⬅️ Volver", callback_data=f"ficha:back:{target}")]


def _back_keyboard(state: int) -> InlineKeyboardMarkup | None:
    row = _back_row(state)
    return InlineKeyboardMarkup([row]) if row else None


async def _show_ficha_summary(msg, context) -> int:
    """Resumen final: Confirmar / Corregir antes de enviar."""
    ficha = format_ficha(context.user_data.get("ficha", {}))
    await msg.reply_text(
        f"👀 ¡Ya casi! Revisa que todo esté bien:\n\n{ficha}\n\n"
        "¿La mando a Santiago? 📨",
        reply_markup=_confirm_keyboard(),
    )
    return FICHA_CONFIRMAR


async def _finish_edit(msg, update, context) -> int | None:
    """Si se estaba corrigiendo un dato, regresa al resumen final.
    Devuelve None si no era corrección (flujo normal)."""
    if not context.user_data.pop("ficha_editing", None):
        return None
    _save_ficha_draft(update, context)
    await msg.reply_text("✅ ¡Dato corregido!")
    return await _show_ficha_summary(msg, context)


async def _prompt_ficha_step(msg, context, state: int) -> int:
    """Vuelve a preguntar un paso (botón Volver o Corregir)."""
    ficha = context.user_data.get("ficha", {})
    if state == FICHA_EMPRESA:
        await msg.reply_text(FICHA_PROMPTS[state],
                             reply_markup=_empresa_keyboard())
        return FICHA_EMPRESA
    if state == FICHA_PUESTO:
        await msg.reply_text(
            f"🏭 Empresa: {ficha.get('empresa')}\n\n6 de 10 · 💼 ¿Qué puesto? Toca uno 👇",
            reply_markup=_puesto_keyboard(ficha.get("empresa") or ""))
        return FICHA_PUESTO
    if state == FICHA_PUNTO:
        return await _pedir_punto_y_hora(msg, context)
    if state == FICHA_CONFIRMAR:
        return await _show_ficha_summary(msg, context)
    await msg.reply_text(FICHA_PROMPTS[state],
                         reply_markup=_back_keyboard(state))
    return state


async def ficha_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Botón Volver: regresa un paso sin borrar lo ya capturado."""
    query = update.callback_query
    await query.answer()
    try:
        target = int(query.data.split(":")[2])
    except (IndexError, ValueError):
        target = FICHA_NOMBRE
    if target not in (FICHA_NOMBRE, FICHA_EDAD, FICHA_TELEFONO,
                      FICHA_COLONIA, FICHA_EMPRESA, FICHA_PUESTO,
                      FICHA_FECHA, FICHA_HORA, FICHA_PUNTO,
                      FICHA_HORA_MANUAL, FICHA_LIDER, FICHA_CONFIRMAR):
        target = FICHA_NOMBRE
    context.user_data.setdefault("ficha", {})
    context.user_data.pop("ficha_editing", None)
    return await _prompt_ficha_step(query.message, context, target)


def _empresa_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for agencia, claves in AGENCIAS.items():
        rows.append([InlineKeyboardButton(
            f"{EMOJI_EMPRESA.get(c, '🏭')} {EMPRESAS[c]['nombre']} ({agencia})",
            callback_data=f"ficha:empresa:{c}") for c in claves])
    rows.append(_back_row(FICHA_EMPRESA))
    return InlineKeyboardMarkup(rows)


def _puesto_keyboard(empresa: str) -> InlineKeyboardMarkup:
    puestos: list[str] = []
    for _clave, (nombre, ps) in FICHA_EMPRESAS.items():
        if nombre == empresa:
            puestos = ps
            break
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(f"💼 {p}", callback_data=f"ficha:puesto:{p}")]
            for p in puestos
        ] + [_back_row(FICHA_PUESTO)]
    )


def _clave_empresa(ficha) -> str:
    return CLAVE_POR_NOMBRE.get(ficha.get("empresa") or "", "")


async def _pedir_punto_y_hora(msg, context) -> int:
    """Tras la fecha: sugiere punto+hora según empresa/colonia."""
    ficha = _ficha(context)
    clave = _clave_empresa(ficha)
    sug = suggest_point(clave, ficha.get("colonia") or "")
    if sug:
        context.user_data["ficha_sugerencia"] = sug
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Confirmar este punto", callback_data="ficha:punto:confirm")],
            [InlineKeyboardButton("✏️ Escribir otro punto", callback_data="ficha:punto:otro")],
            _back_row(FICHA_PUNTO),
        ])
        await msg.reply_text(
            "8 y 9 de 10 · 📍 Punto y hora de la cita (sugerido según su colonia):\n\n"
            + texto_sugerencia(sug) + "\n\n¿Confirmo este punto?",
            reply_markup=keyboard)
        return FICHA_PUNTO
    e = EMPRESAS.get(clave, {})
    if e.get("cita_horas"):
        return await _pedir_hora(msg, context)
    context.user_data["ficha_manual_punto"] = True
    await msg.reply_text(
        f"8 de 10 · 📍 Punto de cita de {ficha.get('empresa')}: "
        f"{e.get('cita_punto') or 'se confirma con Santiago'}.\n"
        "Escríbeme el punto exacto confirmado (no inventes parada 🙂):",
        reply_markup=_back_keyboard(FICHA_PUNTO))
    return FICHA_PUNTO


async def _pedir_hora(msg, context=None) -> int:
    ficha = (context.user_data.get("ficha") or {}) if context else {}
    clave = _clave_empresa(ficha)
    horas = EMPRESAS.get(clave, {}).get("cita_horas") or ["9:00", "10:00"]
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton(f"⏰ {h} a. m.", callback_data=f"ficha:hora:{h}")
        for h in horas], _back_row(FICHA_HORA)])
    await msg.reply_text("8 de 10 · ⏰ ¿A qué hora es la cita? Toca una 👇", reply_markup=keyboard)
    return FICHA_HORA


async def _pedir_punto(msg, context) -> int:
    ficha = _ficha(context)
    clave = _clave_empresa(ficha)
    e = EMPRESAS.get(clave, {})
    punto = e.get("cita_punto")
    if punto and clave in ("NIDEC", "LENOVO", "PANDUIT", "DALTILE", "ASPEN"):
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(punto[:60], callback_data="ficha:punto:fijo")],
            [InlineKeyboardButton("✏️ Escribir otro punto", callback_data="ficha:punto:otro")],
            _back_row(FICHA_PUNTO),
        ])
        await msg.reply_text(
            f"9 de 10 · 📍 ¿Punto de encuentro?\nOficial: {punto}.",
            reply_markup=keyboard)
        return FICHA_PUNTO
    context.user_data["ficha_manual_punto"] = True
    await msg.reply_text(
        "9 de 10 · 📍 Escríbeme el punto exacto confirmado\nEjemplo: OXXO de la rotonda",
        reply_markup=_back_keyboard(FICHA_PUNTO))
    return FICHA_PUNTO


def _confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Confirmar y enviar a Santiago", callback_data="ficha:confirm")],
            [InlineKeyboardButton("✏️ Corregir un dato", callback_data="ficha:corregir")],
            [InlineKeyboardButton("🔁 Empezar de nuevo", callback_data="ficha:restart")],
            [InlineKeyboardButton("❌ Cancelar", callback_data="ficha:cancel")],
        ]
    )


async def _resume_ficha(msg, update, context) -> int:
    """Retoma el borrador de ficha donde iba, sin volver a pedir los
    datos ya dados. Devuelve el estado en el que queda la conversación."""
    ficha = _ficha(context)
    resumen = draft_summary(ficha)
    if resumen:
        await msg.reply_text(f"👋 Seguimos donde ibas. Ya tengo: {resumen}.")
    missing = next_missing_field(ficha)
    if missing is None:
        return await _show_ficha_summary(msg, context)
    if missing == "nombre":
        return await _prompt_ficha_step(msg, context, FICHA_NOMBRE)
    if missing == "edad":
        return await _prompt_ficha_step(msg, context, FICHA_EDAD)
    if missing == "telefono":
        return await _prompt_ficha_step(msg, context, FICHA_TELEFONO)
    if missing == "colonia":
        return await _prompt_ficha_step(msg, context, FICHA_COLONIA)
    if missing == "empresa":
        return await _prompt_ficha_step(msg, context, FICHA_EMPRESA)
    if missing == "puesto":
        return await _prompt_ficha_step(msg, context, FICHA_PUESTO)
    if missing == "fecha":
        return await _prompt_ficha_step(msg, context, FICHA_FECHA)
    if missing == "punto_hora":
        if not ficha.get("punto") and not ficha.get("hora"):
            return await _pedir_punto_y_hora(msg, context)
        if not ficha.get("punto"):
            return await _pedir_punto(msg, context)
        return await _prompt_ficha_step(msg, context, FICHA_HORA_MANUAL)
    return await _prompt_ficha_step(msg, context, FICHA_LIDER)


async def ficha_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.effective_chat.type != "private":
        return ConversationHandler.END
    _cancel_active_conversations(update)
    msg = await _entry_message(update)
    if not is_allowed(update.effective_user.id):
        await msg.reply_text(NOT_REGISTERED_TEXT)
        return ConversationHandler.END
    if not recruiter_name(update.effective_user.id):
        await msg.reply_text(
            "Antes de mandar fichas necesito tus datos. Usa /registrarme "
            "primero (nombre, cuenta o CLABE y ciudad)."
        )
        return ConversationHandler.END
    preset = None
    if update.callback_query and (update.callback_query.data or "").startswith("fichaauto:"):
        preset = update.callback_query.data.split(":", 1)[1]
        if preset not in EMPRESAS:
            preset = None
    draft = load_draft(update.effective_user.id)
    # Agendar ficha desde el filtro: precarga edad/colonia exactas y
    # puesto que aplica (Panduit Planta 2/3). Un borrador de OTRA
    # empresa no debe secuestrar la cita que se acaba de agendar.
    _res = context.user_data.get("ofrezco_result") or {}
    _filtros = _res.get("filtros") or {}
    _precarga = {}
    if preset and preset in (_res.get("claves") or []):
        if _filtros.get("edad_exacta"):
            _precarga["edad"] = str(_filtros["edad_exacta"])
        if _filtros.get("colonia_exacta"):
            _precarga["colonia"] = _filtros["colonia_exacta"]
        _puesto = puesto_sugerido(preset, _filtros.get("experiencia"),
                                  _filtros.get("turno"))
        if _puesto:
            _precarga["puesto"] = _puesto
        if draft and CLAVE_POR_NOMBRE.get(draft.get("empresa") or "") != preset:
            draft = None
    context.user_data.pop("ficha_manual_punto", None)
    context.user_data.pop("ficha_sugerencia", None)
    context.user_data.pop("ficha_editing", None)
    if draft:
        # Retoma el borrador: nunca se vuelve a pedir un dato ya dado.
        context.user_data["ficha"] = {
            **_precarga,
            **draft,
            "reclutador": recruiter_name(update.effective_user.id),
        }
        if preset:
            context.user_data["ficha"]["empresa"] = EMPRESAS[preset]["nombre"]
            for _k, _v in _precarga.items():
                context.user_data["ficha"].setdefault(_k, _v)
        return await _resume_ficha(msg, update, context)
    context.user_data["ficha"] = {
        "reclutador": recruiter_name(update.effective_user.id)
    }
    if preset:
        context.user_data["ficha"]["empresa"] = EMPRESAS[preset]["nombre"]
        context.user_data["ficha"].update(_precarga)
        _save_ficha_draft(update, context)
    await msg.reply_text(
        "📋 ¡Vamos a armar la ficha de tu candidato"
        + (f" para {EMPRESAS[preset]['nombre']}" if preset else "")
        + ". Te pido los datos uno por uno, sin prisa 😊\n\n"
        + FICHA_PROMPTS[FICHA_NOMBRE]
    )
    return FICHA_NOMBRE


async def ficha_nombre(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_nombre(text):
        await update.message.reply_text(
            "🙂 Casi: me falta el nombre completo.\n"
            "Ejemplo: María López García"
        )
        return FICHA_NOMBRE
    _ficha(context)["nombre"] = text
    _save_ficha_draft(update, context)
    done = await _finish_edit(update.message, update, context)
    if done is not None:
        return done
    if context.user_data["ficha"].get("edad"):
        return await _prompt_ficha_step(update.message, context, FICHA_TELEFONO)
    return await _prompt_ficha_step(update.message, context, FICHA_EDAD)


async def ficha_edad(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_edad(text):
        await update.message.reply_text(
            "🙂 La edad va solo con número, entre 18 y 70.\nEjemplo: 25",
            reply_markup=_back_keyboard(FICHA_EDAD))
        return FICHA_EDAD
    _ficha(context)["edad"] = "".join(c for c in text if c.isdigit())
    _save_ficha_draft(update, context)
    done = await _finish_edit(update.message, update, context)
    if done is not None:
        return done
    return await _prompt_ficha_step(update.message, context, FICHA_TELEFONO)


async def ficha_telefono(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_telefono(text):
        await update.message.reply_text(
            "🙂 Ese teléfono no me cuadra: son 10 dígitos.\n"
            "Ejemplo: 81 1234 5678",
            reply_markup=_back_keyboard(FICHA_TELEFONO))
        return FICHA_TELEFONO
    _ficha(context)["telefono"] = text
    _save_ficha_draft(update, context)
    done = await _finish_edit(update.message, update, context)
    if done is not None:
        return done
    if context.user_data["ficha"].get("colonia"):
        if context.user_data["ficha"].get("empresa") and context.user_data["ficha"].get("puesto"):
            return await _prompt_ficha_step(update.message, context, FICHA_FECHA)
        if context.user_data["ficha"].get("empresa"):
            return await _prompt_ficha_step(update.message, context, FICHA_PUESTO)
    return await _prompt_ficha_step(update.message, context, FICHA_COLONIA)


async def ficha_colonia(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if len(text) < 3:
        await update.message.reply_text(
            "🙂 Me falta la colonia.\nEjemplo: Pueblo Nuevo, Apodaca",
            reply_markup=_back_keyboard(FICHA_COLONIA))
        return FICHA_COLONIA
    _ficha(context)["colonia"] = text
    _save_ficha_draft(update, context)
    if context.user_data.get("ficha_editing") == "colonia":
        # La colonia cambió: el punto sugerido puede ser otro.
        context.user_data["ficha"].pop("punto", None)
        context.user_data["ficha"].pop("hora", None)
        context.user_data.pop("ficha_sugerencia", None)
        await update.message.reply_text(
            "✅ Colonia corregida. Revisemos el punto de la cita 👇")
        return await _pedir_punto_y_hora(update.message, context)
    empresa = context.user_data["ficha"].get("empresa")
    if empresa and context.user_data["ficha"].get("puesto"):
        return await _prompt_ficha_step(update.message, context, FICHA_FECHA)
    if empresa:
        return await _prompt_ficha_step(update.message, context, FICHA_PUESTO)
    return await _prompt_ficha_step(update.message, context, FICHA_EMPRESA)


FICHA_EMPRESAS = {c: (e["nombre"], e["puestos"]) for c, e in EMPRESAS.items()}


async def ficha_empresa_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    clave = query.data.split(":")[2]
    entrada = FICHA_EMPRESAS.get(clave)
    if entrada is None:
        # Botón viejo o desconocido: se vuelve a pedir la empresa sin
        # romper el flujo ni guardar una empresa inválida.
        await query.edit_message_text(
            "🏭 Elige una empresa 👇",
            reply_markup=_empresa_keyboard(),
        )
        return FICHA_EMPRESA
    nombre, puestos = entrada
    if context.user_data.get("ficha_editing") == "empresa":
        _ficha(context).pop("punto", None)
        _ficha(context).pop("hora", None)
        context.user_data.pop("ficha_sugerencia", None)
    _ficha(context)["empresa"] = nombre
    _save_ficha_draft(update, context)
    await query.edit_message_text(
        f"🏭 Empresa: {nombre}\n\n6 de 10 · 💼 ¿Qué puesto? Toca uno 👇",
        reply_markup=_puesto_keyboard(nombre),
    )
    return FICHA_PUESTO


async def ficha_puesto_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    puesto = query.data.split(":")[2]
    empresa = context.user_data["ficha"].get("empresa") or ""
    # Un botón viejo de otra ficha (otra empresa) no puede colar un
    # puesto que no es de esta empresa: se vuelve a pedir el puesto.
    _puestos_validos: list[str] = []
    for _clave, (nombre, ps) in FICHA_EMPRESAS.items():
        if nombre == empresa:
            _puestos_validos = ps
            break
    if puesto not in _puestos_validos:
        await query.edit_message_text(
            f"Ese puesto no es de {empresa or 'esa empresa'}, elige de nuevo:",
            reply_markup=_puesto_keyboard(empresa),
        )
        return FICHA_PUESTO
    _ficha(context)["puesto"] = puesto
    _save_ficha_draft(update, context)
    if context.user_data.get("ficha_editing") in ("puesto", "empresa"):
        done = await _finish_edit(query.message, update, context)
        if done is not None:
            return done
    await query.edit_message_text(
        f"💼 Puesto: {puesto}\n\n" + FICHA_PROMPTS[FICHA_FECHA],
        reply_markup=_back_keyboard(FICHA_FECHA),
    )
    return FICHA_FECHA


async def ficha_fecha(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_fecha(text):
        await update.message.reply_text(
            "🙂 La fecha va día/mes.\nEjemplo: 05/12",
            reply_markup=_back_keyboard(FICHA_FECHA))
        return FICHA_FECHA
    _hoy = datetime.datetime.now(TZ_CDMX).date()
    _f = _fecha_ficha(text, _hoy)
    if _f is not None and _f < _hoy:
        await update.message.reply_text(
            "🙂 Esa fecha ya pasó. Dame la fecha de la cita, día/mes.\nEjemplo: 05/12",
            reply_markup=_back_keyboard(FICHA_FECHA))
        return FICHA_FECHA
    _ficha(context)["fecha"] = text
    _save_ficha_draft(update, context)
    done = await _finish_edit(update.message, update, context)
    if done is not None:
        return done
    return await _pedir_punto_y_hora(update.message, context)


async def ficha_hora_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    hora = query.data.split(":", 2)[2]
    _ficha(context)["hora"] = hora + " a. m."
    _save_ficha_draft(update, context)
    if context.user_data.get("ficha_editing") == "hora":
        done = await _finish_edit(query.message, update, context)
        if done is not None:
            return done
    return await _pedir_punto(query.message, context)


async def ficha_punto_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    action = query.data.split(":")[2]
    ficha = _ficha(context)
    clave = _clave_empresa(ficha)
    if action == "confirm":
        sug = context.user_data.get("ficha_sugerencia") or suggest_point(
            clave, ficha.get("colonia") or "")
        if not sug:
            context.user_data["ficha_manual_punto"] = True
            await query.edit_message_text("📍 Escríbeme el punto exacto confirmado:")
            return FICHA_PUNTO
        ficha["punto"] = sug["punto"]
        ficha["hora"] = sug["cita"] + " a. m."
    elif action == "fijo":
        ficha["punto"] = EMPRESAS.get(clave, {}).get("cita_punto") or ""
        if not ficha["punto"]:
            return await _pedir_punto(query.message, context)
    elif action == "otro":
        context.user_data["ficha_manual_punto"] = True
        _save_ficha_draft(update, context)
        await query.edit_message_text("📍 Escríbeme el punto exacto confirmado:")
        return FICHA_PUNTO
    elif action == "autozone" and clave in ("NIDEC", "DALTILE"):
        ficha["punto"] = "AutoZone del centro de Apodaca"
    else:
        return await _pedir_punto_y_hora(query.message, context)
    _save_ficha_draft(update, context)
    if not ficha.get("hora"):
        await query.edit_message_text(
            FICHA_PROMPTS[FICHA_HORA_MANUAL],
            reply_markup=_back_keyboard(FICHA_HORA_MANUAL))
        return FICHA_HORA_MANUAL
    if context.user_data.get("ficha_editing") in ("punto", "colonia", "hora"):
        done = await _finish_edit(query.message, update, context)
        if done is not None:
            return done
    return await _prompt_ficha_step(query.message, context, FICHA_LIDER)


async def ficha_punto_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    ficha = _ficha(context)
    if len(text) < 3:
        await update.message.reply_text(
            "🙂 Me falta el punto exacto.\nEjemplo: OXXO de la rotonda",
            reply_markup=_back_keyboard(FICHA_PUNTO))
        return FICHA_PUNTO
    ficha["punto"] = text
    sug = context.user_data.get("ficha_sugerencia") or {}
    sug_punto = normalizar(str(sug.get("punto") or ""))
    typed = normalizar(text)
    manual = context.user_data.get("ficha_manual_punto")
    context.user_data.pop("ficha_manual_punto", None)
    if sug and not manual and sug_punto and (typed in sug_punto or sug_punto in typed):
        ficha["hora"] = sug["cita"] + " a. m."
    if not ficha.get("hora"):
        _save_ficha_draft(update, context)
        return await _prompt_ficha_step(
            update.message, context, FICHA_HORA_MANUAL)
    _save_ficha_draft(update, context)
    if context.user_data.get("ficha_editing") in ("punto", "colonia"):
        done = await _finish_edit(update.message, update, context)
        if done is not None:
            return done
    return await _prompt_ficha_step(update.message, context, FICHA_LIDER)


async def ficha_hora_manual(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Hora de cita escrita a mano (solo CEDIS con punto manual)."""
    text = (update.message.text or "").strip()
    hora = normalizar_hora(text)
    if not hora:
        await update.message.reply_text(
            "🙂 La hora va así: 9:30",
            reply_markup=_back_keyboard(FICHA_HORA_MANUAL))
        return FICHA_HORA_MANUAL
    _ficha(context)["hora"] = hora
    _save_ficha_draft(update, context)
    if context.user_data.get("ficha_editing") in ("hora", "punto", "colonia"):
        done = await _finish_edit(update.message, update, context)
        if done is not None:
            return done
    return await _prompt_ficha_step(update.message, context, FICHA_LIDER)


async def ficha_lider(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    _ficha(context)["lider"] = "" if text.lower() == "no" else text
    _save_ficha_draft(update, context)
    done = await _finish_edit(update.message, update, context)
    if done is not None:
        return done
    return await _show_ficha_summary(update.message, context)


# Corregir un dato desde el resumen final, sin empezar de nuevo.
_FICHA_EDIT_FIELDS = [
    ("nombre", "👤 Nombre", FICHA_NOMBRE),
    ("edad", "🎂 Edad", FICHA_EDAD),
    ("telefono", "📱 Teléfono", FICHA_TELEFONO),
    ("colonia", "📍 Colonia", FICHA_COLONIA),
    ("empresa", "🏭 Empresa", FICHA_EMPRESA),
    ("puesto", "💼 Puesto", FICHA_PUESTO),
    ("fecha", "📅 Fecha", FICHA_FECHA),
    ("punto", "📍 Punto de cita", FICHA_PUNTO),
    ("hora", "⏰ Hora de cita", FICHA_HORA_MANUAL),
    ("lider", "👑 Líder", FICHA_LIDER),
]


async def ficha_corregir_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    try:
        await query.answer()
    except Exception:
        pass
    rows = [
        [InlineKeyboardButton(label, callback_data=f"ficha:edit:{field}")]
        for field, label, _state in _FICHA_EDIT_FIELDS
    ]
    rows.append([InlineKeyboardButton(
        "⬅️ Volver al resumen", callback_data="ficha:edit:resumen")])
    await query.edit_message_text(
        "✏️ ¿Qué dato quieres corregir? Tócalo 👇",
        reply_markup=InlineKeyboardMarkup(rows),
    )
    return FICHA_CORREGIR


async def ficha_edit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    field = query.data.split(":")[2]
    if field == "resumen":
        return await _show_ficha_summary(query.message, context)
    state = next((st for f, _l, st in _FICHA_EDIT_FIELDS if f == field), None)
    if state is None:
        return await ficha_corregir_callback(update, context)
    context.user_data["ficha_editing"] = field
    if field == "hora":
        # Hora con botones si la empresa tiene horas fijas; si no, escrita.
        clave = _clave_empresa(context.user_data.get("ficha", {}))
        if EMPRESAS.get(clave, {}).get("cita_horas"):
            return await _pedir_hora(query.message, context)
    return await _prompt_ficha_step(query.message, context, state)


async def ficha_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    action = query.data.split(":")[1]
    if action == "corregir":
        return await ficha_corregir_callback(update, context)
    if action == "restart":
        if context.user_data.get("_ficha_enviando"):
            # Ya se está mandando: un botón viejo no debe borrar la
            # ficha a mitad del envío.
            return ConversationHandler.END
        clear_draft(update.effective_user.id)
        context.user_data["ficha"] = {
            "reclutador": recruiter_name(update.effective_user.id)
        }
        context.user_data.pop("ficha_manual_punto", None)
        context.user_data.pop("ficha_sugerencia", None)
        context.user_data.pop("ficha_editing", None)
        await query.edit_message_text(
            "Va de nuevo 🔁\n\n" + FICHA_PROMPTS[FICHA_NOMBRE]
        )
        return FICHA_NOMBRE
    if action == "cancel":
        if context.user_data.get("_ficha_enviando"):
            return ConversationHandler.END
        clear_draft(update.effective_user.id)
        context.user_data.pop("ficha", None)
        await query.edit_message_text("❌ Cancelado, no guardé nada.")
        if query.message is not None:
            await send_menu_footer(query.message, update.effective_user.id)
        return ConversationHandler.END
    # Red de seguridad: nunca se manda una ficha incompleta (un botón
    # viejo podía dejar punto u hora vacíos). Si falta algo, se retoma
    # desde el dato que falta en vez de mandarla. El líder es opcional
    # ("no" = sin líder), así que para esta revisión se da por presente
    # aunque esté vacío.
    ficha_data = context.user_data.get("ficha", {}) or {}
    _para_guard = dict(ficha_data)
    if not str(_para_guard.get("lider") or "").strip():
        _para_guard["lider"] = "—"
    faltante = next_missing_field(_para_guard)
    if faltante is not None:
        context.user_data["ficha"] = ficha_data
        await query.edit_message_text(
            "🙂 Te falta un dato para mandarla, seguimos desde ahí."
        )
        return await _resume_ficha(query.message, update, context)
    ficha = format_ficha(context.user_data.get("ficha", {}))
    # Doble toque en "Mandar": sin esto Santiago recibía la ficha dos
    # veces y se contaba dos veces en el estimado. La revisión y el
    # marcado son síncronos (sin await entre medias), así que en el
    # bucle de asyncio ningún otro callback puede colarse entre ambos.
    if context.user_data.pop("_ficha_enviando", False):
        return ConversationHandler.END
    context.user_data["_ficha_enviando"] = True
    try:
        await _enviar_ficha(query, update, context, ficha)
    finally:
        context.user_data.pop("_ficha_enviando", None)
    return ConversationHandler.END


async def _enviar_ficha(query, update, context, ficha) -> None:
    """Guarda la ficha, la manda a Santiago y avisa al reclutador."""
    fichas = load_fichas()
    fichas.append(
        {
            **context.user_data.get("ficha", {}),
            "enviado_en": datetime.datetime.now(TZ_CDMX).isoformat(timespec="seconds"),
            "telegram_id": update.effective_user.id,
        }
    )
    save_fichas(fichas)
    clear_draft(update.effective_user.id)
    context.user_data.pop("ficha", None)
    context.user_data.pop("ficha_manual_punto", None)
    context.user_data.pop("ficha_sugerencia", None)
    sent = False
    if config.SANTIAGO_TELEGRAM_ID:
        try:
            await context.bot.send_message(
                chat_id=config.SANTIAGO_TELEGRAM_ID,
                text=f"📋 Ficha nueva de {recruiter_name(update.effective_user.id) or update.effective_user.first_name}:\n\n{ficha}",
            )
            sent = True
        except Exception:
            sent = False
    if sent:
        await query.edit_message_text(
            f"🎉 ¡Ya se la mandé a Santiago! ✅\n\n{ficha}\n\n"
            "La guardé en tu historial, la ves con 📊 Mi avance.\n\n"
            "👉 Sigue esto: confírmale al candidato punto, hora y "
            "papelería; recuérdale noche anterior y 20 min antes; "
            "confirma que llegó y su día 2 ✅"
        )
    else:
        await query.edit_message_text(
            "😕 No pude mandársela a Santiago por Telegram. Guárdala y "
            f"mándasela por WhatsApp:\n\n{ficha}"
        )
    if query.message is not None:
        await send_menu_footer(query.message, update.effective_user.id)
    return ConversationHandler.END



# ---------------------------------------------------------------------------
# ¿Qué empresa le ofrezco? Filtrado dinámico con botones.
#
# Dinámico = solo pregunta lo necesario según lo ya respondido:
# - Salta preguntas que ya no cambian el resultado (ej. sexo si ya no
#   queda ninguna empresa solo-hombres; experiencia si Brembo y
#   Panduit ya salieron; ruta si todas las que quedan tienen ruta en
#   su zona; restricciones si todas ya cumplen).
# - Si con la colonia ya solo queda 1 empresa, muestra el resultado
#   sin seguir preguntando. Si ya no queda ninguna, avisa al momento
#   y deja Volver para cambiar la última respuesta.
# - Botones según el paso: opciones que ya no aplican no se muestran
#   y con pocas opciones aparece «Ver resultado ya».
# - Textos cortos adaptados: reclutador nuevo (<3 fichas) recibe
#   pistas y guion completo; con experiencia, versión corta.
# Muestra la tarjeta completa y botón Agendar ficha (ruta/punto
# sugeridos según su colonia, sin inventar).
# ---------------------------------------------------------------------------
# Rangos de edad con botón: el valor es el tope del rango, para nunca
# recomendar una empresa que ya no acepta esa edad.
_OFREZCO_EDADES = [
    ("🎂 18 años", 18), ("🎂 19 a 30", 30), ("🎂 31 a 50", 50),
    ("🎂 51 a 58", 58), ("🎂 59 a 60", 60), ("🎂 61 o más", 65),
]
_OFREZCO_ZONAS = [
    ("📍 Apodaca", "Apodaca"), ("📍 Juárez", "Juárez"),
    ("📍 Zuazua", "Zuazua"), ("📍 Ciénega de Flores", "Ciénega"),
    ("📍 Salinas / El Carmen", "Salinas"),
    ("📍 Pesquería", "Pesquería"), ("📍 Escobedo", "Escobedo"),
    ("📍 San Nicolás", "San Nicolás"),
    ("📍 Guadalupe / Monterrey", "Guadalupe"),
    ("📍 San Pedro / Santa Catarina", "San Pedro"),
]
_OFREZCO_ORDEN = [REC_EDAD, REC_SEXO, REC_ESCOLARIDAD, REC_EXPERIENCIA,
                  REC_TURNO, REC_COLONIA, REC_RUTA, REC_RESTRICCIONES]
_OFREZCO_CAMPO = {
    REC_EDAD: "edad", REC_SEXO: "sexo", REC_ESCOLARIDAD: "escolaridad",
    REC_EXPERIENCIA: "experiencia", REC_TURNO: "turno",
    REC_COLONIA: "colonia", REC_RUTA: "requiere_ruta",
    REC_RESTRICCIONES: "restricciones",
}
# Pista corta solo para reclutadores nuevos, una por pregunta.
_OFREZCO_PISTA_NUEVO = {
    REC_EDAD: "💡 Pregúntale su edad, no la adivines 🙂",
    REC_SEXO: "💡 Algunas empresas son solo para hombres, por eso pregunto.",
    REC_ESCOLARIDAD: "💡 El último estudio TERMINADO, con comprobante.",
    REC_EXPERIENCIA: "💡 Si no ha trabajado en fábrica, toca «Sin experiencia».",
    REC_TURNO: "💡 Fijo de día = mismo horario siempre. Rotativo = cambia.",
    REC_COLONIA: "💡 Su colonia me dice qué ruta y punto le quedan 📍",
    REC_RUTA: "💡 Si no tiene carro ni cómo llegar, necesita ruta 🚌",
    REC_RESTRICCIONES: "💡 Solo si el candidato ya te dijo que no acepta algo.",
}


def _es_reclutador_nuevo(user_id: int) -> bool:
    """Nuevo = menos de 3 fichas enviadas. Santiago: con experiencia."""
    if is_santiago(user_id):
        return False
    fichas = [f for f in load_fichas()
              if str(f.get("telegram_id")) == str(user_id)]
    return len(fichas) < 3


def _compatibles(d: dict) -> list:
    """Empresas que todavía le quedan con lo respondido hasta ahora."""
    return recomendar(
        d.get("edad"), d.get("escolaridad"), d.get("turno"),
        d.get("colonia"), sexo=d.get("sexo"),
        experiencia=d.get("experiencia"),
        requiere_ruta=bool(d.get("requiere_ruta")),
        sin_examen=bool(d.get("sin_examen")),
        sin_desfasada=bool(d.get("sin_desfasada")))


def _pregunta_necesaria(state: int, d: dict, claves: list) -> bool:
    """¿Esta pregunta todavía puede cambiar el resultado?"""
    if _OFREZCO_CAMPO[state] in d:
        return False
    if state == REC_SEXO:
        return any(EMPRESAS[c]["sexo"] == "hombres" for c in claves)
    if state == REC_EXPERIENCIA:
        # Solo Brembo (exige fábrica) y Panduit fijo (ensamble)
        # dependen de la experiencia para entrar o salir.
        return any(c in ("BREMBO", "PANDUIT") for c in claves)
    if state == REC_RUTA:
        zona = zona_de_colonia(d.get("colonia"))
        if zona and claves and all(
                zona in EMPRESAS[c]["zonas_ruta"] for c in claves):
            return False  # todas tienen ruta ahí: no hace falta preguntar
        return True
    if state == REC_RESTRICCIONES:
        return not (claves and all(
            EMPRESAS[c]["examen"] in ("sin_examen", "vista")
            and not EMPRESAS[c]["desfasada"] for c in claves))
    return True


def _ofrezco_back_target(state: int, d: dict) -> int | None:
    """Paso anterior realmente preguntado (los saltados no cuentan)."""
    idx = _OFREZCO_ORDEN.index(state)
    for prev in reversed(_OFREZCO_ORDEN[:idx]):
        if _OFREZCO_CAMPO[prev] in d:
            return prev
    return None


def _ofrezco_back_row(state: int, d: dict | None = None) -> list:
    target = _ofrezco_back_target(state, d or {})
    if target is None:
        # Compatibilidad: paso anterior en el orden fijo.
        idx = _OFREZCO_ORDEN.index(state)
        target = _OFREZCO_ORDEN[idx - 1] if idx else None
    if target is None:
        return []
    return [InlineKeyboardButton(
        "⬅️ Volver", callback_data=f"ofrezco:back:{target}")]


def _ofrezco_extra_rows(state: int, d: dict, claves: list) -> list:
    """Botones dinámicos según el paso: Volver y, con pocas opciones
    ya filtradas, ver el resultado sin seguir preguntando."""
    rows = []
    if len(claves) <= 3 and state >= REC_TURNO:
        rows.append([InlineKeyboardButton(
            f"✨ Ver resultado ya ({len(claves)} "
            f"{'opción' if len(claves) == 1 else 'opciones'})",
            callback_data="ofrezco:resultado")])
    back = _ofrezco_back_row(state, d)
    if back:
        rows.append(back)
    return rows


async def _ofrezco_prompt(msg, state: int, edit: bool = False,
                          context=None) -> int:
    """Pregunta del filtrado: solo opciones que todavía aplican."""
    # msg es un Message: en PTB 21 se edita con edit_text
    # (edit_message_text es de CallbackQuery/Bot, no de Message).
    send = msg.edit_text if edit else msg.reply_text
    d = (context.user_data.get("ofrezco") or {}) if context else {}
    nuevo = bool(context.user_data.get("ofrezco_nuevo", True)) if context else True
    claves = [c for c, _ in _compatibles(d)] or list(EMPRESAS)
    quedan = (f"\n🏭 Quedan {len(claves)} empresas que le quedan"
              if len(claves) < len(EMPRESAS) else "")
    pista = f"\n{_OFREZCO_PISTA_NUEVO[state]}" if nuevo else ""
    extra = _ofrezco_extra_rows(state, d, claves)
    if state == REC_EDAD:
        rows = [
            [InlineKeyboardButton(label, callback_data=f"ofrezco:edad:{valor}")
             for label, valor in _OFREZCO_EDADES[i:i + 2]]
            for i in range(0, len(_OFREZCO_EDADES), 2)
        ]
        await send(
            "🎂 ¿Qué edad tiene? Toca una opción 👇\n"
            "O escribe la edad exacta, ejemplo: 34" + pista,
            reply_markup=InlineKeyboardMarkup(rows))
        return REC_EDAD
    if state == REC_SEXO:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("👨 Hombre", callback_data="ofrezco:sexo:hombre"),
             InlineKeyboardButton("👩 Mujer", callback_data="ofrezco:sexo:mujer")],
            *extra,
        ])
        await send("👥 ¿Es hombre o mujer? 👇" + quedan + pista,
                   reply_markup=kb)
        return REC_SEXO
    if state == REC_ESCOLARIDAD:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎒 Primaria", callback_data="ofrezco:esc:1"),
             InlineKeyboardButton("📚 Secundaria", callback_data="ofrezco:esc:2")],
            [InlineKeyboardButton("🛠️ Preparatoria técnica", callback_data="ofrezco:esc:3"),
             InlineKeyboardButton("📄 Sin estudios/comprobante", callback_data="ofrezco:esc:0")],
            *extra,
        ])
        await send("🎓 ¿Último estudio terminado? Toca uno 👇" + quedan + pista,
                   reply_markup=kb)
        return REC_ESCOLARIDAD
    if state == REC_EXPERIENCIA:
        rows = [[InlineKeyboardButton(
            "🌱 Sin experiencia", callback_data="ofrezco:exp:sin")]]
        if "BREMBO" in claves:
            rows.append([InlineKeyboardButton(
                "🏭 Experiencia en fábrica", callback_data="ofrezco:exp:fabrica")])
        if "PANDUIT" in claves:
            rows.append([InlineKeyboardButton(
                "🔌 Ensamble 6+ meses", callback_data="ofrezco:exp:ensamble")])
        if "BREMBO" in claves:
            rows.append([InlineKeyboardButton(
                "🚜 Montacargas con DC3", callback_data="ofrezco:exp:dc3")])
        kb = InlineKeyboardMarkup([*rows, *extra])
        await send("💼 ¿Qué experiencia tiene? 👇" + quedan + pista,
                   reply_markup=kb)
        return REC_EXPERIENCIA
    if state == REC_TURNO:
        rows = []
        if any(c in ("LENOVO", "PANDUIT") for c in claves):
            rows.append([InlineKeyboardButton(
                "☀️ Fijo de día", callback_data="ofrezco:turno:fijo")])
        if any(c != "LENOVO" for c in claves):
            rows.append([InlineKeyboardButton(
                "🔄 Puede rotar", callback_data="ofrezco:turno:rotativo")])
        if any(c in ("NIDEC", "INDALUM") for c in claves):
            rows.append([InlineKeyboardButton(
                "🕛 Acepta 12 horas", callback_data="ofrezco:turno:12h")])
        rows.append([InlineKeyboardButton(
            "🤷 Cualquiera", callback_data="ofrezco:turno:cualquiera")])
        kb = InlineKeyboardMarkup([*rows, *extra])
        await send("🕐 ¿Qué turno pide? Toca uno 👇" + quedan + pista,
                   reply_markup=kb)
        return REC_TURNO
    if state == REC_COLONIA:
        # Zonas ordenadas por cuántas de las que quedan tienen ruta ahí.
        def _con_ruta(valor):
            zona = zona_de_colonia(valor)
            return sum(1 for c in claves
                       if zona and zona in EMPRESAS[c]["zonas_ruta"])
        zonas = sorted(_OFREZCO_ZONAS, key=lambda z: -_con_ruta(z[1]))
        rows = [[InlineKeyboardButton(label, callback_data=f"ofrezco:colonia:{valor}")]
                for label, valor in zonas]
        rows.extend(extra)
        nombres = ""
        if len(claves) <= 4:
            nombres = ("\n✨ Con lo que me dijiste quedan: "
                       + ", ".join(EMPRESAS[c]["nombre"] for c in claves))
        await send(
            "📍 ¿Por dónde vive? Toca su zona 👇\n"
            "O escribe su colonia y municipio, ejemplo: Villas de Carrizalejo, Ciénega"
            + nombres + pista,
            reply_markup=InlineKeyboardMarkup(rows))
        return REC_COLONIA
    if state == REC_RUTA:
        zona = zona_de_colonia(d.get("colonia"))
        detalle = ""
        if zona:
            con = [EMPRESAS[c]["nombre"] for c in claves
                   if zona in EMPRESAS[c]["zonas_ruta"]]
            sin = [EMPRESAS[c]["nombre"] for c in claves
                   if zona not in EMPRESAS[c]["zonas_ruta"]]
            if con:
                detalle += "\n🚌 Con ruta en su zona: " + ", ".join(con)
            if sin:
                detalle += ("\n⚠️ Sin ruta ahí: " + ", ".join(sin)
                            + " (se caen si necesita transporte)")
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🚌 Sí, necesita ruta de la empresa",
                                  callback_data="ofrezco:ruta:si")],
            [InlineKeyboardButton("🚗 No, tiene cómo llegar",
                                  callback_data="ofrezco:ruta:no")],
            *extra,
        ])
        await send("🚌 ¿Necesita transporte de la empresa? 👇"
                   + detalle + pista, reply_markup=kb)
        return REC_RUTA
    # Restricciones: solo botones que todavía pueden cambiar algo.
    rows = []
    hay_examen = any(EMPRESAS[c]["examen"] not in ("sin_examen", "vista")
                     for c in claves)
    hay_desfasada = any(EMPRESAS[c]["desfasada"] for c in claves)
    if hay_examen:
        rows.append([InlineKeyboardButton(
            "✅ Sin examen médico", callback_data="ofrezco:rest:examen")])
    if hay_desfasada:
        rows.append([InlineKeyboardButton(
            "💵 Sin semana desfasada", callback_data="ofrezco:rest:desfasada")])
    if hay_examen and hay_desfasada:
        rows.append([InlineKeyboardButton(
            "🚫 Sin examen ni desfasada", callback_data="ofrezco:rest:ambas")])
    rows.append([InlineKeyboardButton(
        "😊 Sin problema con eso", callback_data="ofrezco:rest:ninguna")])
    kb = InlineKeyboardMarkup([*rows, *extra])
    await send("⚠️ ¿Algo que NO acepte? 👇" + quedan + pista,
               reply_markup=kb)
    return REC_RESTRICCIONES


async def ofrezco_start(update, context) -> int:
    if update.effective_chat.type != "private":
        return ConversationHandler.END
    _cancel_active_conversations(update)
    msg = await _entry_message(update)
    if not is_allowed(update.effective_user.id):
        await msg.reply_text(NOT_REGISTERED_TEXT)
        return ConversationHandler.END
    context.user_data["ofrezco"] = {}
    context.user_data.pop("ofrezco_result", None)
    nuevo = _es_reclutador_nuevo(update.effective_user.id)
    context.user_data["ofrezco_nuevo"] = nuevo
    if nuevo:
        await msg.reply_text(
            "🤔 ¡Te filtro la empresa exacta para tu candidato! ✨\n"
            "No necesitas saber de empresas: yo te guío paso a paso 🌱\n"
            "Solo te pregunto lo necesario, como: turno fijo con ruta en Ciénega 👇")
    else:
        await msg.reply_text(
            "🤔 Filtro rápido: tocas botones y te dejo la empresa exacta ✨")
    return await _ofrezco_prompt(msg, REC_EDAD, context=context)


async def _ofrezco_sin_opcion(msg, update, context, edit=False) -> int:
    """Ya no queda ninguna: avisar al momento, con Volver."""
    d = context.user_data.get("ofrezco") or {}
    ultimo = d.get("_ultimo", REC_EDAD)
    rows = []
    if ultimo != REC_EDAD:
        rows.append([InlineKeyboardButton(
            "⬅️ Volver y cambiar eso",
            callback_data=f"ofrezco:back:{ultimo}")])
    rows.append([InlineKeyboardButton(
        "🔁 Otra búsqueda", callback_data="menu:ofrezco"),
        InlineKeyboardButton("🏭 Vacantes", callback_data="vac:list")])
    rows.append([InlineKeyboardButton(
        "🏠 Menú principal", callback_data="menu:main")])
    texto = (
        "😕 Con eso ya ninguna de las 9 le queda exacta.\n"
        "No fuerces la cita: guarda sus datos y confirma con Santiago 🙏\n"
        "Tip: toca Volver y prueba quitando una restricción, "
        "por ejemplo la ruta o el examen.")
    if edit:
        await msg.edit_text(texto, reply_markup=InlineKeyboardMarkup(rows))
    else:
        await msg.reply_text(texto, reply_markup=InlineKeyboardMarkup(rows))
    return ultimo


async def _ofrezco_finalizar(msg, update, context, edit=False) -> int:
    """Resultado con lo respondido (lo no preguntado no se inventa:
    sin restricción marcada = sin restricción)."""
    d = context.user_data.pop("ofrezco", {})
    filtros = {k: v for k, v in d.items() if not k.startswith("_")}
    filtros.setdefault("sin_examen", False)
    filtros.setdefault("sin_desfasada", False)
    recs = _compatibles(filtros)
    context.user_data["ofrezco_result"] = {
        "filtros": filtros, "recs": recs,
        "claves": [c for c, _ in recs],
        "nuevo": bool(context.user_data.get("ofrezco_nuevo", True)),
        "temprano": "restricciones" not in d,
    }
    if not recs:
        context.user_data["ofrezco"] = d
        return await _ofrezco_sin_opcion(msg, update, context, edit=edit)
    await _mostrar_ofrezco_resultado(msg, context, 0, edit=edit)
    await send_menu_footer(msg, update.effective_user.id)
    return ConversationHandler.END


async def _ofrezco_avanzar(msg, update, context, edit=False) -> int:
    """Siguiente pregunta necesaria, o resultado si ya se puede."""
    d = context.user_data.setdefault("ofrezco", {})
    recs = _compatibles(d)
    if not recs:
        return await _ofrezco_sin_opcion(msg, update, context, edit=edit)
    claves = [c for c, _ in recs]
    # Con colonia y una sola empresa ya no hay nada que preguntar:
    # su ruta/punto se sugiere solo en el resultado.
    if d.get("colonia") and len(recs) == 1:
        return await _ofrezco_finalizar(msg, update, context, edit=edit)
    for state in _OFREZCO_ORDEN:
        if _pregunta_necesaria(state, d, claves):
            return await _ofrezco_prompt(msg, state, edit=edit,
                                         context=context)
        if state == REC_RUTA and "requiere_ruta" not in d:
            # Todas las que quedan tienen ruta en su zona.
            d["requiere_ruta"] = True
            d["requiere_ruta_auto"] = True
    return await _ofrezco_finalizar(msg, update, context, edit=edit)


async def ofrezco_edad(update, context) -> int:
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        d = context.user_data.setdefault("ofrezco", {})
        d["edad"] = int(query.data.split(":")[2])
        d.pop("edad_exacta", None)
        d["_ultimo"] = REC_EDAD
        return await _ofrezco_avanzar(query.message, update, context,
                                      edit=True)
    text = (update.message.text or "").strip()
    if not valid_edad(text):
        await update.message.reply_text(
            "🙂 La edad va solo con número, entre 18 y 70.\nEjemplo: 34")
        return await _ofrezco_prompt(update.message, REC_EDAD,
                                     context=context)
    edad = int("".join(c for c in text if c.isdigit()))
    d = context.user_data.setdefault("ofrezco", {})
    d["edad"] = edad
    d["edad_exacta"] = edad
    d["_ultimo"] = REC_EDAD
    return await _ofrezco_avanzar(update.message, update, context)


async def _ofrezco_boton(update, context, campo, state, convertir=str):
    query = update.callback_query
    await query.answer()
    d = context.user_data.setdefault("ofrezco", {})
    d[campo] = convertir(query.data.split(":", 2)[2])
    d["_ultimo"] = state
    return await _ofrezco_avanzar(query.message, update, context, edit=True)


async def ofrezco_sexo(update, context) -> int:
    return await _ofrezco_boton(update, context, "sexo", REC_SEXO)


async def ofrezco_escolaridad(update, context) -> int:
    return await _ofrezco_boton(update, context, "escolaridad",
                                REC_ESCOLARIDAD, int)


async def ofrezco_experiencia(update, context) -> int:
    return await _ofrezco_boton(update, context, "experiencia",
                                REC_EXPERIENCIA)


async def ofrezco_turno(update, context) -> int:
    return await _ofrezco_boton(update, context, "turno", REC_TURNO)


async def ofrezco_back_callback(update, context) -> int:
    query = update.callback_query
    await query.answer()
    try:
        target = int(query.data.split(":")[2])
    except (IndexError, ValueError):
        target = REC_EDAD
    if target not in range(REC_EDAD, REC_RESTRICCIONES + 1):
        target = REC_EDAD
    return await _ofrezco_prompt(query.message, target, edit=True,
                                 context=context)


async def ofrezco_resultado_callback(update, context) -> int:
    """«Ver resultado ya»: cierra con lo respondido hasta aquí."""
    query = update.callback_query
    await query.answer()
    return await _ofrezco_finalizar(query.message, update, context,
                                    edit=True)


async def ofrezco_colonia(update, context) -> int:
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        colonia = query.data.split(":", 2)[2]
        msg = query.message
        d = context.user_data.setdefault("ofrezco", {})
        d["colonia"] = colonia
        d.pop("colonia_exacta", None)
        d["_ultimo"] = REC_COLONIA
        if d.pop("requiere_ruta_auto", None):
            d.pop("requiere_ruta", None)
        return await _ofrezco_avanzar(msg, update, context, edit=True)
    colonia = (update.message.text or "").strip()
    if len(colonia) < 3:
        await update.message.reply_text(
            "🙂 Me falta su colonia.\nEjemplo: Villas de Carrizalejo, Ciénega")
        return await _ofrezco_prompt(update.message, REC_COLONIA,
                                     context=context)
    d = context.user_data.setdefault("ofrezco", {})
    d["colonia"] = colonia
    d["colonia_exacta"] = colonia
    d["_ultimo"] = REC_COLONIA
    if d.pop("requiere_ruta_auto", None):
        d.pop("requiere_ruta", None)
    return await _ofrezco_avanzar(update.message, update, context)


async def ofrezco_ruta(update, context) -> int:
    query = update.callback_query
    await query.answer()
    d = context.user_data.setdefault("ofrezco", {})
    d["requiere_ruta"] = query.data.split(":")[2] == "si"
    d.pop("requiere_ruta_auto", None)
    d["_ultimo"] = REC_RUTA
    return await _ofrezco_avanzar(query.message, update, context, edit=True)


def _ruta_resultado(clave: str, colonia: str) -> str:
    """Ruta/punto más cercano verificado para su zona, sin inventar."""
    sug = suggest_point(clave, colonia or "")
    if sug:
        return texto_sugerencia(sug)
    if clave == "LENOVO" and zona_de_colonia(colonia) == "cienega":
        return ("🚌 Ruta diaria de planta Ciénega-Ara. Recorrido de "
                "reclutamiento en la zona: Zuazua (Isaí) — Real del Sol "
                "(OXXO), salida 5:00 a. m., cita 4:50 a. m. Confirma si le "
                "queda; si no, cita directo 6:30 a. m. en agencia HUNTER7, "
                "Miguel Hidalgo 122, Apodaca Centro.")
    return routes.texto_ruta(clave, colonia or "")


def _ofrezco_result_text(clave, motivos, filtros, idx, total,
                         nuevo=True, temprano=False) -> str:
    page = COMPANY_PAGES[clave]
    colonia = filtros.get("colonia") or ""
    lineas = [
        f"✨ ¡Sí hay opción! ({idx + 1} de {total})",
        "✅ Le queda por: " + ("; ".join(motivos) if motivos else "cumple el filtro"),
        "",
        page["title"],
        page["text"],
        "",
        PAPELERIA_GENERAL,
        "",
        "🚌 Ruta y punto para su zona:",
        _ruta_resultado(clave, colonia),
        "",
        "📌 Antes de citar confirma papelería completa y reingreso. "
        "Si un dato dice «se confirma con coordinación», no lo prometas 🙏",
    ]
    if temprano:
        lineas += ["", "⚡ Te lo muestro ya sin seguir preguntando: "
                       "revisa examen y semana en la tarjeta 👆"]
    puesto = puesto_sugerido(clave, filtros.get("experiencia"),
                             filtros.get("turno"))
    seccion = _seccion_texto_sugerido(clave, puesto)
    if seccion:
        lineas.append(seccion)
    if nuevo:
        # Nuevo: qué no prometer + checklist (el guion para el
        # candidato ya va en el texto sugerido de arriba).
        lineas += ["", NO_PROMETER_TEXT, "", CHECKLIST_CITA_TEXT]
    else:
        lineas += ["", "📅 Toca Agendar ficha y listo."]
    return "\n".join(lineas)


def _ofrezco_result_keyboard(clave, idx, total, puesto=None) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(
        f"📅 Agendar ficha — {EMPRESAS[clave]['nombre']}",
        callback_data=f"fichaauto:{clave}")],
        [InlineKeyboardButton(
            "📋 Copiar texto para WhatsApp",
            callback_data=_copiar_callback_data(clave, puesto))]]
    if total > 1:
        rows.append([InlineKeyboardButton(
            "➡️ Ver otra opción que también le queda",
            callback_data=f"ofrezco:ver:{(idx + 1) % total}")])
    rows.append([InlineKeyboardButton(
        "🔁 Otra búsqueda", callback_data="menu:ofrezco"),
        InlineKeyboardButton("🏭 Vacantes", callback_data="vac:list")])
    rows.append([InlineKeyboardButton(
        "🏠 Menú principal", callback_data="menu:main")])
    return InlineKeyboardMarkup(rows)


async def _mostrar_ofrezco_resultado(msg, context, idx=0, edit=False):
    data = context.user_data.get("ofrezco_result") or {}
    recs = data.get("recs") or []
    if not recs:
        return ConversationHandler.END
    idx %= len(recs)
    clave, motivos = recs[idx]
    filtros = data.get("filtros") or {}
    texto = _ofrezco_result_text(
        clave, motivos, filtros, idx, len(recs),
        nuevo=data.get("nuevo", True), temprano=data.get("temprano", False))
    puesto = puesto_sugerido(clave, filtros.get("experiencia"),
                             filtros.get("turno"))
    kb = _ofrezco_result_keyboard(clave, idx, len(recs), puesto)
    entities = _entidad_copiable(
        texto, texto_sugerido_candidato(clave, puesto))
    if edit:
        await msg.edit_text(texto, reply_markup=kb, entities=entities)
    else:
        await msg.reply_text(texto, reply_markup=kb, entities=entities)
    return ConversationHandler.END


async def ofrezco_ver_callback(update, context) -> None:
    """Ver otra opción del mismo filtrado, sin volver a preguntar."""
    query = update.callback_query
    await query.answer()
    if not is_allowed(update.effective_user.id):
        await query.message.reply_text(NOT_REGISTERED_TEXT)
        return
    try:
        idx = int(query.data.split(":")[2])
    except (IndexError, ValueError):
        idx = 0
    if not (context.user_data.get("ofrezco_result") or {}).get("recs"):
        await query.edit_message_text(
            "🤔 Esa búsqueda ya venció. Toca 🤔 ¿Qué empresa le ofrezco? "
            "y la hacemos de nuevo, es rapidísimo ✨")
        return
    await _mostrar_ofrezco_resultado(query.message, context, idx, edit=True)


async def ofrezco_restricciones(update, context) -> int:
    query = update.callback_query
    await query.answer()
    rest = query.data.split(":")[2]
    d = context.user_data.setdefault("ofrezco", {})
    d["restricciones"] = rest
    d["sin_examen"] = rest in ("examen", "ambas")
    d["sin_desfasada"] = rest in ("desfasada", "ambas")
    d["_ultimo"] = REC_RESTRICCIONES
    return await _ofrezco_finalizar(query.message, update, context,
                                    edit=True)



# ---------------------------------------------------------------------------
# Recordatorios al reclutador: noche anterior y día 2
# ---------------------------------------------------------------------------
def _fecha_ficha(fecha_str, today):
    """DD/MM[/AAAA] -> date (año actual; si ya pasó >6 meses, siguiente)."""
    try:
        partes = str(fecha_str).strip().split("/")
        dia, mes = int(partes[0]), int(partes[1])
        anio = int(partes[2]) if len(partes) > 2 else today.year
        if anio < 100:
            anio += 2000
        try:
            fecha = datetime.date(anio, mes, dia)
        except ValueError:
            if len(partes) <= 2 and mes == 2 and dia == 29:
                # 29/02 sin año: próximo año bisiesto.
                anio += 4 - (anio % 4 or 4) if anio % 4 else 0
                fecha = datetime.date(anio, mes, dia)
            else:
                raise
    except (ValueError, IndexError, TypeError):
        return None
    if len(partes) <= 2 and (today - fecha).days > 180:
        try:
            fecha = fecha.replace(year=fecha.year + 1)
        except ValueError:
            return None
    return fecha


async def maybe_send_candidato_reminders(bot, now=None) -> int:
    """Noche anterior (18-21 h) confirma cita de mañana; día 2 (8-21 h)
    confirma asistencia. Una vez por ficha/tipo (meta). Nunca levanta."""
    try:
        if bot is None:
            return 0
        tz = ZoneInfo("America/Mexico_City")
        if now is None:
            now = datetime.datetime.now(tz)
        elif now.tzinfo is None:
            now = now.replace(tzinfo=tz)
        now = now.astimezone(tz)
        today = now.date()
        enviados = 0
        for ficha in load_fichas():
            uid = ficha.get("telegram_id")
            fecha = _fecha_ficha(ficha.get("fecha"), today)
            if not uid or fecha is None:
                continue
            tipo = None
            if fecha == today + datetime.timedelta(days=1) and 18 <= now.hour < 21:
                tipo = "noche_anterior"
                texto = (f"🌙 Mañana es la cita de {ficha.get('nombre','')} en "
                         f"{ficha.get('empresa','')}: {ficha.get('punto','')} "
                         f"{ficha.get('hora','')}. Confírmale hoy: papelería "
                         "completa, INE físico y ayuno/lentes si aplica.")
            elif fecha == today - datetime.timedelta(days=1) and 8 <= now.hour < 21:
                tipo = "dia2"
                texto = (f"✅ Hoy es el día 2 de {ficha.get('nombre','')} en "
                         f"{ficha.get('empresa','')}. Confirma que sí se presentó: "
                         "sin día 2 no hay pago en garantía de 2 días.")
            if not tipo:
                continue
            clave = (f"recordatorio_{tipo}_{uid}_{ficha.get('telefono','')}_"
                     f"{ficha.get('empresa','')}_{fecha.isoformat()}")
            if not get_meta(clave):
                try:
                    await bot.send_message(chat_id=int(uid), text=texto)
                    set_meta(clave, today.isoformat())
                    enviados += 1
                except Exception:
                    logger.warning("Recordatorio candidato falló %s", uid, exc_info=True)
            # 🎉 Aviso automático a Santiago cuando cumple día 2.
            if (tipo == "dia2" and config.SANTIAGO_TELEGRAM_ID is not None
                    and int(uid) != config.SANTIAGO_TELEGRAM_ID):
                clave_s = (f"aviso_dia2_santiago_{uid}_"
                           f"{ficha.get('telefono','')}_"
                           f"{ficha.get('empresa','')}_{fecha.isoformat()}")
                if not get_meta(clave_s):
                    try:
                        await bot.send_message(
                            chat_id=config.SANTIAGO_TELEGRAM_ID,
                            text=(
                                f"🎉 ¡Día 2! {ficha.get('nombre','')} en "
                                f"{ficha.get('empresa','')} cumple hoy su "
                                "día 2 (cita de ayer).\n"
                                f"👤 Reclutador: {ficha.get('reclutador') or '—'}\n"
                                f"📱 Teléfono: {ficha.get('telefono') or '—'}\n"
                                "✅ Confirma que sí se presentó para que "
                                "cuente en garantía."
                            ),
                        )
                        set_meta(clave_s, today.isoformat())
                        enviados += 1
                    except Exception:
                        logger.warning("Aviso día 2 a Santiago falló.",
                                       exc_info=True)
        return enviados
    except Exception:
        logger.warning("Recordatorios candidato fallaron.", exc_info=True)
        return 0


# ---------------------------------------------------------------------------
# Preguntas libres (Q&A con IA) — solo chat privado, solo registrados.
# ---------------------------------------------------------------------------
async def qa_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type != "private":
        return
    user = update.effective_user
    if not is_allowed(user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    question = (update.message.text or "").strip()
    if not question:
        return
    now = time.monotonic()
    last = context.user_data.get("qa_last", 0)
    if now - last < QA_COOLDOWN_SECONDS:
        return
    context.user_data["qa_last"] = now
    # Preguntas de avance/dinero: respuesta determinista con sus fichas
    # guardadas, sin pasar por la IA.
    if es_pregunta_avance(question):
        fichas = [
            f for f in load_fichas()
            if str(f.get("telegram_id")) == str(user.id)
        ]
        await update.message.reply_text(texto_dinero(fichas))
        return
    # Preguntas de rutas: respuesta determinista con los datos
    # verificados del croquis (routes.py), sin pasar por la IA.
    # Sin empresa clara, se pregunta cuál es; "transporte" a secas
    # puede ser el apoyo de NIDEC, así que solo se trata como ruta si
    # hay un lugar con dato verificado.
    empresa = routes.detectar_empresa(question)
    if empresa is None and any(c in routes.normalizar(question) for c in ("pcn", "piasa", "kronos")):
        await update.message.reply_text(
            "ℹ️ PCN y PIASA ya no son empresas activas. Ofrece una de las 9 de 🏭 Vacantes.")
        return
    if routes.es_pregunta_ruta(question):
        if empresa is None:
            await update.message.reply_text(routes.TEXTO_SIN_EMPRESA)
            return
        await update.message.reply_text(routes.texto_ruta(empresa, question))
        return
    if (
        empresa is not None
        and "transporte" in routes.normalizar(question)
        and routes.tiene_dato_ruta(empresa, question)
    ):
        await update.message.reply_text(routes.texto_ruta(empresa, question))
        return
    await update.message.reply_chat_action("typing")
    try:
        answer = await ai.ask(question)
    except Exception:
        await update.message.reply_text(
            "😕 No pude consultar en este momento, inténtalo de nuevo en un rato 🙏"
        )
        return
    await update.message.reply_text(answer)


# ---------------------------------------------------------------------------
# Grupos: solo comandos y menciones.
# ---------------------------------------------------------------------------
async def group_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    if not msg or not msg.text:
        return
    bot_username = (context.bot.username or "").lower()
    mentioned = f"@{bot_username}" in msg.text.lower() if bot_username else False
    replied_to_bot = (
        msg.reply_to_message
        and msg.reply_to_message.from_user
        and msg.reply_to_message.from_user.id == context.bot.id
    )
    if not (mentioned or replied_to_bot):
        return
    await msg.reply_text(
        "¡Hola! 👋 En el grupo solo respondo comandos: /capacitacion, /vacantes, "
        "/ficha, /registrarme y /ayuda. Para platicar, escríbeme en privado."
    )


# ---------------------------------------------------------------------------
# /cancelar
# ---------------------------------------------------------------------------
async def cmd_cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    # En grupos no hay conversaciones ni teclado: un /cancelar ahí no
    # debe publicar nada en el grupo.
    if update.effective_chat.type != "private":
        return ConversationHandler.END
    # El /cancelar de arriba (CommandHandler) se come la actualización
    # antes de que llegue al fallback de la conversación: sin esto, el
    # estado de la ficha seguiría vivo y el siguiente mensaje se lo
    # comería como dato.
    _cancel_active_conversations(update)
    clear_draft(update.effective_user.id)
    context.user_data.pop("reg", None)
    context.user_data.pop("ficha", None)
    context.user_data.pop("ficha_manual_punto", None)
    context.user_data.pop("ficha_sugerencia", None)
    context.user_data.pop("ficha_editing", None)
    context.user_data.pop("ofrezco", None)
    context.user_data.pop("ofrezco_result", None)
    await update.message.reply_text("❌ Cancelado, no guardé nada.")
    if update.effective_chat.type == "private":
        await send_menu_footer(update.message, update.effective_user.id)
    return ConversationHandler.END


async def callback_vencido(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Botón viejo o en estado equivocado: siempre responder, nunca
    dejar el botón girando en silencio."""
    query = update.callback_query
    try:
        await query.answer("🙂 Ese botón ya venció, usa el menú de abajo 👇",
                           show_alert=False)
    except Exception:
        pass


def build_handlers():
    """Todos los handlers, en orden de prioridad."""
    global _FICHA_CONV, _REG_CONV, _OFREZCO_CONV
    reg_conv = ConversationHandler(
        entry_points=[
            CommandHandler("registrarme", reg_start, filters=filters.ChatType.PRIVATE),
            CallbackQueryHandler(reg_start, pattern=r"^menu:reg$"),
        ],
        states={
            REG_NOMBRE: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_nombre)],
            REG_CUENTA: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_cuenta)],
            REG_CIUDAD: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_ciudad)],
            REG_CONFIRMAR: [CallbackQueryHandler(reg_confirm_callback, pattern=r"^reg:(confirm|restart|cancel)$")],
        },
        fallbacks=[CommandHandler("cancelar", cmd_cancelar)],
        allow_reentry=True,
        name="registro",
        persistent=True,
    )

    ficha_conv = ConversationHandler(
        entry_points=[
            CommandHandler("ficha", ficha_start, filters=filters.ChatType.PRIVATE),
            CallbackQueryHandler(ficha_start, pattern=r"^menu:ficha$"),
            CallbackQueryHandler(ficha_start, pattern=r"^fichaauto:"),
        ],
        states={
            FICHA_NOMBRE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_nombre)],
            FICHA_EDAD: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_edad)],
            FICHA_TELEFONO: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_telefono)],
            FICHA_COLONIA: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_colonia)],
            FICHA_EMPRESA: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                CallbackQueryHandler(ficha_empresa_callback, pattern=r"^ficha:empresa:")],
            FICHA_PUESTO: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                CallbackQueryHandler(ficha_puesto_callback, pattern=r"^ficha:puesto:")],
            FICHA_FECHA: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_fecha)],
            FICHA_HORA: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                CallbackQueryHandler(ficha_hora_callback, pattern=r"^ficha:hora:")],
            FICHA_PUNTO: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                CallbackQueryHandler(ficha_punto_callback, pattern=r"^ficha:punto:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_punto_text),
            ],
            FICHA_HORA_MANUAL: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_hora_manual)
            ],
            FICHA_LIDER: [
                CallbackQueryHandler(ficha_back_callback, pattern=r"^ficha:back:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_lider)],
            FICHA_CONFIRMAR: [CallbackQueryHandler(
                ficha_confirm_callback,
                pattern=r"^ficha:(confirm|corregir|restart|cancel)$")],
            FICHA_CORREGIR: [CallbackQueryHandler(
                ficha_edit_callback, pattern=r"^ficha:edit:")],
        },
        fallbacks=[CommandHandler("cancelar", cmd_cancelar)],
        allow_reentry=True,
        name="ficha",
        persistent=True,
    )

    # Referencias para el cambio de flujo (botones y palabras clave):
    # terminar la conversación activa y registrar el estado nuevo.
    ofrezco_conv = ConversationHandler(
        entry_points=[
            CommandHandler("ofrezco", ofrezco_start, filters=filters.ChatType.PRIVATE),
            CallbackQueryHandler(ofrezco_start, pattern=r"^menu:ofrezco$"),
        ],
        states={
            REC_EDAD: [
                CallbackQueryHandler(ofrezco_edad, pattern=r"^ofrezco:edad:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ofrezco_edad)],
            REC_SEXO: [
                CallbackQueryHandler(ofrezco_back_callback, pattern=r"^ofrezco:back:"),
                CallbackQueryHandler(ofrezco_resultado_callback, pattern=r"^ofrezco:resultado$"),
                CallbackQueryHandler(ofrezco_sexo, pattern=r"^ofrezco:sexo:")],
            REC_ESCOLARIDAD: [
                CallbackQueryHandler(ofrezco_back_callback, pattern=r"^ofrezco:back:"),
                CallbackQueryHandler(ofrezco_resultado_callback, pattern=r"^ofrezco:resultado$"),
                CallbackQueryHandler(ofrezco_escolaridad, pattern=r"^ofrezco:esc:")],
            REC_EXPERIENCIA: [
                CallbackQueryHandler(ofrezco_back_callback, pattern=r"^ofrezco:back:"),
                CallbackQueryHandler(ofrezco_resultado_callback, pattern=r"^ofrezco:resultado$"),
                CallbackQueryHandler(ofrezco_experiencia, pattern=r"^ofrezco:exp:")],
            REC_TURNO: [
                CallbackQueryHandler(ofrezco_back_callback, pattern=r"^ofrezco:back:"),
                CallbackQueryHandler(ofrezco_resultado_callback, pattern=r"^ofrezco:resultado$"),
                CallbackQueryHandler(ofrezco_turno, pattern=r"^ofrezco:turno:")],
            REC_COLONIA: [
                CallbackQueryHandler(ofrezco_back_callback, pattern=r"^ofrezco:back:"),
                CallbackQueryHandler(ofrezco_resultado_callback, pattern=r"^ofrezco:resultado$"),
                CallbackQueryHandler(ofrezco_colonia, pattern=r"^ofrezco:colonia:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ofrezco_colonia)],
            REC_RUTA: [
                CallbackQueryHandler(ofrezco_back_callback, pattern=r"^ofrezco:back:"),
                CallbackQueryHandler(ofrezco_resultado_callback, pattern=r"^ofrezco:resultado$"),
                CallbackQueryHandler(ofrezco_ruta, pattern=r"^ofrezco:ruta:")],
            REC_RESTRICCIONES: [
                CallbackQueryHandler(ofrezco_back_callback, pattern=r"^ofrezco:back:"),
                CallbackQueryHandler(ofrezco_resultado_callback, pattern=r"^ofrezco:resultado$"),
                CallbackQueryHandler(ofrezco_restricciones, pattern=r"^ofrezco:rest:")],
        },
        fallbacks=[CommandHandler("cancelar", cmd_cancelar)],
        allow_reentry=True,
        name="ofrezco",
        persistent=True,
    )
    _FICHA_CONV = ficha_conv
    _REG_CONV = reg_conv
    _OFREZCO_CONV = ofrezco_conv
    _CONVERSATIONS.clear()
    _CONVERSATIONS.extend([reg_conv, ficha_conv, ofrezco_conv])

    return [
        CommandHandler("start", cmd_start),
        CommandHandler("miid", cmd_miid),
        CommandHandler("ayuda", cmd_ayuda),
        CommandHandler("registrar", cmd_registrar, filters=filters.ChatType.PRIVATE),
        CommandHandler("resumen", cmd_resumen),
        CommandHandler("fichashoy", cmd_fichas_hoy),
        CommandHandler("diagnostico", cmd_diagnostico),
        CommandHandler("capacitacion", cmd_capacitacion),
        CommandHandler("vacantes", cmd_vacantes),
        CommandHandler("avance", cmd_avance),
        CommandHandler("cancelar", cmd_cancelar),
        # Botones del teclado persistente: ganan siempre, incluso a mitad
        # de una ficha o un registro (van antes de los ConversationHandler).
        MessageHandler(
            filters.TEXT & filters.ChatType.PRIVATE & filters.Regex(_MENU_BUTTONS_RE),
            menu_button_handler,
        ),
        CallbackQueryHandler(menu_callback, pattern=r"^menu:(cap|ayuda|vac|main|avance|fichashoy)$"),
        CallbackQueryHandler(
            vacantes_callback,
            pattern=r"^(company:[A-Z]+|agency:.+|vac:list)$",
        ),
        CallbackQueryHandler(train_callback, pattern=r"^train:(next:\d+|done)$"),
        CallbackQueryHandler(ofrezco_ver_callback, pattern=r"^ofrezco:ver:\d+$"),
        CallbackQueryHandler(copiar_callback, pattern=r"^copiar:[A-Z]+(:P[23])?$"),
        reg_conv,
        ficha_conv,
        ofrezco_conv,
        CallbackQueryHandler(callback_vencido),
        # Texto libre en privado: intenciones por palabras, o preguntas a la IA.
        # Va después de las conversaciones: un texto a mitad de ficha o
        # registro se lo come la conversación como dato, nunca el router.
        MessageHandler(
            filters.TEXT & filters.ChatType.PRIVATE & ~filters.COMMAND, keyword_router
        ),
        # En grupos: solo menciones/respuestas al bot.
        MessageHandler(
            filters.ChatType.GROUPS
            & (filters.Entity(MessageEntity.MENTION) | filters.REPLY),
            group_message,
        ),
    ]
