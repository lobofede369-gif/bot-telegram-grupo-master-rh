"""Handlers del bot: menú, registro, capacitación, fichas, preguntas y admin.

Solo reclutadores (allowlist). Los candidatos nunca usan este bot.
En grupos el bot solo responde a comandos y a menciones directas.
"""
import datetime
import logging
import time
from zoneinfo import ZoneInfo

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MessageEntity,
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
    draft_summary,
    es_pregunta_avance,
    next_missing_field,
    texto_avance,
    texto_dinero,
    texto_resumen,
)
from points import suggest_cedis_point, texto_sugerencia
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
)
from texts import (
    BOT_DISPLAY_NAME,
    COMPANY_PAGES,
    NOT_REGISTERED_TEXT,
    TRAINING_STEPS,
    main_menu_text,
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
) = range(4, 16)

QA_COOLDOWN_SECONDS = 5

logger = logging.getLogger(__name__)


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
    rec = recs.get(str(user_id))
    if rec:
        return rec.get("nombre", "")
    reg = load_registered().get(str(user_id), {})
    return reg.get("nombre", "")


# ---------------------------------------------------------------------------
# Menú principal
# ---------------------------------------------------------------------------
def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📚 Capacitación", callback_data="menu:cap")],
            [InlineKeyboardButton("🏭 Ver vacantes", callback_data="menu:vac")],
            [InlineKeyboardButton("📋 Mandar ficha de candidato", callback_data="menu:ficha")],
            [InlineKeyboardButton("📊 Mi avance", callback_data="menu:avance")],
            [InlineKeyboardButton("📝 Registrarme", callback_data="menu:reg")],
            [InlineKeyboardButton("❓ Ayuda", callback_data="menu:ayuda")],
        ]
    )


def companies_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("PCN", callback_data="company:PCN"),
                InlineKeyboardButton("NIDEC", callback_data="company:NIDEC"),
            ],
            [
                InlineKeyboardButton("CEDIS Salinas", callback_data="company:CEDIS"),
                InlineKeyboardButton("PIASA", callback_data="company:PIASA"),
            ],
            [InlineKeyboardButton("⬅️ Menú principal", callback_data="menu:main")],
        ]
    )


def company_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("⬅️ Ver vacantes", callback_data="vac:list")]]
    )


VACANTES_INTRO = (
    "Vacantes de Grupo Master RH — prestaciones, horarios y nómina por empresa.\n\n"
    "¿De cuál quieres ver la información?"
)


def santiago_menu_text() -> str:
    return (
        f"Hola Santiago, soy {BOT_DISPLAY_NAME}.\n\n"
        "Comandos de admin:\n"
        "• /registrar <id de Telegram> [nombre] — da acceso a un reclutador\n"
        "• /resumen — resumen del día (también te lo mando solo a las "
        "9 de la noche)\n"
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
            "Tu avance se ve en privado, escríbeme directo."
        )
        return
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    await update.message.reply_text(avance_text_for(update.effective_user.id))


# ---------------------------------------------------------------------------
# Resumen para Santiago (/resumen + envío nocturno automático)
# ---------------------------------------------------------------------------
def build_resumen_text(today=None) -> str:
    """Texto del resumen para Santiago (fecha en Ciudad de México)."""
    if today is None:
        today = datetime.datetime.now(ZoneInfo("America/Mexico_City")).date()
    return texto_resumen(
        load_fichas(),
        load_recruiters(),
        load_registered(),
        load_collection("drafts", {}),
        today,
    )


async def cmd_resumen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_santiago(update.effective_user.id):
        await update.message.reply_text("Ese comando es solo para Santiago.")
        return
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "El resumen es en privado, escríbeme directo."
        )
        return
    await update.message.reply_text(build_resumen_text())


async def maybe_send_nightly_resumen(bot, now=None) -> bool:
    """Envía el resumen nocturno a Santiago si toca y aún no se mandó
    hoy. El ping de /health de UptimeRobot (cada 5 min) es el reloj:
    si la hora de CDMX cae en la ventana RESUMEN_HOUR:00–
    RESUMEN_HOUR:05 y hoy aún no se mandó, se manda y se guarda la
    fecha en meta (persiste entre redeploys). Nunca levanta
    excepciones: /health no debe fallar por esto."""
    try:
        if bot is None or config.SANTIAGO_TELEGRAM_ID is None:
            return False
        tz = ZoneInfo("America/Mexico_City")
        if now is None:
            now = datetime.datetime.now(tz)
        elif now.tzinfo is None:
            now = now.replace(tzinfo=tz)
        now = now.astimezone(tz)
        if now.hour != config.RESUMEN_HOUR or now.minute >= 5:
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


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "Hola, soy el asistente de Grupo Master RH. Escríbeme en privado "
            "para capacitarte, preguntar o mandar fichas."
        )
        return
    if is_santiago(user.id):
        await update.message.reply_text(
            santiago_menu_text(),
            reply_markup=main_menu_keyboard(),
        )
        return
    if not is_allowed(user.id):
        await update.message.reply_text(NOT_REGISTERED_TEXT)
        return
    nombre = recruiter_name(user.id) or (user.first_name or "reclutador")
    await update.message.reply_text(
        main_menu_text(nombre), reply_markup=main_menu_keyboard()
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
    await update.message.reply_text(
        "Comandos:\n"
        "• /capacitacion — inducción en 12 pasos (protocolo Human Element)\n"
        "• /vacantes — prestaciones, horarios y nómina por empresa (PCN, "
        "NIDEC, CEDIS, PIASA)\n"
        "• /ficha — manda la ficha de un candidato a Santiago\n"
        "• /avance — tu capacitación, tus fichas y cuánto llevas ganado\n"
        "• /registrarme — registra tus datos para nómina (nombre, cuenta o "
        "CLABE, ciudad)\n"
        "• /miid — ver tu ID de Telegram\n"
        "• /cancelar — cancela lo que estés haciendo\n\n"
        "También puedes escribirme tu duda directamente y te contesto. "
        "Las rutas de las 4 empresas te las contesto aquí mismo: "
        "pregúntame si hay ruta en una colonia o municipio y para qué "
        "empresa. Los puntos de CEDIS te los sugiero en la ficha.",
    )


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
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
    elif action == "ayuda":
        await update.effective_message.reply_text(
            "Comandos: /capacitacion, /vacantes, /ficha, /avance, "
            "/registrarme, /miid, /cancelar. O escríbeme tu duda directamente."
        )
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
            "Las vacantes se ven en privado, escríbeme directo."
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
    if query.data == "vac:list":
        await query.edit_message_text(
            VACANTES_INTRO, reply_markup=companies_keyboard()
        )
        return
    empresa = query.data.split(":")[1]
    page = COMPANY_PAGES[empresa]
    await query.edit_message_text(
        f"{page['title']}\n\n{page['text']}",
        reply_markup=company_back_keyboard(),
    )


# ---------------------------------------------------------------------------
# Admin: /registrar
# ---------------------------------------------------------------------------
async def cmd_registrar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_santiago(user.id):
        await update.message.reply_text("Ese comando es solo para Santiago.")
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
    reg[target_id] = {
        "nombre": nombre,
        "username": "",
        "registrado_en": datetime.date.today().isoformat(),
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
    msg = await _entry_message(update)
    if not is_allowed(update.effective_user.id):
        await msg.reply_text(NOT_REGISTERED_TEXT)
        return ConversationHandler.END
    context.user_data["reg"] = {}
    await msg.reply_text(
        "Vamos a registrarte para nómina. Te pido 3 datos, uno por uno.\n\n"
        "1 de 3 · ¿Cuál es tu nombre completo?"
    )
    return REG_NOMBRE


async def reg_nombre(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_nombre(text):
        await update.message.reply_text(
            "Ese nombre no me suena completo. Escríbeme tu nombre completo, "
            "nombre y apellidos."
        )
        return REG_NOMBRE
    context.user_data["reg"]["nombre"] = text
    await update.message.reply_text(
        "2 de 3 · ¿Cuál es tu número de cuenta o CLABE para pagarte?\n"
        "(Solo dígitos, sin espacios.)"
    )
    return REG_CUENTA


async def reg_cuenta(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_cuenta(text):
        await update.message.reply_text(
            "Ese número no me cuadra: la cuenta o CLABE son de 10 a 18 dígitos. "
            "Escríbelo de nuevo, solo números."
        )
        return REG_CUENTA
    context.user_data["reg"]["cuenta"] = "".join(c for c in text if c.isdigit())
    await update.message.reply_text("3 de 3 · ¿En qué ciudad vives actualmente?")
    return REG_CIUDAD


async def reg_ciudad(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_ciudad(text):
        await update.message.reply_text(
            "No te entendí. ¿En qué ciudad vives? Por ejemplo: Apodaca."
        )
        return REG_CIUDAD
    context.user_data["reg"]["ciudad"] = text
    reg = context.user_data["reg"]
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Confirmar", callback_data="reg:confirm")],
            [InlineKeyboardButton("✏️ Empezar de nuevo", callback_data="reg:restart")],
            [InlineKeyboardButton("❌ Cancelar", callback_data="reg:cancel")],
        ]
    )
    await update.message.reply_text(
        "Revisa tus datos:\n\n"
        f"Nombre: {reg['nombre']}\n"
        f"Cuenta/CLABE: {reg['cuenta']}\n"
        f"Ciudad: {reg['ciudad']}\n\n"
        "¿Están bien?",
        reply_markup=keyboard,
    )
    return REG_CONFIRMAR


async def reg_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    action = query.data.split(":", 1)[1]
    user = update.effective_user
    if action == "restart":
        context.user_data["reg"] = {}
        await query.edit_message_text(
            "Va de nuevo.\n\n1 de 3 · ¿Cuál es tu nombre completo?"
        )
        return REG_NOMBRE
    if action == "cancel":
        context.user_data.pop("reg", None)
        await query.edit_message_text("Cancelado, no guardé nada.")
        return ConversationHandler.END
    # confirm
    reg = context.user_data.get("reg", {})
    recs = load_recruiters()
    recs[str(user.id)] = {
        **reg,
        "username": user.username or "",
        "registrado_en": datetime.date.today().isoformat(),
    }
    save_recruiters(recs)
    registered = load_registered()
    if str(user.id) in registered:
        registered[str(user.id)]["nombre"] = reg.get("nombre", "")
        save_collection("registered", registered)
    context.user_data.pop("reg", None)
    await query.edit_message_text(
        "✅ Listo, ya quedaste registrado. Santiago ya tiene tus datos para "
        "nómina."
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
    if done:
        await target.reply_text(
            "Ya terminaste la capacitación. Te la repaso desde el inicio, "
            "por si quieres repasar algún paso."
        )
        step = 0
    elif step > 0:
        await target.reply_text(
            f"Vas en el paso {step + 1} de 12, seguimos ahí."
        )
    else:
        step = 0
    await target.reply_text(training_text(step), reply_markup=training_keyboard(step))


async def cmd_capacitacion(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.type != "private":
        await update.message.reply_text(
            "La capacitación es en privado, escríbeme directo."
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
    if parts[1] == "done":
        recs = load_recruiters()
        rec = recs.get(str(user.id), {})
        rec["capacitacion"] = "completa"
        rec["capacitacion_en"] = datetime.date.today().isoformat()
        rec["training_step"] = 12
        recs[str(user.id)] = rec
        save_recruiters(recs)
        await query.edit_message_text(
            "¡Listo! Terminaste la capacitación 🎉\n\n"
            "Recuerda el protocolo: publica, únete a grupos, informa, valida, "
            "captura la ficha, confirma asistencia, recuerda por quién va y da "
            "seguimiento hasta tu pago. Si te queda alguna duda, pregúntame "
            "aquí mismo."
        )
        return
    step = int(parts[2])
    set_training_step(user.id, step)
    await query.edit_message_text(
        training_text(step), reply_markup=training_keyboard(step)
    )


# ---------------------------------------------------------------------------
# Ficha de candidato (/ficha) — la llena el RECLUTADOR, no el candidato.
# ---------------------------------------------------------------------------
def _save_ficha_draft(update, context) -> None:
    """Guarda el borrador de la ficha (corto plazo) tras cada dato."""
    ficha = context.user_data.get("ficha")
    if ficha:
        save_draft(update.effective_user.id, ficha)


def _empresa_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("PCN", callback_data="ficha:empresa:PCN"),
                InlineKeyboardButton("NIDEC", callback_data="ficha:empresa:NIDEC"),
            ],
            [
                InlineKeyboardButton("CEDIS Salinas", callback_data="ficha:empresa:CEDIS"),
                InlineKeyboardButton("PIASA", callback_data="ficha:empresa:PIASA"),
            ],
        ]
    )


def _puesto_keyboard(empresa: str) -> InlineKeyboardMarkup:
    puestos: list[str] = []
    for _clave, (nombre, ps) in FICHA_EMPRESAS.items():
        if nombre == empresa:
            puestos = ps
            break
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(p, callback_data=f"ficha:puesto:{p}")]
            for p in puestos
        ]
    )


async def _pedir_punto_y_hora(msg, context) -> int:
    """Tras la fecha: CEDIS sugiere punto+hora según la colonia; el
    resto pide la hora (9:00/10:00)."""
    ficha = context.user_data["ficha"]
    if ficha["empresa"] == "CEDIS Salinas":
        sug = suggest_cedis_point(ficha["colonia"])
        if sug:
            ficha["punto"] = sug["punto"]
            ficha["hora"] = sug["cita"] + " a. m."
            context.user_data["ficha_sugerencia"] = sug
            keyboard = InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("✅ Confirmar este punto", callback_data="ficha:punto:confirm")],
                    [InlineKeyboardButton("✏️ Escribir otro punto", callback_data="ficha:punto:otro")],
                ]
            )
            await msg.reply_text(
                "8 y 9 de 10 · Punto y hora de la cita (te sugiero el más "
                "cercano según su colonia):\n\n"
                + texto_sugerencia(sug)
                + "\n\n¿Confirmo este punto?",
                reply_markup=keyboard,
            )
            return FICHA_PUNTO
        context.user_data["ficha_manual_punto"] = True
        await msg.reply_text(
            "8 y 9 de 10 · No reconozco esa colonia, así que el punto de "
            "reclutamiento se confirma con Santiago. Escríbeme el punto:"
        )
        return FICHA_PUNTO
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("9:00 a. m.", callback_data="ficha:hora:9:00"),
                InlineKeyboardButton("10:00 a. m.", callback_data="ficha:hora:10:00"),
            ]
        ]
    )
    await msg.reply_text(
        "8 de 10 · ¿A qué hora es la cita?", reply_markup=keyboard
    )
    return FICHA_HORA


async def _pedir_hora(msg) -> int:
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("9:00 a. m.", callback_data="ficha:hora:9:00"),
                InlineKeyboardButton("10:00 a. m.", callback_data="ficha:hora:10:00"),
            ]
        ]
    )
    await msg.reply_text(
        "8 de 10 · ¿A qué hora es la cita?", reply_markup=keyboard
    )
    return FICHA_HORA


async def _pedir_punto(msg, context) -> int:
    """Punto de encuentro cuando ya hay hora (PCN/NIDEC/PIASA)."""
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("AutoZone del centro de Apodaca", callback_data="ficha:punto:autozone")]]
    )
    await msg.reply_text(
        "9 de 10 · ¿Punto de encuentro?\n"
        "Recuerda: el punto oficial es el AutoZone del centro de Apodaca, "
        "el candidato NO va directo a la planta.",
        reply_markup=keyboard,
    )
    return FICHA_PUNTO


def _confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Enviar a Santiago", callback_data="ficha:confirm")],
            [InlineKeyboardButton("✏️ Empezar de nuevo", callback_data="ficha:restart")],
            [InlineKeyboardButton("❌ Cancelar", callback_data="ficha:cancel")],
        ]
    )


async def _resume_ficha(msg, update, context) -> int:
    """Retoma el borrador de ficha donde iba, sin volver a pedir los
    datos ya dados. Devuelve el estado en el que queda la conversación."""
    ficha = context.user_data["ficha"]
    resumen = draft_summary(ficha)
    if resumen:
        await msg.reply_text(f"Seguimos donde ibas. Ya tengo: {resumen}.")
    missing = next_missing_field(ficha)
    if missing is None:
        await msg.reply_text(
            f"Ya tienes la ficha completa, revísala:\n\n"
            f"{format_ficha(ficha)}\n\n¿La mando a Santiago?",
            reply_markup=_confirm_keyboard(),
        )
        return FICHA_CONFIRMAR
    if missing == "nombre":
        await msg.reply_text("1 de 10 · Nombre completo del candidato:")
        return FICHA_NOMBRE
    if missing == "edad":
        await msg.reply_text("2 de 10 · Edad del candidato:")
        return FICHA_EDAD
    if missing == "telefono":
        await msg.reply_text("3 de 10 · Teléfono / WhatsApp del candidato:")
        return FICHA_TELEFONO
    if missing == "colonia":
        await msg.reply_text("4 de 10 · Colonia donde vive el candidato:")
        return FICHA_COLONIA
    if missing == "empresa":
        await msg.reply_text(
            "5 de 10 · ¿Para qué empresa es la entrevista?",
            reply_markup=_empresa_keyboard(),
        )
        return FICHA_EMPRESA
    if missing == "puesto":
        await msg.reply_text(
            f"Empresa: {ficha.get('empresa')}\n\n6 de 10 · ¿Qué puesto?",
            reply_markup=_puesto_keyboard(ficha.get("empresa") or ""),
        )
        return FICHA_PUESTO
    if missing == "fecha":
        await msg.reply_text(
            "7 de 10 · ¿Qué fecha es la entrevista? (DD/MM, por ejemplo 05/12)"
        )
        return FICHA_FECHA
    if missing == "punto_hora":
        if ficha.get("empresa") == "CEDIS Salinas":
            if not ficha.get("punto") and not ficha.get("hora"):
                return await _pedir_punto_y_hora(msg, context)
            if not ficha.get("punto"):
                context.user_data["ficha_manual_punto"] = True
                await msg.reply_text("Escríbeme el punto de reclutamiento:")
                return FICHA_PUNTO
            await msg.reply_text(
                "9 de 10 · ¿A qué hora es la cita? Escríbela como HH:MM, por "
                "ejemplo 9:30."
            )
            return FICHA_HORA_MANUAL
        if not ficha.get("hora"):
            return await _pedir_hora(msg)
        return await _pedir_punto(msg, context)
    await msg.reply_text(
        "10 de 10 · ¿Quién es el líder de este candidato?\n"
        "Escribe el nombre o escribe «no» si no hay líder."
    )
    return FICHA_LIDER


async def ficha_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.effective_chat.type != "private":
        return ConversationHandler.END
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
    draft = load_draft(update.effective_user.id)
    context.user_data.pop("ficha_manual_punto", None)
    context.user_data.pop("ficha_sugerencia", None)
    if draft:
        # Retoma el borrador: nunca se vuelve a pedir un dato ya dado.
        context.user_data["ficha"] = {
            **draft,
            "reclutador": recruiter_name(update.effective_user.id),
        }
        return await _resume_ficha(msg, update, context)
    context.user_data["ficha"] = {
        "reclutador": recruiter_name(update.effective_user.id)
    }
    await msg.reply_text(
        "Vamos a armar la ficha de tu candidato. Te pido los datos uno por uno.\n\n"
        "1 de 10 · Nombre completo del candidato:"
    )
    return FICHA_NOMBRE


async def ficha_nombre(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_nombre(text):
        await update.message.reply_text(
            "Ese nombre no me suena completo. Escríbeme el nombre completo "
            "del candidato."
        )
        return FICHA_NOMBRE
    context.user_data["ficha"]["nombre"] = text
    _save_ficha_draft(update, context)
    await update.message.reply_text("2 de 10 · Edad del candidato:")
    return FICHA_EDAD


async def ficha_edad(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_edad(text):
        await update.message.reply_text(
            "La edad debe ser un número entre 18 y 70. Escríbela de nuevo."
        )
        return FICHA_EDAD
    context.user_data["ficha"]["edad"] = "".join(c for c in text if c.isdigit())
    _save_ficha_draft(update, context)
    await update.message.reply_text("3 de 10 · Teléfono / WhatsApp del candidato:")
    return FICHA_TELEFONO


async def ficha_telefono(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_telefono(text):
        await update.message.reply_text(
            "Ese teléfono no me cuadra: son 10 dígitos (puedes poner +52 al "
            "inicio). Escríbelo de nuevo."
        )
        return FICHA_TELEFONO
    context.user_data["ficha"]["telefono"] = text
    _save_ficha_draft(update, context)
    await update.message.reply_text("4 de 10 · Colonia donde vive el candidato:")
    return FICHA_COLONIA


async def ficha_colonia(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if len(text) < 3:
        await update.message.reply_text("No te entendí. ¿En qué colonia vive?")
        return FICHA_COLONIA
    context.user_data["ficha"]["colonia"] = text
    _save_ficha_draft(update, context)
    await update.message.reply_text(
        "5 de 10 · ¿Para qué empresa es la entrevista?",
        reply_markup=_empresa_keyboard(),
    )
    return FICHA_EMPRESA


# clave de botón -> (nombre en la ficha, puestos que ofrece)
FICHA_EMPRESAS = {
    "PCN": ("PCN", ["Ayudante General", "Montacarguista HS"]),
    "NIDEC": ("NIDEC", ["Ayudante General"]),
    "CEDIS": ("CEDIS Salinas", ["Picker", "Maniobras de armado"]),
    "PIASA": ("PIASA", ["Ayudante General"]),
}


async def ficha_empresa_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    clave = query.data.split(":")[2]
    nombre, puestos = FICHA_EMPRESAS[clave]
    context.user_data["ficha"]["empresa"] = nombre
    _save_ficha_draft(update, context)
    await query.edit_message_text(
        f"Empresa: {nombre}\n\n6 de 10 · ¿Qué puesto?",
        reply_markup=_puesto_keyboard(nombre),
    )
    return FICHA_PUESTO


async def ficha_puesto_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    puesto = query.data.split(":")[2]
    context.user_data["ficha"]["puesto"] = puesto
    _save_ficha_draft(update, context)
    await query.edit_message_text(
        f"Puesto: {puesto}\n\n7 de 10 · ¿Qué fecha es la entrevista? (DD/MM, por ejemplo 05/12)"
    )
    return FICHA_FECHA


async def ficha_fecha(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not valid_fecha(text):
        await update.message.reply_text(
            "La fecha debe ser DD/MM, por ejemplo 05/12. Escríbela de nuevo."
        )
        return FICHA_FECHA
    context.user_data["ficha"]["fecha"] = text
    _save_ficha_draft(update, context)
    return await _pedir_punto_y_hora(update.message, context)


async def ficha_hora_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    # maxsplit=2: la hora misma lleva ":" ("ficha:hora:10:00" -> "10:00").
    hora = query.data.split(":", 2)[2]
    context.user_data["ficha"]["hora"] = hora + " a. m."
    _save_ficha_draft(update, context)
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("AutoZone del centro de Apodaca", callback_data="ficha:punto:autozone")]]
    )
    await query.edit_message_text(
        "9 de 10 · ¿Punto de encuentro?\n"
        "Recuerda: el punto oficial es el AutoZone del centro de Apodaca, "
        "el candidato NO va directo a la planta.",
        reply_markup=keyboard,
    )
    return FICHA_PUNTO


async def ficha_punto_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    action = query.data.split(":")[2]
    if action == "autozone":
        # PCN, NIDEC y PIASA: punto fijo de entrevista.
        context.user_data["ficha"]["punto"] = "AutoZone del centro de Apodaca"
    elif action == "confirm":
        # CEDIS: punto y hora ya quedaron guardados al mostrar la sugerencia.
        pass
    elif action == "otro":
        context.user_data["ficha_manual_punto"] = True
        _save_ficha_draft(update, context)
        await query.edit_message_text("Escríbeme el punto de reclutamiento:")
        return FICHA_PUNTO
    _save_ficha_draft(update, context)
    await query.edit_message_text(
        "10 de 10 · ¿Quién es el líder de este candidato?\n"
        "Escribe el nombre o escribe «no» si no hay líder."
    )
    return FICHA_LIDER


async def ficha_punto_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    ficha = context.user_data["ficha"]
    if len(text) < 3:
        if ficha.get("empresa") == "CEDIS Salinas":
            await update.message.reply_text(
                "Escríbeme el punto de reclutamiento:"
            )
        else:
            await update.message.reply_text(
                "El punto oficial es el AutoZone del centro de Apodaca. Toca el "
                "botón o escríbelo."
            )
        return FICHA_PUNTO
    ficha["punto"] = text
    _save_ficha_draft(update, context)
    if (
        ficha.get("empresa") == "CEDIS Salinas"
        and context.user_data.get("ficha_manual_punto")
    ):
        # Punto escrito a mano: la hora no viene del punto, se pide aparte.
        context.user_data.pop("ficha_manual_punto", None)
        await update.message.reply_text(
            "9 de 10 · ¿A qué hora es la cita? Escríbela como HH:MM, por "
            "ejemplo 9:30."
        )
        return FICHA_HORA_MANUAL
    await update.message.reply_text(
        "10 de 10 · ¿Quién es el líder de este candidato?\n"
        "Escribe el nombre o escribe «no» si no hay líder."
    )
    return FICHA_LIDER


async def ficha_hora_manual(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Hora de cita escrita a mano (solo CEDIS con punto manual)."""
    text = (update.message.text or "").strip()
    hora = normalizar_hora(text)
    if not hora:
        await update.message.reply_text(
            "La hora debe ser HH:MM, por ejemplo 9:30. Escríbela de nuevo."
        )
        return FICHA_HORA_MANUAL
    context.user_data["ficha"]["hora"] = hora
    _save_ficha_draft(update, context)
    await update.message.reply_text(
        "10 de 10 · ¿Quién es el líder de este candidato?\n"
        "Escribe el nombre o escribe «no» si no hay líder."
    )
    return FICHA_LIDER


async def ficha_lider(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    context.user_data["ficha"]["lider"] = "" if text.lower() == "no" else text
    _save_ficha_draft(update, context)
    ficha = format_ficha(context.user_data["ficha"])
    await update.message.reply_text(
        f"Revisa la ficha:\n\n{ficha}\n\n¿La mando a Santiago?",
        reply_markup=_confirm_keyboard(),
    )
    return FICHA_CONFIRMAR


async def ficha_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    action = query.data.split(":")[1]
    if action == "restart":
        clear_draft(update.effective_user.id)
        context.user_data["ficha"] = {
            "reclutador": recruiter_name(update.effective_user.id)
        }
        context.user_data.pop("ficha_manual_punto", None)
        context.user_data.pop("ficha_sugerencia", None)
        await query.edit_message_text(
            "Va de nuevo.\n\n1 de 10 · Nombre completo del candidato:"
        )
        return FICHA_NOMBRE
    if action == "cancel":
        clear_draft(update.effective_user.id)
        context.user_data.pop("ficha", None)
        await query.edit_message_text("Cancelado, no guardé nada.")
        return ConversationHandler.END
    ficha = format_ficha(context.user_data.get("ficha", {}))
    fichas = load_fichas()
    fichas.append(
        {
            **context.user_data.get("ficha", {}),
            "enviado_en": datetime.datetime.now().isoformat(timespec="seconds"),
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
            f"✅ Ya se la mandé a Santiago:\n\n{ficha}\n\n"
            "La guardé en tu historial, la ves con /avance."
        )
    else:
        await query.edit_message_text(
            "No pude mandársela a Santiago por Telegram. Guárdala y "
            f"mándasela por WhatsApp:\n\n{ficha}"
        )
    return ConversationHandler.END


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
    now = time.monotonic()
    last = context.user_data.get("qa_last", 0)
    if now - last < QA_COOLDOWN_SECONDS:
        return
    context.user_data["qa_last"] = now
    question = (update.message.text or "").strip()
    if not question:
        return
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
            "No pude consultar en este momento, inténtalo de nuevo en un rato."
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
        "Hola, en el grupo solo respondo comandos: /capacitacion, /vacantes, "
        "/ficha, /registrarme y /ayuda. Para platicar, escríbeme en privado."
    )


# ---------------------------------------------------------------------------
# /cancelar
# ---------------------------------------------------------------------------
async def cmd_cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    clear_draft(update.effective_user.id)
    context.user_data.pop("reg", None)
    context.user_data.pop("ficha", None)
    context.user_data.pop("ficha_manual_punto", None)
    context.user_data.pop("ficha_sugerencia", None)
    await update.message.reply_text("Cancelado, no guardé nada.")
    return ConversationHandler.END


def build_handlers():
    """Todos los handlers, en orden de prioridad."""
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
    )

    ficha_conv = ConversationHandler(
        entry_points=[
            CommandHandler("ficha", ficha_start, filters=filters.ChatType.PRIVATE),
            CallbackQueryHandler(ficha_start, pattern=r"^menu:ficha$"),
        ],
        states={
            FICHA_NOMBRE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_nombre)],
            FICHA_EDAD: [MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_edad)],
            FICHA_TELEFONO: [MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_telefono)],
            FICHA_COLONIA: [MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_colonia)],
            FICHA_EMPRESA: [CallbackQueryHandler(ficha_empresa_callback, pattern=r"^ficha:empresa:")],
            FICHA_PUESTO: [CallbackQueryHandler(ficha_puesto_callback, pattern=r"^ficha:puesto:")],
            FICHA_FECHA: [MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_fecha)],
            FICHA_HORA: [CallbackQueryHandler(ficha_hora_callback, pattern=r"^ficha:hora:")],
            FICHA_PUNTO: [
                CallbackQueryHandler(ficha_punto_callback, pattern=r"^ficha:punto:"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_punto_text),
            ],
            FICHA_HORA_MANUAL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_hora_manual)
            ],
            FICHA_LIDER: [MessageHandler(filters.TEXT & ~filters.COMMAND, ficha_lider)],
            FICHA_CONFIRMAR: [CallbackQueryHandler(ficha_confirm_callback, pattern=r"^ficha:(confirm|restart|cancel)$")],
        },
        fallbacks=[CommandHandler("cancelar", cmd_cancelar)],
        allow_reentry=True,
    )

    return [
        CommandHandler("start", cmd_start),
        CommandHandler("miid", cmd_miid),
        CommandHandler("ayuda", cmd_ayuda),
        CommandHandler("registrar", cmd_registrar, filters=filters.ChatType.PRIVATE),
        CommandHandler("resumen", cmd_resumen),
        CommandHandler("capacitacion", cmd_capacitacion),
        CommandHandler("vacantes", cmd_vacantes),
        CommandHandler("avance", cmd_avance),
        CommandHandler("cancelar", cmd_cancelar),
        CallbackQueryHandler(menu_callback, pattern=r"^menu:(cap|ayuda|vac|main|avance)$"),
        CallbackQueryHandler(
            vacantes_callback,
            pattern=r"^(company:(PCN|NIDEC|CEDIS|PIASA)|vac:list)$",
        ),
        CallbackQueryHandler(train_callback, pattern=r"^train:(next:\d+|done)$"),
        reg_conv,
        ficha_conv,
        # Texto libre en privado = preguntas a la IA.
        MessageHandler(
            filters.TEXT & filters.ChatType.PRIVATE & ~filters.COMMAND, qa_text
        ),
        # En grupos: solo menciones/respuestas al bot.
        MessageHandler(
            filters.ChatType.GROUPS
            & (filters.Entity(MessageEntity.MENTION) | filters.REPLY),
            group_message,
        ),
    ]
