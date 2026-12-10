"""Simulación offline de los flujos (sin Telegram ni claves):
    python tests/test_flows.py
Maneja los handlers reales con objetos falsos y verifica que el registro,
la capacitación y la ficha funcionan de punta a punta.
"""
import asyncio
import json
import os
import sys
import tempfile
import datetime
from zoneinfo import ZoneInfo
FECHA_FUTURA = (datetime.datetime.now(ZoneInfo('America/Mexico_City')).date() + datetime.timedelta(days=7)).strftime('%d/%m')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402

TMP = tempfile.mkdtemp(prefix="bot-test-")
config.DATA_DIR = TMP
config.REGISTERED_FILE = os.path.join(TMP, "registered.json")
config.RECRUITERS_FILE = os.path.join(TMP, "recruiters.json")
config.FICHAS_FILE = os.path.join(TMP, "fichas.json")
config.DRAFTS_FILE = os.path.join(TMP, "drafts.json")
config.META_FILE = os.path.join(TMP, "meta.json")
config.SANTIAGO_TELEGRAM_ID = 999
config.FABLEAI_API_KEY = "test"

import handlers as H  # noqa: E402
from store import save_json  # noqa: E402

FAILURES = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


# --- Objetos falsos ---
class FakeUser:
    def __init__(self, uid, first_name="Test", username="testuser"):
        self.id = uid
        self.first_name = first_name
        self.username = username


class FakeChat:
    def __init__(self, ctype="private"):
        self.type = ctype


class FakeMessage:
    def __init__(self, text="", chat=None, from_user=None):
        self.text = text
        self.chat = chat or FakeChat()
        self.from_user = from_user
        self.reply_to_message = None
        self.replies = []
        self.edits = []
        self.markups = []

    async def reply_text(self, text, **kwargs):
        self.replies.append(text)
        self.markups.append(kwargs.get("reply_markup"))
        return self

    # Fiel a PTB 21: Message edita con edit_text, NO tiene
    # edit_message_text (ese es de CallbackQuery). Si un handler lo
    # confunde, el test debe tronar como en Telegram real.
    async def edit_text(self, text, **kwargs):
        self.edits.append(text)
        self.markups.append(kwargs.get("reply_markup"))
        return self

    async def reply_chat_action(self, *a, **k):
        return None


class FakeQuery:
    def __init__(self, data, message, from_user):
        self.data = data
        self.message = message
        self.from_user = from_user

    async def answer(self):
        return None

    async def edit_message_text(self, text, **kwargs):
        self.message.edits.append(text)
        self.message.markups.append(kwargs.get("reply_markup"))
        return self.message


class FakeBot:
    def __init__(self):
        self.sent = []
        self.username = "testbot"
        self.id = 12345

    async def send_message(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text))
        return None


class FakeUpdate:
    def __init__(self, user, message=None, query=None):
        self.effective_user = user
        self.message = message
        self.callback_query = query
        self.effective_chat = (message or query.message).chat if (message or query) else FakeChat()
        self.effective_message = message or (query.message if query else None)


class FakeContext:
    def __init__(self, bot):
        self.bot = bot
        self.user_data = {}
        self.args = []


def msg_update(user, text, chat_type="private"):
    m = FakeMessage(text=text, chat=FakeChat(chat_type), from_user=user)
    return FakeUpdate(user, message=m), m


def query_update(user, data, message=None):
    m = message or FakeMessage(chat=FakeChat(), from_user=user)
    q = FakeQuery(data, m, user)
    return FakeUpdate(user, query=q), m


async def main():
    bot = FakeBot()
    ctx = FakeContext(bot)
    user = FakeUser(111, "Mari", "mari_rec")
    stranger = FakeUser(222, "Extraño", "stranger")

    save_json(config.REGISTERED_FILE, {"111": {"nombre": "", "username": "mari_rec"}})

    # 1. /start de desconocido -> no registrado
    upd, m = msg_update(stranger, "/start")
    await H.cmd_start(upd, ctx)
    check("desconocido recibe no-registrado", any("solo para el equipo" in r for r in m.replies))

    # 2. /start de registrado -> menú
    upd, m = msg_update(user, "/start")
    await H.cmd_start(upd, ctx)
    check("registrado recibe menú", any("¿Qué necesitas hoy?" in r for r in m.replies))

    # 3. /miid
    upd, m = msg_update(user, "/miid")
    await H.cmd_miid(upd, ctx)
    check("/miid muestra el id", any("111" in r for r in m.replies))

    # 4. Registro completo
    upd, m = msg_update(user, "/registrarme")
    state = await H.reg_start(upd, ctx)
    check("registro inicia en NOMBRE", state == H.REG_NOMBRE)
    upd, m = msg_update(user, "Maribel Guerrero Reyes")
    state = await H.reg_nombre(upd, ctx)
    check("registro avanza a CUENTA", state == H.REG_CUENTA)
    upd, m = msg_update(user, "1234")
    state = await H.reg_cuenta(upd, ctx)
    check("cuenta corta se rechaza", state == H.REG_CUENTA)
    upd, m = msg_update(user, "012180012345678901")
    state = await H.reg_cuenta(upd, ctx)
    check("CLABE válida avanza a CIUDAD", state == H.REG_CIUDAD)
    upd, m = msg_update(user, "Apodaca")
    state = await H.reg_ciudad(upd, ctx)
    check("registro llega a CONFIRMAR", state == H.REG_CONFIRMAR)
    check("resumen muestra datos", any("Maribel Guerrero Reyes" in r for r in m.replies))
    upd, m = query_update(user, "reg:confirm")
    state = await H.reg_confirm_callback(upd, ctx)
    check("registro termina", state == -1)
    recs = json.load(open(config.RECRUITERS_FILE))
    check("reclutador guardado", recs["111"]["ciudad"] == "Apodaca")
    check("Santiago avisado del registro", any(
        c == 999 and "Maribel Guerrero Reyes" in t for c, t in bot.sent
    ))

    # 5. Capacitación: 12 pasos del protocolo; el paso 12 trae el pago
    upd, m = msg_update(user, "/capacitacion")
    await H.cmd_capacitacion(upd, ctx)
    check("capacitación paso 1 es publicar", any("Haz tus publicaciones" in r for r in m.replies))
    check("capacitación paso 1 sin $1,500", all("$1,500" not in r for r in m.replies))
    check("capacitación paso 1 no publica el bot", any("no publico" in r.lower() for r in m.replies))
    upd, m = query_update(user, "train:next:2")
    await H.train_callback(upd, ctx)
    check("capacitación avanza al paso 3", any("Publica de forma inteligente" in e for e in m.edits))
    # 5a. Capacitación retoma donde iba (memoria de largo plazo).
    upd, m = msg_update(user, "/capacitacion")
    await H.cmd_capacitacion(upd, ctx)
    check("capacitación retoma en paso 3", any("Vas en el paso 3 de 12" in r for r in m.replies))
    check("capacitación retoma el texto del paso 3", any("Publica de forma inteligente" in r for r in m.replies))
    upd, m = query_update(user, "train:next:11")
    await H.train_callback(upd, ctx)
    check("capacitación paso 12 trae pago domingo", any("domingo" in e.lower() for e in m.edits))
    check("capacitación paso 12 trae $1,450", any("$1,450" in e for e in m.edits))
    check("capacitación paso 12 trae CEDIS $500", any("$500" in e for e in m.edits))
    upd, m = query_update(user, "train:done")
    await H.train_callback(upd, ctx)
    recs = json.load(open(config.RECRUITERS_FILE))
    check("capacitación marcada completa", recs["111"].get("capacitacion") == "completa")
    # 5a2. Terminada la capacitación, /capacitacion la repasa desde el inicio.
    upd, m = msg_update(user, "/capacitacion")
    await H.cmd_capacitacion(upd, ctx)
    check("capacitación terminada avisa y repasa", any("Ya terminaste la capacitación" in r for r in m.replies))
    check("capacitación terminada vuelve al paso 1", any("Haz tus publicaciones" in r for r in m.replies))

    # 5b. Vacantes: menú con botón y una página por empresa
    kb = H.main_menu_keyboard()
    check("menú trae Ver vacantes", any(
        b.callback_data == "menu:vac"
        for row in kb.inline_keyboard for b in row
    ))
    upd, m = query_update(user, "menu:vac")
    await H.menu_callback(upd, ctx)
    check("botón Ver vacantes abre lista", any("9 empresas" in e for e in m.edits))
    upd, m = msg_update(user, "/vacantes")
    await H.cmd_vacantes(upd, ctx)
    check("vacantes muestra lista", any("9 empresas" in r for r in m.replies))
    upd, m = query_update(user, "agency:Human Element")
    await H.vacantes_callback(upd, ctx)
    check("agencia Human Element lista CEDIS/ASPEN", any("Human Element" in e for e in m.edits))
    upd, m = query_update(user, "company:CEDIS")
    await H.vacantes_callback(upd, ctx)
    check("página CEDIS trae Santander", any("Santander" in e for e in m.edits))
    check("página CEDIS trae $472.95", any("$472.95" in e for e in m.edits))
    upd, m = query_update(user, "company:LENOVO")
    await H.vacantes_callback(upd, ctx)
    check("página Lenovo fijo día", any("fijo de día" in e for e in m.edits))
    check("página Lenovo recorridos", any("recorridos" in e for e in m.edits))
    upd, m = query_update(user, "company:BREMBO")
    await H.vacantes_callback(upd, ctx)
    check("página Brembo $1,450", any("$1,450" in e for e in m.edits))
    upd, m = query_update(user, "company:NIDEC")
    await H.vacantes_callback(upd, ctx)
    check("página NIDEC trae HSBC", any("HSBC" in e for e in m.edits))
    check("página NIDEC $900", any("$900" in e for e in m.edits))
    upd, m = query_update(user, "vac:list")
    await H.vacantes_callback(upd, ctx)
    check("volver a lista de vacantes", any("9 empresas" in e for e in m.edits))

    # 6. Ficha completa de punta a punta
    bot.sent.clear()
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    check("ficha inicia en NOMBRE", state == H.FICHA_NOMBRE)
    steps = [
        (H.ficha_nombre, "Jesús Emmanuel Medina Rodríguez", H.FICHA_EDAD),
        (H.ficha_edad, "20", H.FICHA_TELEFONO),
        (H.ficha_telefono, "8116977931", H.FICHA_COLONIA),
        (H.ficha_colonia, "Privadas de Santa Clara", H.FICHA_EMPRESA),
    ]
    for fn, text, expected in steps:
        upd, m = msg_update(user, text)
        state = await fn(upd, ctx)
        check(f"ficha avanza tras {fn.__name__}", state == expected)
    upd, m = query_update(user, "ficha:empresa:NIDEC")
    state = await H.ficha_empresa_callback(upd, ctx)
    check("ficha empresa NIDEC -> PUESTO", state == H.FICHA_PUESTO)
    upd, m = query_update(user, "ficha:puesto:Ayudante General")
    state = await H.ficha_puesto_callback(upd, ctx)
    check("ficha puesto -> FECHA", state == H.FICHA_FECHA)
    upd, m = msg_update(user, "mañana")
    state = await H.ficha_fecha(upd, ctx)
    check("fecha inválida se rechaza", state == H.FICHA_FECHA)
    upd, m = msg_update(user, FECHA_FUTURA)
    state = await H.ficha_fecha(upd, ctx)
    check("fecha válida -> HORA", state == H.FICHA_HORA)
    upd, m = query_update(user, "ficha:hora:9:00")
    state = await H.ficha_hora_callback(upd, ctx)
    check("ficha hora -> PUNTO", state == H.FICHA_PUNTO)
    upd, m = query_update(user, "ficha:punto:autozone")
    state = await H.ficha_punto_callback(upd, ctx)
    check("ficha punto -> LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(user, "Nidia")
    state = await H.ficha_lider(upd, ctx)
    check("ficha líder -> CONFIRMAR", state == H.FICHA_CONFIRMAR)
    check("resumen ficha trae datos", any("Jesús Emmanuel" in r for r in m.replies))
    upd, m = query_update(user, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha guardada", len(fichas) == 1 and fichas[0]["empresa"] == "NIDEC")
    check("ficha enviada a Santiago", any(
        c == 999 and "Jesús Emmanuel" in t for c, t in bot.sent
    ))

    # 6b. Ficha CEDIS: el bot sugiere el punto según la colonia y la
    # hora viene del punto (sin botones 9:00/10:00).
    bot.sent.clear()
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    check("ficha CEDIS inicia en NOMBRE", state == H.FICHA_NOMBRE)
    for fn, text, expected in [
        (H.ficha_nombre, "Miguel Angel Dominguez Fuentes", H.FICHA_EDAD),
        (H.ficha_edad, "26", H.FICHA_TELEFONO),
        (H.ficha_telefono, "8134159512", H.FICHA_COLONIA),
    ]:
        upd, m = msg_update(user, text)
        state = await fn(upd, ctx)
        check(f"ficha CEDIS avanza tras {fn.__name__}", state == expected)
    upd, m = msg_update(user, "Villas del Arco")
    state = await H.ficha_colonia(upd, ctx)
    check("ficha CEDIS colonia -> EMPRESA", state == H.FICHA_EMPRESA)
    kb = m.markups[-1]
    check("ficha ofrece 9 empresas", kb is not None and len({
        b.callback_data for row in kb.inline_keyboard for b in row
        if (b.callback_data or "").startswith("ficha:empresa:")}) == 9)
    upd, m = query_update(user, "ficha:empresa:CEDIS")
    state = await H.ficha_empresa_callback(upd, ctx)
    check("ficha empresa CEDIS -> PUESTO", state == H.FICHA_PUESTO)
    check("ficha CEDIS ofrece Picker", any(
        b.callback_data == "ficha:puesto:Picker"
        for row in m.markups[-1].inline_keyboard for b in row
    ))
    upd, m = query_update(user, "ficha:puesto:Picker")
    state = await H.ficha_puesto_callback(upd, ctx)
    check("ficha CEDIS puesto -> FECHA", state == H.FICHA_FECHA)
    upd, m = msg_update(user, FECHA_FUTURA)
    state = await H.ficha_fecha(upd, ctx)
    check("ficha CEDIS fecha salta HORA y va a PUNTO", state == H.FICHA_PUNTO)
    check("ficha CEDIS sugiere Villas del Arco", any(
        "Villas del Arco (guardería, costado de bodega)" in r for r in m.replies
    ))
    check("ficha CEDIS sugiere cita 9:30", any(
        "9:30" in r for r in m.replies
    ))
    upd, m = query_update(user, "ficha:punto:confirm")
    state = await H.ficha_punto_callback(upd, ctx)
    check("ficha CEDIS punto confirmado -> LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(user, "Nidia")
    state = await H.ficha_lider(upd, ctx)
    check("ficha CEDIS líder -> CONFIRMAR", state == H.FICHA_CONFIRMAR)
    upd, m = query_update(user, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha CEDIS termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha CEDIS guardada con punto y hora", len(fichas) == 2
          and fichas[1]["empresa"] == "CEDIS Salinas"
          and fichas[1]["punto"] == "Villas del Arco (guardería, costado de bodega)"
          and fichas[1]["hora"] == "9:30 a. m.")

    # 6c. Ficha CEDIS con colonia desconocida: se deriva a Santiago,
    # punto y hora se escriben a mano.
    bot.sent.clear()
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    for fn, text, expected in [
        (H.ficha_nombre, "Ana López García", H.FICHA_EDAD),
        (H.ficha_edad, "30", H.FICHA_TELEFONO),
        (H.ficha_telefono, "8112345678", H.FICHA_COLONIA),
    ]:
        upd, m = msg_update(user, text)
        state = await fn(upd, ctx)
    upd, m = msg_update(user, "Colonia Inventada")
    state = await H.ficha_colonia(upd, ctx)
    check("ficha colonia desconocida -> EMPRESA", state == H.FICHA_EMPRESA)
    upd, m = query_update(user, "ficha:empresa:CEDIS")
    state = await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(user, "ficha:puesto:Maniobras de armado")
    state = await H.ficha_puesto_callback(upd, ctx)
    check("ficha CEDIS puesto -> FECHA", state == H.FICHA_FECHA)
    upd, m = msg_update(user, FECHA_FUTURA)
    state = await H.ficha_fecha(upd, ctx)
    check("ficha CEDIS desconocida va a PUNTO", state == H.FICHA_PUNTO)
    check("ficha CEDIS desconocida deriva a Santiago", any(
        "se confirma con Santiago" in r for r in m.replies
    ))
    upd, m = msg_update(user, "Real del Sol")
    state = await H.ficha_punto_text(upd, ctx)
    check("ficha CEDIS punto manual -> HORA_MANUAL", state == H.FICHA_HORA_MANUAL)
    upd, m = msg_update(user, "mañana")
    state = await H.ficha_hora_manual(upd, ctx)
    check("hora manual inválida se rechaza", state == H.FICHA_HORA_MANUAL)
    upd, m = msg_update(user, "9:30")
    state = await H.ficha_hora_manual(upd, ctx)
    check("hora manual válida -> LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(user, "no")
    state = await H.ficha_lider(upd, ctx)
    check("ficha CEDIS manual líder -> CONFIRMAR", state == H.FICHA_CONFIRMAR)
    upd, m = query_update(user, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha CEDIS manual termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha CEDIS manual guardada", len(fichas) == 3
          and fichas[2]["punto"] == "Real del Sol"
          and fichas[2]["hora"] == "9:30 a. m."
          and fichas[2]["lider"] == "")

    # 6d. Ficha Lenovo: hora y punto agencia.
    bot.sent.clear()
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    for fn, text, expected in [
        (H.ficha_nombre, "Carlos Pérez Soto", H.FICHA_EDAD),
        (H.ficha_edad, "28", H.FICHA_TELEFONO),
        (H.ficha_telefono, "8123456789", H.FICHA_COLONIA),
    ]:
        upd, m = msg_update(user, text)
        state = await fn(upd, ctx)
    upd, m = msg_update(user, "Apodaca Centro")
    state = await H.ficha_colonia(upd, ctx)
    upd, m = query_update(user, "ficha:empresa:LENOVO")
    state = await H.ficha_empresa_callback(upd, ctx)
    check("ficha empresa Lenovo -> PUESTO", state == H.FICHA_PUESTO)
    check("ficha Lenovo ofrece Ayudante General", any(
        b.callback_data == "ficha:puesto:Ayudante General"
        for row in m.markups[-1].inline_keyboard for b in row
    ))
    upd, m = query_update(user, "ficha:puesto:Ayudante General")
    state = await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(user, FECHA_FUTURA)
    state = await H.ficha_fecha(upd, ctx)
    check("ficha Lenovo fecha -> HORA", state == H.FICHA_HORA)
    upd, m = query_update(user, "ficha:hora:10:00")
    state = await H.ficha_hora_callback(upd, ctx)
    check("ficha Lenovo hora -> PUNTO", state == H.FICHA_PUNTO)
    upd, m = query_update(user, "ficha:punto:fijo")
    state = await H.ficha_punto_callback(upd, ctx)
    check("ficha Lenovo punto -> LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(user, "Nidia")
    state = await H.ficha_lider(upd, ctx)
    upd, m = query_update(user, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha Lenovo termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha Lenovo guardada", len(fichas) == 4
          and fichas[3]["empresa"] == "Lenovo"
          and "HUNTER7" in fichas[3]["punto"]
          and fichas[3]["hora"] == "10:00 a. m.")

    # 6e. Ficha CEDIS con punto lejano pero ruta diaria cercana:
    # se muestran ambos datos (punto obligatorio + ruta + aviso).
    bot.sent.clear()
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    for fn, text, expected in [
        (H.ficha_nombre, "Luis Gómez Torres", H.FICHA_EDAD),
        (H.ficha_edad, "24", H.FICHA_TELEFONO),
        (H.ficha_telefono, "8111112222", H.FICHA_COLONIA),
    ]:
        upd, m = msg_update(user, text)
        state = await fn(upd, ctx)
    upd, m = msg_update(user, "Félix U. Gómez")
    state = await H.ficha_colonia(upd, ctx)
    upd, m = query_update(user, "ficha:empresa:CEDIS")
    state = await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(user, "ficha:puesto:Picker")
    state = await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(user, FECHA_FUTURA)
    state = await H.ficha_fecha(upd, ctx)
    check("ficha Félix va a PUNTO", state == H.FICHA_PUNTO)
    check("ficha Félix sugiere Pueblo Nuevo", any(
        "Pueblo Nuevo (carnicería Méndez)" in r for r in m.replies
    ))
    check("ficha Félix trae ruta diaria 6:43", any(
        "6:43" in r for r in m.replies
    ))
    check("ficha Félix trae aviso de punto lejano", any(
        "lejos" in r and "16 km" in r for r in m.replies
    ))
    upd, m = query_update(user, "ficha:punto:confirm")
    state = await H.ficha_punto_callback(upd, ctx)
    check("ficha Félix punto confirmado -> LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(user, "no")
    state = await H.ficha_lider(upd, ctx)
    upd, m = query_update(user, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha Félix termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha Félix guardada con cita 5:50", len(fichas) == 5
          and fichas[4]["punto"] == "Pueblo Nuevo (carnicería Méndez)"
          and fichas[4]["hora"] == "5:50 a. m.")

    # 6f. Borrador de ficha: se guarda tras cada dato y /ficha retoma
    # donde iba sin volver a pedir los datos ya dados. /cancelar borra
    # el borrador.
    async def _preguntar(texto):
        _upd, _m = msg_update(user, texto)
        await H.qa_text(_upd, FakeContext(bot))
        return _m.replies

    bot.sent.clear()
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    check("ficha borrador inicia en NOMBRE", state == H.FICHA_NOMBRE)
    upd, m = msg_update(user, "Pedro Ruiz Sánchez")
    state = await H.ficha_nombre(upd, ctx)
    check("ficha borrador avanza a EDAD", state == H.FICHA_EDAD)
    _drafts = json.load(open(config.DRAFTS_FILE))
    check("borrador guardado tras el nombre",
          _drafts.get("111", {}).get("nombre") == "Pedro Ruiz Sánchez")
    upd, m = msg_update(user, "/cancelar")
    await H.cmd_cancelar(upd, ctx)
    _drafts = json.load(open(config.DRAFTS_FILE))
    check("cancelar borra el borrador", "111" not in _drafts)
    check("cancelar avisa", any("Cancelado" in r for r in m.replies))

    # Retomar a medias: nombre + edad, se corta, /ficha de nuevo.
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    check("ficha retomar inicia en NOMBRE", state == H.FICHA_NOMBRE)
    upd, m = msg_update(user, "Rosa Díaz Méndez")
    state = await H.ficha_nombre(upd, ctx)
    upd, m = msg_update(user, "22")
    state = await H.ficha_edad(upd, ctx)
    check("ficha retomar avanza a TELÉFONO", state == H.FICHA_TELEFONO)
    upd, m = msg_update(user, "/ficha")
    state = await H.ficha_start(upd, ctx)
    check("ficha retoma sin pedir nombre ni edad", state == H.FICHA_TELEFONO)
    check("ficha retoma dice qué ya tiene", any(
        "Seguimos donde ibas" in r and "Rosa Díaz Méndez" in r for r in m.replies
    ))
    check("ficha retoma pide el teléfono", any(
        "3 de 10" in r for r in m.replies
    ))
    upd, m = msg_update(user, "8111223344")
    state = await H.ficha_telefono(upd, ctx)
    check("ficha retomada avanza a COLONIA", state == H.FICHA_COLONIA)
    upd, m = msg_update(user, "Privadas de Santa Clara")
    state = await H.ficha_colonia(upd, ctx)
    check("ficha retomada colonia -> EMPRESA", state == H.FICHA_EMPRESA)
    upd, m = query_update(user, "ficha:empresa:CEDIS")
    state = await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(user, "ficha:puesto:Picker")
    state = await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(user, FECHA_FUTURA)
    state = await H.ficha_fecha(upd, ctx)
    check("ficha retomada fecha -> PUNTO", state == H.FICHA_PUNTO)
    check("ficha retomada sugiere Santa Clara 6:40", any(
        "Santa Clara (puente)" in r and "6:40" in r for r in m.replies
    ))
    upd, m = query_update(user, "ficha:punto:confirm")
    state = await H.ficha_punto_callback(upd, ctx)
    upd, m = msg_update(user, "no")
    state = await H.ficha_lider(upd, ctx)
    check("ficha retomada líder -> CONFIRMAR", state == H.FICHA_CONFIRMAR)
    upd, m = query_update(user, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha retomada termina", state == -1)
    check("ficha retomada avisa que quedó en historial", any(
        "La guardé en tu historial" in e for e in m.edits
    ))
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha retomada guardada (6 fichas)", len(fichas) == 6
          and fichas[5]["nombre"] == "Rosa Díaz Méndez"
          and fichas[5]["empresa"] == "CEDIS Salinas"
          and fichas[5]["punto"] == "Santa Clara (puente)"
          and fichas[5]["hora"] == "6:40 a. m.")
    _drafts = json.load(open(config.DRAFTS_FILE))
    check("ficha enviada borra el borrador", "111" not in _drafts)

    # 6g. /avance y "¿cuánto llevo ganado?": capacitación completa,
    # 6 fichas (NIDEC 1, CEDIS 4, Lenovo 1) = $900 + $2,000 + $500.
    upd, m = msg_update(user, "/avance")
    await H.cmd_avance(upd, ctx)
    check("avance muestra capacitación completa", any(
        "Capacitación completa" in r for r in m.replies
    ))
    check("avance muestra 6 fichas", any(
        "Fichas enviadas: 6" in r for r in m.replies
    ))
    check("avance trae estimado $3,400", any(
        "$3,400" in r for r in m.replies
    ))
    upd, m = query_update(user, "menu:avance")
    await H.menu_callback(upd, ctx)
    check("botón Mi avance abre el avance", any(
        "Capacitación completa" in e for e in m.edits
    ))
    _r = await _preguntar("¿Cuánto llevo ganado?")
    check("cuánto llevo ganado trae $3,400 y estimado", any(
        "$3,400" in r and "Estimado" in r for r in _r
    ))
    _r = await _preguntar("¿Cuántas fichas llevo?")
    check("cuántas fichas llevo trae 6", any("6 ficha(s)" in r for r in _r))

    # 7. Grupo: mensaje sin mención se ignora; con mención responde
    gmsg = FakeMessage(text="hola a todos", chat=FakeChat("group"), from_user=user)
    gmsg.reply_text = None  # si el handler responde, fallará
    upd = FakeUpdate(user, message=gmsg)
    try:
        await H.group_message(upd, ctx)
        check("grupo sin mención se ignora", True)
    except Exception:
        check("grupo sin mención se ignora", False)
    gmsg2 = FakeMessage(text="hola @testbot qué hay", chat=FakeChat("group"), from_user=user)
    upd = FakeUpdate(user, message=gmsg2)
    await H.group_message(upd, ctx)
    check("grupo con mención responde", len(gmsg2.replies) == 1)

    # 8. /registrar solo Santiago
    upd, m = msg_update(user, "/registrar 333 Juan")
    ctx.args = ["333", "Juan"]
    await H.cmd_registrar(upd, ctx)
    check("no-Santiago no puede registrar", any("solo para Santiago" in r for r in m.replies))
    santiago = FakeUser(999, "Santiago", "santiago")
    upd, m = msg_update(santiago, "/registrar 333 Juan")
    ctx.args = ["333", "Juan"]
    await H.cmd_registrar(upd, ctx)
    reg = json.load(open(config.REGISTERED_FILE))
    check("Santiago registra nuevo id", "333" in reg)

    # 9. Preguntas de rutas: el bot contesta con los datos verificados
    # del croquis, sin pasar por la IA; lo no verificado se deriva a
    # Santiago. Contexto fresco por pregunta (el Q&A tiene 5 s de pausa).
    _r = await _preguntar("¿Tenemos ruta en Apodaca para CEDIS?")
    check("ruta CEDIS Apodaca trae parada y hora", any("7:30" in r for r in _r))
    check("ruta CEDIS Apodaca trae punto Pueblo Nuevo 5:50", any("Pueblo Nuevo" in r and "5:50" in r for r in _r))
    _r = await _preguntar("¿Hay transporte en Apodaca para CEDIS?")
    check("transporte CEDIS Apodaca también responde con ruta", any("Pueblo Nuevo" in r and "5:50" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Félix U. Gómez para CEDIS?")
    check("ruta Félix trae 6:43 y aviso de lejos", any("6:43" in r and "lejos" in r and "16 km" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Prados de Santa Rosa para CEDIS?")
    check("ruta Prados trae Guadalupe–Apodaca y Pueblo Nuevo", any("Guadalupe–Apodaca" in r and "Pueblo Nuevo" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Colonia Inventada para CEDIS?")
    check("ruta colonia inventada deriva a Santiago sin inventar", any("se confirman con Santiago" in r for r in _r) and not any("Pueblo Nuevo" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Tréboles para NIDEC?")
    check("ruta NIDEC Tréboles trae paradas y hora de día", any("Tréboles" in r and "5:51" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Mirador de San Antonio para Lenovo?")
    check("ruta Lenovo Mirador Roberto", any("Roberto" in r and "5:55" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Juárez para PCN?")
    check("PCN inactiva avisa", any("ya no son empresas activas" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en San Pedro para DALTILE?")
    check("DALTILE sin transporte", any("NO tiene transporte" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Apodaca?")
    check("ruta sin empresa pregunta cuál", any("¿Para qué empresa es la ruta?" in r for r in _r))
    # Preguntas que NO son de ruta sí pasan por la IA (simulada aquí).
    _ask_real = H.ai.ask
    async def _ask_fake(pregunta):
        return "Respuesta simulada de la IA."
    H.ai.ask = _ask_fake
    try:
        _r = await _preguntar("¿Cuánto pagan en CEDIS?")
        check("pregunta no de ruta usa la IA", any("Respuesta simulada de la IA." in r for r in _r))
        _r = await _preguntar("¿Cuánto es el apoyo de transporte en NIDEC?")
        check("apoyo de transporte NIDEC no se confunde con ruta", any("Respuesta simulada de la IA." in r for r in _r))
    finally:
        H.ai.ask = _ask_real

    # 10. GET /health responde 200 "ok" (monitoreo de disponibilidad).
    from aiohttp.test_utils import TestClient, TestServer  # noqa: E402
    import bot as bot_mod  # noqa: E402

    class _FakeApp:
        def __init__(self):
            self.bot = None
            self.update_queue = asyncio.Queue()

    _fake = _FakeApp()
    _web_app = bot_mod.make_web_app(_fake)
    _client = TestClient(TestServer(_web_app))
    await _client.start_server()
    try:
        _resp = await _client.get("/health")
        check("/health responde 200 ok", _resp.status == 200 and (await _resp.text()) == "ok")
        _resp = await _client.get("/")
        check("GET / sigue 404", _resp.status == 404)
        _resp = await _client.post(
            "/TOKENMALO",
            json={"update_id": 1, "message": {"message_id": 1, "date": 1700000000, "chat": {"id": 1, "type": "private"}, "text": "hola"}},
        )
        check("webhook con token malo responde 404", _resp.status == 404)
        config.TELEGRAM_BOT_TOKEN = "TESTTOKEN"
        _resp = await _client.post(
            "/TESTTOKEN",
            json={"update_id": 1, "message": {"message_id": 1, "date": 1700000000, "chat": {"id": 1, "type": "private"}, "text": "hola"}},
        )
        check("webhook con token válido responde 200", _resp.status == 200)
        _upd = _fake.update_queue.get_nowait()
        check("webhook pone el update en la cola", _upd.message.text == "hola")
    finally:
        await _client.close()

    # 11. /resumen para Santiago + envío nocturno automático.
    import datetime as _dt  # noqa: E402
    from zoneinfo import ZoneInfo as _ZoneInfo  # noqa: E402

    from store import get_meta, save_collection as _save_coll  # noqa: E402

    config.RESUMEN_HOUR = 21
    _hoy_cdmx = _dt.datetime.now(_ZoneInfo("America/Mexico_City")).date()
    _hoy_iso = _hoy_cdmx.isoformat()
    # 15:00 UTC = 09:00 en CDMX, el mismo día.
    _envio_hoy = f"{_hoy_iso}T15:00:00"
    save_json(config.REGISTERED_FILE, {
        "111": {"nombre": "Maribel Guerrero Reyes", "username": "mari_rec"},
        "222": {"nombre": "Yuvitza Valenzuela", "username": "yuvi"},
        "333": {"nombre": "Sharon", "username": "sharon"},
    })
    save_json(config.RECRUITERS_FILE, {
        "111": {"nombre": "Maribel Guerrero Reyes", "training_step": 5},
        "222": {
            "nombre": "Yuvitza Valenzuela", "training_step": 12,
            "capacitacion": "completa", "capacitacion_en": _hoy_iso,
        },
        "333": {"nombre": "Sharon", "training_step": 0},
    })
    save_json(config.FICHAS_FILE, [
        {
            "telegram_id": 111, "nombre": "Jesús Emmanuel Medina Rodríguez",
            "empresa": "CEDIS Salinas", "puesto": "Picker",
            "hora": "6:40 a. m.", "punto": "Santa Clara (puente)",
            "reclutador": "Maribel Guerrero Reyes",
            "enviado_en": _envio_hoy,
        },
        {
            "telegram_id": 111, "nombre": "Ana López García",
            "empresa": "NIDEC", "puesto": "Ayudante General",
            "hora": "10:00 a. m.", "punto": "AutoZone del centro de Apodaca",
            "reclutador": "Maribel Guerrero Reyes",
            "enviado_en": _envio_hoy,
        },
    ])
    save_json(config.DRAFTS_FILE, {
        "333": {"nombre": "Rosa Díaz Méndez", "edad": "22",
                "telefono": "8112345678"},
    })
    _save_coll("meta", {})
    santiago = FakeUser(999, "Santiago", "santiago")

    # 11a. /resumen lo pide Santiago y trae todo el día.
    bot.sent.clear()
    upd, m = msg_update(santiago, "/resumen")
    await H.cmd_resumen(upd, ctx)
    _res = " ".join(m.replies)
    check("resumen Santiago trae fichas de hoy", "Jesús Emmanuel Medina Rodríguez" in _res and "Ana López García" in _res)
    check("resumen Santiago trae capacitación", "Yuvitza" in _res and "terminó la capacitación hoy" in _res and "paso 6 de 12" in _res)
    check("resumen Santiago trae ficha a medias", "Rosa Díaz Méndez" in _res and "3 de 10" in _res)
    check("resumen Santiago trae estimado $1,400", "$1,400" in _res and "estimado" in _res)

    # 11b. /resumen de un reclutador se rechaza.
    upd, m = msg_update(user, "/resumen")
    await H.cmd_resumen(upd, ctx)
    check("resumen no-Santiago se rechaza", any("solo para Santiago" in r for r in m.replies))

    # 11c. /resumen de Santiago en grupo se manda a privado.
    upd, m = msg_update(santiago, "/resumen", "group")
    await H.cmd_resumen(upd, ctx)
    check("resumen en grupo se manda a privado", any("en privado" in r for r in m.replies))

    # 11d. Envío nocturno: a las 21:02 se manda una vez y se guarda la fecha.
    _ahora_2102 = _dt.datetime.combine(
        _hoy_cdmx, _dt.time(21, 2), tzinfo=_ZoneInfo("America/Mexico_City")
    )
    bot.sent.clear()
    _mandado = await H.maybe_send_nightly_resumen(bot, _ahora_2102)
    check("resumen nocturno 21:02 se manda", _mandado is True)
    check("resumen nocturno llega a Santiago", any(
        c == 999 and "Resumen de hoy" in t for c, t in bot.sent
    ))
    check("resumen nocturno trae $1,400", any(
        c == 999 and "$1,400" in t for c, t in bot.sent
    ))
    check(
        "resumen nocturno guarda la fecha",
        get_meta("resumen_enviado") == _hoy_iso,
    )
    bot.sent.clear()
    check(
        "resumen nocturno no se manda dos veces el mismo día",
        await H.maybe_send_nightly_resumen(bot, _ahora_2102) is False
        and bot.sent == [],
    )

    # 11e. Ventana del resumen nocturno: 21:00-21:29 (antes era solo
    # 5 minutos y el ping de UptimeRobot, cada 5 min con fase fija,
    # podía no caer nunca dentro). Se limpia meta antes de cada
    # revisión para que la fecha guardada no tape el resultado.
    def _ahora(hora, minuto):
        return _dt.datetime.combine(
            _hoy_cdmx, _dt.time(hora, minuto),
            tzinfo=_ZoneInfo("America/Mexico_City"),
        )

    _save_coll("meta", {})
    bot.sent.clear()
    check(
        "resumen nocturno 21:10 sí se manda (ventana 30 min)",
        await H.maybe_send_nightly_resumen(bot, _ahora(21, 10)) is True,
    )
    _save_coll("meta", {})
    bot.sent.clear()
    check(
        "resumen nocturno 21:29 sí se manda",
        await H.maybe_send_nightly_resumen(bot, _ahora(21, 29)) is True,
    )
    _save_coll("meta", {})
    bot.sent.clear()
    check(
        "resumen nocturno 21:30 ya no se manda",
        await H.maybe_send_nightly_resumen(bot, _ahora(21, 30)) is False
        and bot.sent == [],
    )
    _save_coll("meta", {})
    bot.sent.clear()
    check(
        "resumen nocturno 20:00 no se manda",
        await H.maybe_send_nightly_resumen(bot, _ahora(20, 0)) is False
        and bot.sent == [],
    )

    # 11f. Si el envío falla, no se guarda la fecha y /health sigue 200.
    _save_coll("meta", {})

    class _RaisingBot:
        async def send_message(self, *a, **k):
            raise RuntimeError("Telegram caído (simulado)")

    check(
        "resumen nocturno con envío fallido devuelve False",
        await H.maybe_send_nightly_resumen(_RaisingBot(), _ahora_2102) is False,
    )
    check(
        "resumen nocturno fallido no guarda la fecha",
        get_meta("resumen_enviado") is None,
    )
    _orig_maybe = bot_mod.maybe_send_nightly_resumen

    async def _raising_maybe(bot):
        raise RuntimeError("falla simulada en el resumen")

    bot_mod.maybe_send_nightly_resumen = _raising_maybe
    _fake2 = _FakeApp()
    _web_app2 = bot_mod.make_web_app(_fake2)
    _client2 = TestClient(TestServer(_web_app2))
    await _client2.start_server()
    try:
        _resp = await _client2.get("/health")
        check(
            "/health sigue 200 aunque falle el resumen",
            _resp.status == 200 and (await _resp.text()) == "ok",
        )
    finally:
        bot_mod.maybe_send_nightly_resumen = _orig_maybe
        await _client2.close()

    # ------------------------------------------------------------------
    # 12. Teclado persistente + lenguaje natural (uso intuitivo).
    # ------------------------------------------------------------------
    from telegram import ReplyKeyboardMarkup as _RKM  # noqa: E402
    from telegram import Update as _Update  # noqa: E402
    from telegram.ext import ApplicationBuilder as _AppBuilder  # noqa: E402

    # Usuario fresco para esta sección (sin borrador ni paso guardado).
    from store import load_collection as _load_coll  # noqa: E402
    from store import save_collection as _save_coll2  # noqa: E402
    _reg = _load_coll("registered", {})
    _reg["444"] = {"nombre": "Test2", "username": "test2"}
    _save_coll2("registered", _reg)
    _u444 = FakeUser(444, "Test2", "test2")

    def _kb_buttons(markup):
        return [b.text for row in markup.keyboard for b in row]

    # 12a. Detección de intenciones (pura).
    _intents = [
        ("quiero hacer una ficha", "ficha"),
        ("Quiero capacitarme", "capacitacion"),
        ("qué vacantes hay", "vacantes"),
        ("cuánto llevo ganado", "avance"),
        ("ayuda", "ayuda"),
        ("resumen", "resumen"),
        ("hacer ficha", "ficha"),
        ("curso", "capacitacion"),
        ("empresas", "vacantes"),
        ("mis fichas", "avance"),
        ("¿cuánto pagan en CEDIS?", None),
        ("¿hay ruta en Apodaca?", None),
        ("¿qué documentos piden para CEDIS?", None),
        ("cuánto pagan en NIDEC", None),
        ("hola", None),
    ]
    for _txt, _want in _intents:
        check(f"intención {_txt!r} -> {_want!r}", H.detectar_intencion(_txt) == _want)

    # 12b. Teclado persistente: 6 botones; Santiago ve Resumen extra.
    _kb = H.reply_keyboard(444)
    check(
        "teclado reclutador trae 6 botones",
        _kb_buttons(_kb) == [
            "🏭 Vacantes", "📋 Nueva ficha",
            "🤔 ¿Qué empresa le ofrezco?", "📊 Mi avance", "❓ Ayuda",
            "🎓 Capacitación",
        ],
    )
    check(
        "teclado es persistente (resize, no one-time)",
        _kb.resize_keyboard is True and _kb.one_time_keyboard is False,
    )
    _kb_s = H.reply_keyboard(999)
    check(
        "teclado Santiago trae Resumen extra",
        _kb_buttons(_kb_s)[-2:] == ["📊 Resumen del día", "🏭 Fichas de hoy"] and len(_kb_buttons(_kb_s)) == 8,
    )

    # 12c. /ayuda: texto corto + pie de menú con teclado.
    _upd, _m = msg_update(_u444, "/ayuda")
    await H.cmd_ayuda(_upd, FakeContext(FakeBot()))
    check(
        "/ayuda muestra qué hace el bot y ejemplos",
        _m.replies[0] == H.AYUDA_TEXT
        and "¿Hay ruta en Apodaca para CEDIS?" in _m.replies[0],
    )
    check(
        "/ayuda termina con pie de menú y teclado",
        _m.replies[1] == "😊 ¿Qué más necesitas?"
        and isinstance(_m.markups[1], _RKM),
    )

    # 12d. /avance termina con pie de menú y teclado.
    _upd, _m = msg_update(_u444, "/avance")
    await H.cmd_avance(_upd, FakeContext(FakeBot()))
    check(
        "/avance termina con pie de menú y teclado",
        _m.replies[-1] == "😊 ¿Qué más necesitas?"
        and isinstance(_m.markups[-1], _RKM),
    )

    # 12e. /start muestra el teclado persistente.
    H.build_handlers()  # registra las conversaciones para el cambio de flujo
    _upd, _m = msg_update(_u444, "/start")
    await H.cmd_start(_upd, FakeContext(FakeBot()))
    check(
        "/start muestra el teclado persistente",
        any(isinstance(mk, _RKM) for mk in _m.markups),
    )

    # 12f. Botón y palabra clave arrancan la ficha (unitario, con fakes).
    _upd, _m = msg_update(_u444, "📋 Nueva ficha")
    await H.menu_button_handler(_upd, FakeContext(FakeBot()))
    check(
        "botón 📋 Nueva ficha arranca la ficha",
        any("1 de 10 · 👤 Nombre completo" in r for r in _m.replies),
    )
    _ctx = FakeContext(FakeBot())
    _upd, _m = msg_update(_u444, "quiero hacer una ficha")
    await H.keyword_router(_upd, _ctx)
    check(
        "palabra 'quiero hacer una ficha' arranca la ficha",
        any("1 de 10 · 👤 Nombre completo" in r for r in _m.replies),
    )

    # 12g. Despachador real: orden de handlers, conversaciones y grupos.
    # El proxy del entorno rompe httpx (NO_PROXY con IPv6 entre
    # corchetes); aquí no hay red real (los métodos del bot se simulan).
    for _v in ("no_proxy", "NO_PROXY", "http_proxy", "HTTP_PROXY",
               "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        os.environ.pop(_v, None)
    _SENT = []

    async def _fake_send(self, chat_id=None, text=None, reply_markup=None, **kw):
        _SENT.append({"m": "send", "chat": chat_id, "text": text, "rm": reply_markup})
        return None

    async def _fake_edit(self, chat_id=None, message_id=None, text=None,
                         reply_markup=None, **kw):
        _SENT.append({"m": "edit", "chat": chat_id, "text": text, "rm": reply_markup})
        return None

    async def _fake_answer(self, callback_query_id=None, **kw):
        _SENT.append({"m": "answer", "id": callback_query_id})
        return True

    async def _fake_chat_action(self, chat_id=None, action=None, **kw):
        _SENT.append({"m": "chat_action", "chat": chat_id, "action": action})
        return True

    async def _fake_get_me(self, **kw):
        from telegram import User as _User
        _u = _User(id=8690113462, first_name="Master RH", is_bot=True,
                   username="MASTER_RH_BOT")
        self._bot_user = _u
        return _u

    from persistence import StorePersistence as _StorePersistence
    _app = (_AppBuilder().token("123:TESTTESTTESTTESTTESTTESTTESTTEST")
            .persistence(_StorePersistence()).build())
    object.__setattr__(_app.bot, "send_message", _fake_send.__get__(_app.bot))
    object.__setattr__(_app.bot, "edit_message_text", _fake_edit.__get__(_app.bot))
    object.__setattr__(_app.bot, "answer_callback_query",
                       _fake_answer.__get__(_app.bot))
    object.__setattr__(_app.bot, "send_chat_action",
                       _fake_chat_action.__get__(_app.bot))
    object.__setattr__(_app.bot, "get_me", _fake_get_me.__get__(_app.bot))
    _app.add_handlers(H.build_handlers())
    await _app.initialize()
    _ai_calls = []

    async def _fake_ask(pregunta, contexto=None):
        _ai_calls.append(pregunta)
        return "Respuesta de prueba de la IA."

    _orig_ask = H.ai.ask
    H.ai.ask = _fake_ask

    def _msg(uid, text, chat_id=444, chat_type="private", entities=None,
             user_id=None):
        _d = {
            "update_id": uid,
            "message": {
                "message_id": uid,
                "date": 1700000000,
                "chat": {"id": chat_id, "type": chat_type, "first_name": "Test2"},
                "from": {"id": user_id if user_id is not None else chat_id,
                         "is_bot": False, "first_name": "Test2"},
                "text": text,
            },
        }
        if entities:
            _d["message"]["entities"] = entities
        return _d

    def _cq(uid, data, chat_id=444):
        return {
            "update_id": uid,
            "callback_query": {
                "id": f"cq{uid}",
                "from": {"id": 444, "is_bot": False, "first_name": "Test2"},
                "chat_instance": "ci",
                "data": data,
                "message": {
                    "message_id": 50,
                    "date": 1700000000,
                    "chat": {"id": chat_id, "type": "private", "first_name": "Test2"},
                    "from": {"id": 8690113462, "is_bot": True,
                             "first_name": "Master RH", "username": "MASTER_RH_BOT"},
                    "text": "menu",
                },
            },
        }

    async def _feed(data):
        await _app.process_update(_Update.de_json(data, _app.bot))

    def _texts():
        return [(s["m"], s.get("text") or "") for s in _SENT]

    def _sends_with_kb():
        return [s for s in _SENT
                if s["m"] == "send" and isinstance(s.get("rm"), _RKM)]

    try:
        _cmd = [{"type": "bot_command", "offset": 0, "length": 6}]
        await _feed(_msg(1, "/start", entities=_cmd))
        check(
            "despachador: /start muestra menú + teclado persistente",
            len(_SENT) == 2
            and isinstance(_SENT[1].get("rm"), _RKM)
            and _kb_buttons(_SENT[1]["rm"])[:6] == [
                "🏭 Vacantes", "📋 Nueva ficha",
                "🤔 ¿Qué empresa le ofrezco?", "📊 Mi avance", "❓ Ayuda",
                "🎓 Capacitación",
            ],
        )
        _SENT.clear()
        await _feed(_msg(2, "📋 Nueva ficha"))
        check(
            "despachador: botón ficha arranca la ficha",
            any("1 de 10 · 👤 Nombre completo" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(3, "Ana María López"))
        check(
            "despachador: nombre a mitad de ficha se registra (no se secuestra)",
            any("2 de 10 · 🎂 ¿Qué edad tiene?" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(4, "📋 Nueva ficha"))
        check(
            "despachador: botón a mitad de ficha reinicia el flujo",
            any("Seguimos donde ibas" in t or "1 de 10 · 👤 Nombre completo" in t
                for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(5, "quiero hacer una ficha"))
        check(
            "despachador: palabra clave a mitad de ficha NO la secuestra",
            any("La edad va solo con número" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(6, "/cancelar", entities=[
            {"type": "bot_command", "offset": 0, "length": 9}]))
        check(
            "despachador: /cancelar cierra de verdad + pie de menú",
            any("Cancelado" in t for _, t in _texts())
            and any(t == "😊 ¿Qué más necesitas?" for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(7, "quiero hacer una ficha"))
        check(
            "despachador: palabra clave sin conversación arranca la ficha",
            any("1 de 10 · 👤 Nombre completo" in t for _, t in _texts()),
        )
        # Ficha CEDIS completa hasta el envío.
        for _i, _t in [(8, "Ana María López"), (9, "20"), (10, "8112345678"),
                       (11, "Privadas de Santa Clara")]:
            await _feed(_msg(_i, _t))
        _SENT.clear()
        await _feed(_cq(12, "ficha:empresa:CEDIS"))
        check(
            "despachador: empresa CEDIS pide puesto",
            any("6 de 10 · 💼 ¿Qué puesto?" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_cq(13, "ficha:puesto:Picker"))
        check(
            "despachador: puesto pide fecha",
            any("7 de 10 · 📅 ¿Qué fecha" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(14, FECHA_FUTURA))
        check(
            "despachador: fecha sugiere punto CEDIS",
            any("Punto y hora de la cita" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_cq(15, "ficha:punto:confirm"))
        check(
            "despachador: punto confirmado pide líder",
            any("10 de 10 · 👑 ¿Quién es el líder" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(16, "Nidia"))
        check(
            "despachador: líder muestra la ficha para revisar",
            any("Revisa que todo esté bien" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_cq(17, "ficha:confirm"))
        check(
            "despachador: ficha confirmada se manda a Santiago",
            any(s["m"] == "send" and s["chat"] == 999
                and "Ficha nueva de Test2" in (s.get("text") or "")
                for s in _SENT),
        )
        check(
            "despachador: tras enviar la ficha hay pie de menú con teclado",
            any(t == "😊 ¿Qué más necesitas?" for _, t in _texts())
            and len(_sends_with_kb()) == 1,
        )
        # Preguntas: Q&A sin secuestro.
        _SENT.clear()
        await _feed(_msg(18, "¿cuánto pagan en CEDIS?"))
        check(
            "despachador: pregunta de sueldo llega a la IA",
            _ai_calls == ["¿cuánto pagan en CEDIS?"]
            and any("Respuesta de prueba de la IA." in t for _, t in _texts()),
        )
        _app.user_data[444]["qa_last"] = 0  # enfriamiento de 5 s del Q&A
        _SENT.clear()
        await _feed(_msg(19, "¿hay ruta en Apodaca para CEDIS?"))
        check(
            "despachador: pregunta de ruta es determinista, sin IA",
            _ai_calls == ["¿cuánto pagan en CEDIS?"]
            and any("hay ruta de CEDIS" in t for _, t in _texts()),
        )
        # Capacitación por botón hasta el final.
        _SENT.clear()
        await _feed(_msg(20, "🎓 Capacitación"))
        check(
            "despachador: botón capacitación arranca en el paso 1",
            any("1 de 12" in t for _, t in _texts()),
        )
        for _n in range(1, 12):
            await _feed(_cq(100 + _n, f"train:next:{_n}"))
        _SENT.clear()
        await _feed(_cq(200, "train:done"))
        check(
            "despachador: fin de capacitación con pie de menú y teclado",
            any("Terminaste la capacitación" in t for _, t in _texts())
            and any(t == "😊 ¿Qué más necesitas?" for _, t in _texts())
            and len(_sends_with_kb()) == 1,
        )
        # Ayuda y avance por botón.
        _SENT.clear()
        await _feed(_msg(21, "❓ Ayuda"))
        check(
            "despachador: botón ayuda muestra ayuda + pie de menú",
            any("Esto es lo que puedo hacer por ti" in t for _, t in _texts())
            and any(t == "😊 ¿Qué más necesitas?" for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(22, "📊 Mi avance"))
        check(
            "despachador: botón avance muestra avance + pie de menú",
            any("Tu avance" in t for _, t in _texts())
            and any(t == "😊 ¿Qué más necesitas?" for _, t in _texts()),
        )
        # Grupos: silencio y sin teclado.
        _SENT.clear()
        await _feed(_msg(23, "hola busco trabajo", chat_id=-100123,
                         chat_type="group"))
        await _feed(_msg(24, "📋 Nueva ficha", chat_id=-100123,
                         chat_type="group"))
        check(
            "despachador: en grupo ni texto ni botón del teclado contestan",
            _SENT == [],
        )
        _SENT.clear()
        await _feed(_msg(25, "@MASTER_RH_BOT ¿cuánto pagan en CEDIS?",
                         chat_id=-100123, chat_type="group",
                         entities=[{"type": "mention", "offset": 0,
                                    "length": 12}]))
        check(
            "despachador: mención en grupo contesta sin teclado",
            len(_SENT) == 1
            and "En el grupo solo respondo comandos" in (_SENT[0].get("text") or "")
            and _SENT[0].get("rm") is None,
        )
        # Santiago: teclado con Resumen y botón que funciona.
        _SENT.clear()
        await _feed(_msg(26, "/start", chat_id=999, entities=_cmd))
        check(
            "despachador: /start de Santiago trae botón Resumen",
            any(isinstance(s.get("rm"), _RKM)
                and "📊 Resumen del día" in _kb_buttons(s["rm"]) for s in _SENT),
        )
        _SENT.clear()
        await _feed(_msg(27, "📊 Resumen del día", chat_id=999))
        check(
            "despachador: botón Resumen de Santiago manda el resumen",
            any("Resumen de hoy" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_msg(28, "resumen"))
        check(
            "despachador: 'resumen' de un reclutador se rechaza",
            any("solo para Santiago" in t for _, t in _texts()),
        )
        # Filtrado desde el teclado persistente: los botones inline de
        # edad/sexo deben avanzar (regresión 2026-12-09: en Telegram
        # real no hacían nada; el fake unitario enmascaraba el error).
        _SENT.clear()
        await _feed(_msg(29, "🤔 ¿Qué empresa le ofrezco?"))
        check(
            "despachador: botón ofrezco pide edad",
            any("🎂 ¿Qué edad tiene?" in t for _, t in _texts()),
        )
        _SENT.clear()
        await _feed(_cq(30, "ofrezco:edad:30"))
        check(
            "despachador: botón edad 19 a 30 avanza a sexo",
            any(s["m"] == "edit" and "👥 ¿Es hombre o mujer?" in (s.get("text") or "")
                for s in _SENT),
        )
        _SENT.clear()
        await _feed(_cq(31, "ofrezco:sexo:hombre"))
        check(
            "despachador: botón sexo avanza a escolaridad",
            any(s["m"] == "edit" and "🎓 ¿Último estudio terminado?" in (s.get("text") or "")
                for s in _SENT),
        )
        _SENT.clear()
        await _feed(_cq(32, f"ofrezco:back:{H.REC_SEXO}"))
        check(
            "despachador: botón Volver del filtrado regresa a sexo",
            any(s["m"] == "edit" and "👥 ¿Es hombre o mujer?" in (s.get("text") or "")
                for s in _SENT),
        )
        _SENT.clear()
        await _feed(_msg(33, "/cancelar", entities=[
            {"type": "bot_command", "offset": 0, "length": 9}]))
    finally:
        H.ai.ask = _orig_ask
        await _app.shutdown()

    # ------------------------------------------------------------------
    # 13. Los dos avisos (uso independiente, sin grupo).
    # ------------------------------------------------------------------
    from store import get_meta as _get_meta  # noqa: E402
    from store import set_meta as _set_meta  # noqa: E402

    _TZ = _ZoneInfo("America/Mexico_City")
    _hoy13 = _dt.datetime.now(_TZ).date()

    def _cdmx13(hora, minuto=0):
        return _dt.datetime.combine(_hoy13, _dt.time(hora, minuto), tzinfo=_TZ)

    # 13a. Aviso a Santiago cuando un reclutador termina la capacitación.
    _reg13 = _load_coll("registered", {})
    _reg13["555"] = {"nombre": "Test3", "username": "test3"}
    _save_coll2("registered", _reg13)
    _u555 = FakeUser(555, "Test3", "test3")
    bot.sent.clear()
    upd, m = msg_update(_u555, "/capacitacion")
    await H.cmd_capacitacion(upd, ctx)
    upd, m = query_update(_u555, "train:next:11")
    await H.train_callback(upd, ctx)
    upd, m = query_update(_u555, "train:done")
    await H.train_callback(upd, ctx)
    check("aviso fin capacitación llega a Santiago una vez", sum(
        1 for c, t in bot.sent
        if c == 999 and "Test3" in t and "terminó la capacitación" in t
    ) == 1)
    check("aviso fin capacitación no quita el mensaje al reclutador", any(
        "Terminaste la capacitación" in e for e in m.edits
    ))
    bot.sent.clear()
    upd, m = query_update(_u555, "train:done")
    await H.train_callback(upd, ctx)
    check("aviso fin capacitación no se repite al re-pulsar Terminé", not any(
        c == 999 and "terminó la capacitación" in t for c, t in bot.sent
    ))

    # 13b. Recordatorio de ficha a medias (5 h sí, 1 h no, una sola vez).
    _ahora_1400 = _cdmx13(14, 0)
    _hace_5h = (_ahora_1400 - _dt.timedelta(hours=5)).astimezone(_dt.timezone.utc).isoformat()
    _hace_1h = (_ahora_1400 - _dt.timedelta(hours=1)).astimezone(_dt.timezone.utc).isoformat()
    save_json(config.DRAFTS_FILE, {
        "666": {"nombre": "Rosa Díaz Méndez", "edad": "22", "telefono": "8112345678"},
        "777": {"nombre": "Luis Pérez", "edad": "25"},
    })
    _save_coll("meta", {})
    _set_meta("ficha_actualizada_666", _hace_5h)
    _set_meta("ficha_actualizada_777", _hace_1h)
    bot.sent.clear()
    _n = await H.maybe_send_ficha_reminders(bot, _ahora_1400)
    check("recordatorio ficha 5h se manda una vez", _n == 1 and len(bot.sent) == 1)
    check("recordatorio ficha va al reclutador en privado", bot.sent[0][0] == 666)
    check("recordatorio ficha trae el nombre del candidato", "Rosa Díaz Méndez" in bot.sent[0][1])
    check("recordatorio ficha dice cómo seguir", "Nueva ficha" in bot.sent[0][1])
    check("recordatorio ficha 1h no se manda", not any(c == 777 for c, _ in bot.sent))
    bot.sent.clear()
    _n = await H.maybe_send_ficha_reminders(bot, _ahora_1400)
    check("recordatorio ficha no se repite para el mismo borrador", _n == 0 and bot.sent == [])

    # 13c. Al tocar el borrador, la marca cambia y se puede recordar de nuevo.
    _hace_5h_nueva = (_ahora_1400 - _dt.timedelta(hours=5, minutes=1)).astimezone(_dt.timezone.utc).isoformat()
    _set_meta("ficha_actualizada_666", _hace_5h_nueva)
    bot.sent.clear()
    _n = await H.maybe_send_ficha_reminders(bot, _ahora_1400)
    check("recordatorio ficha se rearma al actualizar el borrador", _n == 1 and bot.sent[0][0] == 666)

    # 13d. Fuera de horario (22:00 y 07:00) no se manda nada.
    save_json(config.DRAFTS_FILE, {
        "888": {"nombre": "Ana Torres", "edad": "30"},
    })
    _set_meta("ficha_actualizada_888", _hace_5h)
    bot.sent.clear()
    _n = await H.maybe_send_ficha_reminders(bot, _cdmx13(22, 0))
    check("recordatorio ficha 22:00 no se manda", _n == 0 and bot.sent == [])
    _n = await H.maybe_send_ficha_reminders(bot, _cdmx13(7, 0))
    check("recordatorio ficha 07:00 no se manda", _n == 0 and bot.sent == [])

    # 13e. Borrador enviado/cancelado (ya no existe) no se recuerda.
    save_json(config.DRAFTS_FILE, {})
    bot.sent.clear()
    _n = await H.maybe_send_ficha_reminders(bot, _ahora_1400)
    check("recordatorio ficha sin borrador no se manda", _n == 0 and bot.sent == [])

    # 13f. Si el envío falla, no se rompe nada y no se marca recordado.
    save_json(config.DRAFTS_FILE, {
        "666": {"nombre": "Rosa Díaz Méndez", "edad": "22"},
    })
    _save_coll("meta", {})
    _set_meta("ficha_actualizada_666", _hace_5h)

    class _RaisingBot2:
        async def send_message(self, *a, **k):
            raise RuntimeError("Telegram caído (simulado)")

    check(
        "recordatorio ficha con envío fallido devuelve 0",
        await H.maybe_send_ficha_reminders(_RaisingBot2(), _ahora_1400) == 0,
    )
    check(
        "recordatorio ficha fallido no marca recordado",
        _get_meta("ficha_recordatorio_666") is None,
    )

    # 13g. /health sigue 200 aunque fallen los recordatorios.
    _orig_rem = bot_mod.maybe_send_ficha_reminders

    async def _raising_rem(bot):
        raise RuntimeError("falla simulada en recordatorios")

    bot_mod.maybe_send_ficha_reminders = _raising_rem
    _fake3 = _FakeApp()
    _web_app3 = bot_mod.make_web_app(_fake3)
    _client3 = TestClient(TestServer(_web_app3))
    await _client3.start_server()
    try:
        _resp = await _client3.get("/health")
        check(
            "/health sigue 200 aunque fallen los recordatorios",
            _resp.status == 200 and (await _resp.text()) == "ok",
        )
    finally:
        bot_mod.maybe_send_ficha_reminders = _orig_rem
        await _client3.close()

    # ------------------------------------------------------------------
    # 14. Caza de bugs (2026-12-01): botones viejos, punto rechazado,
    # re-registro, doble toque, /cancelar en grupo, fecha CDMX.
    # ------------------------------------------------------------------
    from store import clear_draft as _clear_draft  # noqa: E402
    from store import get_training_step as _get_step  # noqa: E402
    from store import load_draft as _load_draft  # noqa: E402

    _u777 = FakeUser(777, "Test4", "test4")
    _reg14 = _load_coll("registered", {})
    _reg14["777"] = {"nombre": "Test4", "username": "test4"}
    _save_coll2("registered", _reg14)

    # 14a. Re-registrarse para cambiar la CLABE conserva la capacitación.
    # (La sección 11 dejó a 222 con la capacitación completa y paso 12.)
    _u222 = FakeUser(222, "Yuvitza Valenzuela", "yuvi")
    bot.sent.clear()
    upd, m = msg_update(_u222, "/registrarme")
    await H.reg_start(upd, ctx)
    upd, m = msg_update(_u222, "Yuvitza Valenzuela")
    await H.reg_nombre(upd, ctx)
    upd, m = msg_update(_u222, "012180099988877766")
    await H.reg_cuenta(upd, ctx)
    upd, m = msg_update(_u222, "Apodaca")
    await H.reg_ciudad(upd, ctx)
    upd, m = query_update(_u222, "reg:confirm")
    state = await H.reg_confirm_callback(upd, ctx)
    check("re-registro termina", state == -1)
    recs = json.load(open(config.RECRUITERS_FILE))
    check("re-registro conserva capacitación completa", recs["222"].get("capacitacion") == "completa")
    check("re-registro conserva paso 12", recs["222"].get("training_step") == 12)
    check("re-registro conserva fecha de fin", recs["222"].get("capacitacion_en") == _hoy_iso)
    check("re-registro actualiza la CLABE", recs["222"].get("cuenta") == "012180099988877766")

    # 14b. /registrar sin nombre conserva el nombre que ya tenía.
    # (La sección 11 dejó a 333 como "Sharon".)
    upd, m = msg_update(santiago, "/registrar 333")
    ctx.args = ["333"]
    await H.cmd_registrar(upd, ctx)
    reg = json.load(open(config.REGISTERED_FILE))
    check("registrar sin nombre conserva Sharon", reg["333"].get("nombre") == "Sharon")
    check("registrar sin nombre conserva usuario", reg["333"].get("username") == "sharon")

    # 14c. Botón de capacitación viejo (paso 99) se limita al paso 12.
    upd, m = query_update(_u777, "train:next:99")
    await H.train_callback(upd, ctx)
    check("paso 99 muestra el paso 12", any("12 de 12" in e for e in m.edits))
    check("paso 99 se guarda como 11", _get_step(777) == 11)

    # 14d. Botón de puesto viejo (de otra empresa) se rechaza.
    upd, m = msg_update(_u444, "/ficha")
    state = await H.ficha_start(upd, ctx)
    for fn, text, expected in [
        (H.ficha_nombre, "Pedro Ruiz Díaz", H.FICHA_EDAD),
        (H.ficha_edad, "24", H.FICHA_TELEFONO),
        (H.ficha_telefono, "8111111111", H.FICHA_COLONIA),
    ]:
        upd, m = msg_update(_u444, text)
        state = await fn(upd, ctx)
    upd, m = msg_update(_u444, "Villas del Arco")
    state = await H.ficha_colonia(upd, ctx)
    upd, m = query_update(_u444, "ficha:empresa:CEDIS")
    state = await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(_u444, "ficha:puesto:Montacarguista HS")
    state = await H.ficha_puesto_callback(upd, ctx)
    check("puesto de otra empresa en ficha CEDIS se queda en PUESTO", state == H.FICHA_PUESTO)
    check("puesto viejo avisa que no es de CEDIS", any("no es de CEDIS" in e for e in m.edits))
    check("puesto viejo no se guarda", ctx.user_data["ficha"].get("puesto") in (None, ""))
    upd, m = query_update(_u444, "ficha:puesto:Picker")
    state = await H.ficha_puesto_callback(upd, ctx)
    check("puesto correcto avanza a FECHA", state == H.FICHA_FECHA)
    upd, m = msg_update(_u444, "/cancelar")
    await H.cmd_cancelar(upd, ctx)

    # 14e. Botón de punto viejo se rechaza en NIDEC y en CEDIS.
    upd, m = msg_update(_u444, "/ficha")
    await H.ficha_start(upd, ctx)
    for fn, text in [
        (H.ficha_nombre, "Pedro Ruiz Díaz"),
        (H.ficha_edad, "24"),
        (H.ficha_telefono, "8111111111"),
    ]:
        upd, m = msg_update(_u444, text)
        await fn(upd, ctx)
    upd, m = msg_update(_u444, "Apodaca Centro")
    await H.ficha_colonia(upd, ctx)
    upd, m = query_update(_u444, "ficha:empresa:NIDEC")
    await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(_u444, "ficha:puesto:Ayudante General")
    await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(_u444, FECHA_FUTURA)
    await H.ficha_fecha(upd, ctx)
    upd, m = query_update(_u444, "ficha:hora:9:00")
    state = await H.ficha_hora_callback(upd, ctx)
    check("ficha NIDEC llega a PUNTO", state == H.FICHA_PUNTO)
    upd, m = query_update(_u444, "ficha:punto:confirm")
    state = await H.ficha_punto_callback(upd, ctx)
    check("punto confirm viejo en NIDEC se queda en PUNTO", state == H.FICHA_PUNTO)
    check("punto viejo no deja punto en NIDEC", ctx.user_data["ficha"].get("punto") in (None, ""))
    upd, m = query_update(_u444, "ficha:punto:autozone")
    state = await H.ficha_punto_callback(upd, ctx)
    check("AutoZone en NIDEC avanza a LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(_u444, "no")
    await H.ficha_lider(upd, ctx)
    upd, m = query_update(_u444, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha NIDEC tras punto viejo termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha NIDEC guardada en AutoZone", fichas[-1]["punto"] == "AutoZone del centro de Apodaca")

    # CEDIS: "autozone" no vale; luego confirm sí.
    upd, m = msg_update(_u444, "/ficha")
    await H.ficha_start(upd, ctx)
    for fn, text in [
        (H.ficha_nombre, "Laura Gómez Pérez"),
        (H.ficha_edad, "27"),
        (H.ficha_telefono, "8122222222"),
    ]:
        upd, m = msg_update(_u444, text)
        await fn(upd, ctx)
    upd, m = msg_update(_u444, "Villas del Arco")
    await H.ficha_colonia(upd, ctx)
    upd, m = query_update(_u444, "ficha:empresa:CEDIS")
    await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(_u444, "ficha:puesto:Picker")
    await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(_u444, FECHA_FUTURA)
    state = await H.ficha_fecha(upd, ctx)
    check("ficha CEDIS llega a PUNTO con sugerencia", state == H.FICHA_PUNTO)
    upd, m = query_update(_u444, "ficha:punto:autozone")
    state = await H.ficha_punto_callback(upd, ctx)
    check("AutoZone viejo en CEDIS se queda en PUNTO", state == H.FICHA_PUNTO)
    check("AutoZone viejo no se guarda como punto CEDIS", ctx.user_data["ficha"].get("punto") in (None, ""))
    upd, m = query_update(_u444, "ficha:punto:confirm")
    state = await H.ficha_punto_callback(upd, ctx)
    check("confirm en CEDIS guarda punto y hora y avanza a LIDER", state == H.FICHA_LIDER
          and ctx.user_data["ficha"].get("punto") == "Villas del Arco (guardería, costado de bodega)"
          and ctx.user_data["ficha"].get("hora") == "9:30 a. m.")
    upd, m = msg_update(_u444, "/cancelar")
    await H.cmd_cancelar(upd, ctx)

    # 14f. Punto rechazado no queda en el borrador: tras "otro", el
    # punto escrito a mano pide su propia hora (no hereda la cita de
    # la sugerencia) y retomar la ficha vuelve a pedir el punto.
    upd, m = msg_update(_u444, "/ficha")
    await H.ficha_start(upd, ctx)
    for fn, text in [
        (H.ficha_nombre, "Sofía Hernández Luna"),
        (H.ficha_edad, "22"),
        (H.ficha_telefono, "8133333333"),
    ]:
        upd, m = msg_update(_u444, text)
        await fn(upd, ctx)
    upd, m = msg_update(_u444, "Villas del Arco")
    await H.ficha_colonia(upd, ctx)
    upd, m = query_update(_u444, "ficha:empresa:CEDIS")
    await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(_u444, "ficha:puesto:Picker")
    await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(_u444, FECHA_FUTURA)
    await H.ficha_fecha(upd, ctx)
    upd, m = query_update(_u444, "ficha:punto:otro")
    state = await H.ficha_punto_callback(upd, ctx)
    check("otro punto pide escribirlo", state == H.FICHA_PUNTO)
    check("punto rechazado no queda en el borrador", _load_draft(444).get("punto") in (None, ""))
    upd, m = msg_update(_u444, "Real del Sol")
    state = await H.ficha_punto_text(upd, ctx)
    check("punto distinto a la sugerencia pide hora manual", state == H.FICHA_HORA_MANUAL)
    check("punto distinto no hereda la hora sugerida", ctx.user_data["ficha"].get("hora") in (None, ""))
    upd, m = msg_update(_u444, "7:25")
    state = await H.ficha_hora_manual(upd, ctx)
    check("hora manual avanza a LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(_u444, "Nidia")
    await H.ficha_lider(upd, ctx)
    upd, m = query_update(_u444, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha con punto manual termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha guardada con punto y hora manuales", fichas[-1]["punto"] == "Real del Sol"
          and fichas[-1]["hora"] == "7:25 a. m.")

    # Retomar tras abandonar en "otro": vuelve a pedir el punto.
    upd, m = msg_update(_u555, "/ficha")
    await H.ficha_start(upd, ctx)
    for fn, text in [
        (H.ficha_nombre, "Diego Torres Ruiz"),
        (H.ficha_edad, "29"),
        (H.ficha_telefono, "8144444444"),
    ]:
        upd, m = msg_update(_u555, text)
        await fn(upd, ctx)
    upd, m = msg_update(_u555, "Villas del Arco")
    await H.ficha_colonia(upd, ctx)
    upd, m = query_update(_u555, "ficha:empresa:CEDIS")
    await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(_u555, "ficha:puesto:Picker")
    await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(_u555, FECHA_FUTURA)
    await H.ficha_fecha(upd, ctx)
    upd, m = query_update(_u555, "ficha:punto:otro")
    await H.ficha_punto_callback(upd, ctx)
    # Abandona sin cancelar: /ficha retoma desde el punto.
    upd, m = msg_update(_u555, "/ficha")
    state = await H.ficha_start(upd, ctx)
    check("retomar tras otro vuelve a PUNTO", state == H.FICHA_PUNTO)
    check("retomar tras otro vuelve a sugerir", any("Villas del Arco" in r for r in m.replies))
    _clear_draft(555)

    # Punto escrito igual a la sugerencia conserva su hora.
    upd, m = msg_update(_u444, "/ficha")
    await H.ficha_start(upd, ctx)
    for fn, text in [
        (H.ficha_nombre, "Karla Méndez Soto"),
        (H.ficha_edad, "21"),
        (H.ficha_telefono, "8155555555"),
    ]:
        upd, m = msg_update(_u444, text)
        await fn(upd, ctx)
    upd, m = msg_update(_u444, "Villas del Arco")
    await H.ficha_colonia(upd, ctx)
    upd, m = query_update(_u444, "ficha:empresa:CEDIS")
    await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(_u444, "ficha:puesto:Picker")
    await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(_u444, FECHA_FUTURA)
    await H.ficha_fecha(upd, ctx)
    upd, m = msg_update(_u444, "Villas del Arco")
    state = await H.ficha_punto_text(upd, ctx)
    check("punto igual a la sugerencia conserva la hora", state == H.FICHA_LIDER
          and ctx.user_data["ficha"].get("hora") == "9:30 a. m.")
    upd, m = msg_update(_u444, "/cancelar")
    await H.cmd_cancelar(upd, ctx)

    # 14g. Confirmar una ficha incompleta no la manda: retoma el dato.
    _fichas_antes = len(json.load(open(config.FICHAS_FILE)))
    bot.sent.clear()
    ctx.user_data["ficha"] = {
        "fecha": "03/12", "nombre": "Incompleto Prueba",
        "edad": "25", "telefono": "8166666666",
        "colonia": "Villas del Arco", "empresa": "CEDIS Salinas",
        "puesto": "Picker", "reclutador": "Test2", "lider": "Nidia",
    }
    upd, m = query_update(_u444, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("confirm incompleto retoma en PUNTO", state == H.FICHA_PUNTO)
    check("confirm incompleto avisa que falta un dato", any("Te falta un dato" in e for e in m.edits))
    check("confirm incompleto no guarda ficha", len(json.load(open(config.FICHAS_FILE))) == _fichas_antes)
    check("confirm incompleto no avisa a Santiago", bot.sent == [])
    upd, m = msg_update(_u444, "/cancelar")
    await H.cmd_cancelar(upd, ctx)

    # 14h. /cancelar en grupo no publica nada.
    upd, m = msg_update(_u444, "/cancelar", "group")
    state = await H.cmd_cancelar(upd, ctx)
    check("/cancelar en grupo no responde", m.replies == [] and state == -1)

    # 14i. Botones de menú y de capacitación de desconocidos se rechazan.
    # (222 ya no es desconocido: la sección 11 lo registró como Yuvitza.)
    _nadie = FakeUser(9999, "Desconocido", "nadie")
    upd, m = query_update(_nadie, "menu:cap")
    await H.menu_callback(upd, ctx)
    check("menú de desconocido se rechaza", any("solo para el equipo" in r for r in m.replies))
    upd, m = query_update(_nadie, "train:next:5")
    await H.train_callback(upd, ctx)
    check("capacitación de desconocido se rechaza", any("solo para el equipo" in e for e in m.edits))
    check("capacitación de desconocido no crea registro", "9999" not in json.load(open(config.RECRUITERS_FILE)))
    upd, m = query_update(_nadie, "train:done")
    await H.train_callback(upd, ctx)
    check("terminar de desconocido no avisa a Santiago", bot.sent == [])

    # 14j. La fecha de fin de capacitación es en CDMX, no en UTC.
    check(
        "hoy CDMX de 01:30 UTC es el día anterior",
        H._hoy_cdmx_iso(_dt.datetime(2026, 12, 2, 1, 30, tzinfo=_dt.timezone.utc)) == "2026-12-01",
    )
    check(
        "hoy CDMX de 07:30 UTC es el mismo día",
        H._hoy_cdmx_iso(_dt.datetime(2026, 12, 2, 7, 30, tzinfo=_dt.timezone.utc)) == "2026-12-02",
    )
    _orig_hoy = H._hoy_cdmx_iso
    H._hoy_cdmx_iso = lambda now=None: "2026-12-01"
    try:
        upd, m = query_update(_u777, "train:next:11")
        await H.train_callback(upd, ctx)
        upd, m = query_update(_u777, "train:done")
        await H.train_callback(upd, ctx)
    finally:
        H._hoy_cdmx_iso = _orig_hoy
    recs = json.load(open(config.RECRUITERS_FILE))
    check("fin de capacitación guarda fecha CDMX", recs["777"].get("capacitacion_en") == "2026-12-01")

    # 14k. Doble toque en "Mandar" no duplica la ficha ni el aviso.
    upd, m = msg_update(_u444, "/ficha")
    await H.ficha_start(upd, ctx)
    for fn, text in [
        (H.ficha_nombre, "Doble Toque Prueba"),
        (H.ficha_edad, "23"),
        (H.ficha_telefono, "8177777777"),
    ]:
        upd, m = msg_update(_u444, text)
        await fn(upd, ctx)
    upd, m = msg_update(_u444, "Apodaca Centro")
    await H.ficha_colonia(upd, ctx)
    upd, m = query_update(_u444, "ficha:empresa:NIDEC")
    await H.ficha_empresa_callback(upd, ctx)
    upd, m = query_update(_u444, "ficha:puesto:Ayudante General")
    await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(_u444, FECHA_FUTURA)
    await H.ficha_fecha(upd, ctx)
    upd, m = query_update(_u444, "ficha:hora:9:00")
    await H.ficha_hora_callback(upd, ctx)
    upd, m = query_update(_u444, "ficha:punto:autozone")
    await H.ficha_punto_callback(upd, ctx)
    upd, m = msg_update(_u444, "no")
    await H.ficha_lider(upd, ctx)
    _fichas_antes = len(json.load(open(config.FICHAS_FILE)))
    bot.sent.clear()
    _upd1, _m1 = query_update(_u444, "ficha:confirm")
    _upd2, _m2 = query_update(_u444, "ficha:confirm")
    await asyncio.gather(
        H.ficha_confirm_callback(_upd1, ctx),
        H.ficha_confirm_callback(_upd2, ctx),
    )
    _fichas_despues = json.load(open(config.FICHAS_FILE))
    check("doble toque guarda una sola ficha", len(_fichas_despues) == _fichas_antes + 1)
    check("doble toque avisa una sola vez a Santiago", sum(
        1 for c, t in bot.sent
        if c == 999 and "Doble Toque Prueba" in t
    ) == 1)

    # 15. ¿Qué empresa le ofrezco? + ficha automática + recordatorios
    upd, m = msg_update(_u444, "/ofrezco")
    state = await H.ofrezco_start(upd, ctx)
    check("ofrezco inicia en EDAD", state == H.REC_EDAD)
    upd, m = msg_update(_u444, "34")
    state = await H.ofrezco_edad(upd, ctx)
    check("ofrezco edad -> sexo", state == H.REC_SEXO)
    upd, m = query_update(_u444, "ofrezco:sexo:hombre")
    state = await H.ofrezco_sexo(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:esc:1")
    state = await H.ofrezco_escolaridad(upd, ctx)
    check("ofrezco escolaridad -> experiencia", state == H.REC_EXPERIENCIA)
    upd, m = query_update(_u444, "ofrezco:exp:sin")
    state = await H.ofrezco_experiencia(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:turno:fijo")
    state = await H.ofrezco_turno(upd, ctx)
    upd, m = msg_update(_u444, "Félix U. Gómez, Monterrey")
    state = await H.ofrezco_colonia(upd, ctx)
    check("dinámico: colonia con 1 opción -> resultado sin preguntar ruta",
          state == -1)
    _todo = " ".join(m.replies + m.edits)
    check("ofrezco fijo primaria recomienda Lenovo", "Lenovo" in _todo)
    check("ofrezco tarjeta completa sueldo y prestaciones",
          "$343.47" in _todo and "Fondo 13%" in _todo and "TU PAGO: $500" in _todo)
    check("ofrezco botón Agendar ficha", any(
        "Agendar ficha" in (b.text or "")
        for mk in m.markups if mk for row in getattr(mk, "inline_keyboard", [])
        for b in row))
    upd, m = query_update(_u444, "fichaauto:LENOVO")
    state = await H.ficha_start(upd, ctx)
    check("ficha automática Lenovo preset", ctx.user_data["ficha"].get("empresa") == "Lenovo")
    check("agendar precarga edad y colonia del filtro",
          ctx.user_data["ficha"].get("edad") == "34"
          and "Félix" in (ctx.user_data["ficha"].get("colonia") or ""))
    upd, m = msg_update(_u444, "/cancelar")
    await H.cmd_cancelar(upd, ctx)
    # Recordatorios noche anterior / día 2 (fecha relativa a hoy CDMX)
    import datetime as _dt2
    _hoy = _dt2.datetime.now(H.TZ_CDMX).date()
    _manana = _hoy + _dt2.timedelta(days=1)
    _ayer = _hoy - _dt2.timedelta(days=1)
    H.save_fichas([
        {"nombre": "Cita Mañana", "empresa": "Lenovo", "telefono": "8100000001",
         "fecha": _manana.strftime("%d/%m"), "punto": "Agencia HUNTER7",
         "hora": "6:30 a. m.", "telegram_id": 444},
        {"nombre": "Dia Dos", "empresa": "CEDIS Salinas", "telefono": "8100000002",
         "fecha": _ayer.strftime("%d/%m"), "punto": "Pueblo Nuevo",
         "hora": "5:50 a. m.", "telegram_id": 444},
    ])
    bot.sent.clear()
    _noche = _dt2.datetime.combine(_hoy, _dt2.time(19, 0), tzinfo=H.TZ_CDMX)
    _enviados = await H.maybe_send_candidato_reminders(bot, now=_noche)
    check("recordatorio noche anterior + día 2 + aviso Santiago", _enviados == 3 and any(c == 999 and "Día 2" in t for c, t in bot.sent))
    _enviados2 = await H.maybe_send_candidato_reminders(bot, now=_noche)
    check("recordatorios no se duplican", _enviados2 == 0)
    _res = H.build_resumen_text(_hoy)
    check("resumen sin fichas hoy no inventa", isinstance(_res, str))

    # 16. Menú simple + Volver/Corregir en ficha + recomendador con botones
    _menu_labels = [b.text for row in H.main_menu_keyboard().inline_keyboard
                    for b in row]
    check("menú simple en orden aprobado", _menu_labels == [
        "🏭 Vacantes", "📋 Nueva ficha", "🤔 ¿Qué empresa le ofrezco?",
        "📊 Mi avance", "❓ Ayuda", "🎓 Capacitación"])
    check("menú sin Registrarme (sigue /registrarme)",
          not any("Registrarme" in t for t in _menu_labels))
    # Volver: de edad regresa a nombre sin borrar datos
    ctx.user_data["ficha"] = {"reclutador": "Mari", "nombre": "Ana López García"}
    upd, m = query_update(_u444, f"ficha:back:{H.FICHA_NOMBRE}")
    state = await H.ficha_back_callback(upd, ctx)
    check("ficha Volver regresa a nombre", state == H.FICHA_NOMBRE)
    check("ficha Volver trae ejemplo", any("Ejemplo:" in r for r in m.replies))
    check("ficha Volver no borra nombre",
          ctx.user_data["ficha"].get("nombre") == "Ana López García")
    # Corregir un dato desde el resumen
    ctx.user_data["ficha"] = {
        "reclutador": "Mari", "nombre": "Ana López García", "edad": "25",
        "telefono": "8100000000", "colonia": "Pueblo Nuevo, Apodaca",
        "empresa": "Lenovo", "puesto": "Ayudante General", "fecha": "11/12",
        "punto": "Pueblo Nuevo, iglesia", "hora": "7:10 a. m.",
        "lider": "Nidia Ramírez"}
    upd, m = query_update(_u444, "ficha:corregir")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("resumen Corregir abre lista de datos", state == H.FICHA_CORREGIR)
    upd, m = query_update(_u444, "ficha:edit:telefono")
    state = await H.ficha_edit_callback(upd, ctx)
    check("corregir teléfono pide teléfono", state == H.FICHA_TELEFONO)
    upd, m = msg_update(_u444, "81 9999 8888")
    state = await H.ficha_telefono(upd, ctx)
    check("teléfono corregido regresa al resumen", state == H.FICHA_CONFIRMAR)
    check("teléfono corregido guardado",
          ctx.user_data["ficha"].get("telefono") == "81 9999 8888")
    check("resumen trae Confirmar y Corregir", any(
        "Confirmar y enviar" in (b.text or "")
        for mk in m.markups if mk for row in getattr(mk, "inline_keyboard", [])
        for b in row))
    ctx.user_data.pop("ficha", None)
    # Recomendador solo con botones: edad, escolaridad, turno, zona
    upd, m = msg_update(_u444, "/ofrezco")
    state = await H.ofrezco_start(upd, ctx)
    check("ofrezco edad con botones", any(
        (b.callback_data or "").startswith("ofrezco:edad:")
        for mk in m.markups if mk for row in getattr(mk, "inline_keyboard", [])
        for b in row))
    upd, m = query_update(_u444, "ofrezco:edad:50")
    state = await H.ofrezco_edad(upd, ctx)
    check("ofrezco edad botón -> sexo", state == H.REC_SEXO)
    upd, m = query_update(_u444, f"ofrezco:back:{H.REC_EDAD}")
    state = await H.ofrezco_back_callback(upd, ctx)
    check("ofrezco Volver regresa a edad", state == H.REC_EDAD)
    upd, m = query_update(_u444, "ofrezco:edad:50")
    await H.ofrezco_edad(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:sexo:mujer")
    await H.ofrezco_sexo(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:esc:1")
    await H.ofrezco_escolaridad(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:exp:sin")
    await H.ofrezco_experiencia(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:turno:fijo")
    state = await H.ofrezco_turno(upd, ctx)
    check("ofrezco turno -> colonia con zonas", state == H.REC_COLONIA)
    upd, m = query_update(_u444, "ofrezco:colonia:Apodaca")
    state = await H.ofrezco_colonia(upd, ctx)
    check("dinámico: zona botón con 1 opción termina en resultado",
          state == -1)
    check("ofrezco zona botón recomienda Lenovo",
          any("Lenovo" in r for r in m.replies + m.edits))

    # 17. Filtrado exacto: ejemplos Santiago
    from companies import recomendar as _rec
    _r = _rec(30, 1, "fijo", "Ciénega", sexo="mujer", experiencia="sin",
              requiere_ruta=True)
    check("ejemplo turno fijo ruta Ciénega primaria = Lenovo",
          [c for c, _ in _r] == ["LENOVO"])
    _r = _rec(30, 2, "fijo", "Villas de Carrizalejo, Ciénega",
              experiencia="ensamble", requiere_ruta=True)
    check("ejemplo fijo Ciénega ensamble = Panduit P2 y Lenovo",
          [c for c, _ in _r] == ["PANDUIT", "LENOVO"])
    _r = _rec(30, 2, "fijo", "Ciénega", experiencia="sin", requiere_ruta=True)
    check("fijo sin ensamble no ofrece Panduit P2",
          "PANDUIT" not in [c for c, _ in _r])
    _r = _rec(40, 1, "cualquiera", "Ciénega", experiencia="sin",
              requiere_ruta=True, sin_examen=True)
    check("sin examen médico = ALCO/Lenovo vista",
          set(c for c, _ in _r) == {"ALCO", "LENOVO"})
    _r = _rec(25, 2, "rotativo", "Apodaca", sexo="mujer", experiencia="sin",
              sin_desfasada=True)
    check("sin desfasada mujer excluye hombres y desfasadas",
          set(c for c, _ in _r) == {"CEDIS", "DALTILE"})
    _r = _rec(25, 1, "rotativo", "Escobedo", sexo="hombre",
              experiencia="fabrica", requiere_ruta=True)
    check("hombre fábrica Escobedo incluye Brembo",
          "BREMBO" in [c for c, _ in _r])
    _r = _rec(25, 1, "rotativo", "Escobedo", sexo="mujer",
              experiencia="fabrica", requiere_ruta=True)
    check("mujer nunca Brembo/Indalum",
          not ({"BREMBO", "INDALUM"} & set(c for c, _ in _r)))
    # Flujo completo ejemplo Ciénega + Ver otra opción + Agendar Panduit
    upd, m = msg_update(_u444, "/ofrezco")
    await H.ofrezco_start(upd, ctx)
    upd, m = msg_update(_u444, "30")
    await H.ofrezco_edad(upd, ctx)
    for _data, _fn in [("ofrezco:sexo:hombre", H.ofrezco_sexo),
                       ("ofrezco:esc:2", H.ofrezco_escolaridad),
                       ("ofrezco:exp:ensamble", H.ofrezco_experiencia),
                       ("ofrezco:turno:fijo", H.ofrezco_turno)]:
        upd, m = query_update(_u444, _data)
        await _fn(upd, ctx)
    upd, m = msg_update(_u444, "Villas de Carrizalejo, Ciénega")
    state = await H.ofrezco_colonia(upd, ctx)
    check("dinámico: ruta se salta si todas tienen ruta en su zona",
          state == H.REC_RESTRICCIONES)
    upd, m = query_update(_u444, "ofrezco:rest:ninguna")
    await H.ofrezco_restricciones(upd, ctx)
    _todo = " ".join(m.replies + m.edits)
    check("flujo Ciénega muestra Panduit completo",
          "Panduit" in _todo and "$417" in _todo and "Plaza Carrizalejo" in _todo)
    upd, m = query_update(_u444, "ofrezco:ver:1")
    await H.ofrezco_ver_callback(upd, ctx)
    check("ver otra opción muestra Lenovo Ciénega-Ara",
          any("Lenovo" in r and "Ciénega-Ara" in r for r in m.edits))
    upd, m = query_update(_u444, "fichaauto:PANDUIT")
    state = await H.ficha_start(upd, ctx)
    check("agendar Panduit precarga Planta 2 y colonia",
          ctx.user_data["ficha"].get("puesto") == "Ayudante General Planta 2"
          and "Carrizalejo" in (ctx.user_data["ficha"].get("colonia") or ""))
    upd, m = msg_update(_u444, "/cancelar")
    await H.cmd_cancelar(upd, ctx)

    # Mejoras 2026-12-09: fichas hoy, persistencia, guía nuevo
    _hoy_iso = _dt2.datetime.now(H.TZ_CDMX).isoformat(timespec="seconds")
    H.save_fichas([
        {"nombre": "Ana Hoy", "empresa": "Lenovo", "puesto": "Ayudante General",
         "reclutador": "Mari", "hora": "6:30 a. m.", "punto": "Agencia HUNTER7",
         "telegram_id": 444, "enviado_en": _hoy_iso},
        {"nombre": "Luis Hoy", "empresa": "Lenovo", "reclutador": "Mari",
         "telegram_id": 444, "enviado_en": _hoy_iso},
        {"nombre": "Eva Hoy", "empresa": "CEDIS Salinas", "reclutador": "Yuvitza",
         "telegram_id": 444, "enviado_en": _hoy_iso},
    ])
    _fh = H.build_fichas_hoy_text()
    check("fichas hoy por empresa agrupa y cuenta",
          "Lenovo: 2" in _fh and "CEDIS Salinas: 1" in _fh and "Ana Hoy" in _fh)
    check("botón fichas hoy intención", H.MENU_BUTTONS[H.BTN_FICHAS_HOY] == "fichashoy"
          and H.detectar_intencion("fichas de hoy") == "fichashoy")
    _convs = H.build_handlers()
    _persistentes = [h for h in _convs if getattr(h, "persistent", False)]
    check("3 conversaciones persistentes con nombre",
          sorted(h.name for h in _persistentes) == ["ficha", "ofrezco", "registro"])
    check("ayuda trae guía para nuevos",
          "¿Eres nuevo/a?" in H.AYUDA_TEXT and "Qué NO prometer" in H.AYUDA_TEXT
          and "Checklist antes de la cita" in H.AYUDA_TEXT)
    check("resultado filtro trae texto sugerido y checklist",
          "Texto sugerido para tu candidato" in _todo
          and "Checklist antes de la cita" in _todo)

    # 18. Flujo dinámico + texto sugerido para WhatsApp
    # Salta sexo si ya no queda empresa solo-hombres (61+).
    upd, m = msg_update(_u444, "/ofrezco")
    await H.ofrezco_start(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:edad:65")
    state = await H.ofrezco_edad(upd, ctx)
    check("dinámico: 61+ salta sexo -> escolaridad",
          state == H.REC_ESCOLARIDAD)
    # Salta experiencia si Brembo/Panduit ya salieron (sin estudios).
    upd, m = msg_update(_u444, "/ofrezco")
    await H.ofrezco_start(upd, ctx)
    upd, m = msg_update(_u444, "30")
    await H.ofrezco_edad(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:sexo:mujer")
    await H.ofrezco_sexo(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:esc:0")
    state = await H.ofrezco_escolaridad(upd, ctx)
    check("dinámico: sin estudios salta experiencia -> turno",
          state == H.REC_TURNO)
    _labels = [b.text for mk in m.markups if mk
               for row in getattr(mk, "inline_keyboard", []) for b in row]
    check("dinámico: turno sin fijo ni 12h si no aplican",
          not any("Fijo de día" in t for t in _labels)
          and not any("12 horas" in t for t in _labels))
    # Sin opción al momento, con Volver (59-60 + fijo: nadie queda).
    upd, m = msg_update(_u444, "/ofrezco")
    await H.ofrezco_start(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:edad:60")
    state = await H.ofrezco_edad(upd, ctx)
    upd, m = query_update(_u444, "ofrezco:esc:1")
    state = await H.ofrezco_escolaridad(upd, ctx)
    check("dinámico: 59-60 primaria salta sexo y experiencia",
          state == H.REC_TURNO)
    upd, m = query_update(_u444, "ofrezco:turno:fijo")
    state = await H.ofrezco_turno(upd, ctx)
    _todo = " ".join(m.replies + m.edits)
    check("dinámico: sin opción avisa al momento con Volver",
          "ninguna de las 9" in _todo and state == H.REC_TURNO)
    # Botón Ver resultado ya con pocas opciones.
    upd, m = msg_update(_u444, "/ofrezco")
    await H.ofrezco_start(upd, ctx)
    upd, m = msg_update(_u444, "30")
    await H.ofrezco_edad(upd, ctx)
    for _data, _fn in [("ofrezco:sexo:hombre", H.ofrezco_sexo),
                       ("ofrezco:esc:2", H.ofrezco_escolaridad),
                       ("ofrezco:exp:ensamble", H.ofrezco_experiencia),
                       ("ofrezco:turno:fijo", H.ofrezco_turno)]:
        upd, m = query_update(_u444, _data)
        state = await _fn(upd, ctx)
    _cbs = [b.callback_data for mk in m.markups if mk
            for row in getattr(mk, "inline_keyboard", []) for b in row]
    check("dinámico: botón Ver resultado ya en colonia",
          state == H.REC_COLONIA and "ofrezco:resultado" in _cbs)
    upd, m = query_update(_u444, "ofrezco:resultado")
    state = await H.ofrezco_resultado_callback(upd, ctx)
    _todo = " ".join(m.replies + m.edits)
    check("dinámico: Ver resultado ya muestra empresa y texto sugerido",
          state == -1 and "Texto sugerido para tu candidato" in _todo
          and "Panduit Planta 2" in _todo)
    # Ruta: detalle dinámico con/sin ruta en su zona.
    upd, m = msg_update(_u444, "/ofrezco")
    await H.ofrezco_start(upd, ctx)
    upd, m = msg_update(_u444, "30")
    await H.ofrezco_edad(upd, ctx)
    for _data, _fn in [("ofrezco:sexo:mujer", H.ofrezco_sexo),
                       ("ofrezco:esc:2", H.ofrezco_escolaridad),
                       ("ofrezco:exp:sin", H.ofrezco_experiencia),
                       ("ofrezco:turno:rotativo", H.ofrezco_turno)]:
        upd, m = query_update(_u444, _data)
        await _fn(upd, ctx)
    upd, m = msg_update(_u444, "Villas de Carrizalejo, Ciénega")
    state = await H.ofrezco_colonia(upd, ctx)
    _todo = " ".join(m.replies + m.edits)
    check("dinámico: ruta muestra con/sin ruta en su zona",
          state == H.REC_RUTA and "Con ruta en su zona" in _todo
          and "Sin ruta ahí" in _todo)
    # Texto sugerido: sin pago al reclutador, DALTILE sin nombre.
    from texts import texto_sugerido_candidato as _sug
    from texts import COMPANY_PAGES as _pages
    check("sugerido: ninguna empresa trae pago al reclutador",
          all("TU PAGO" not in _sug(c) and "comisión" not in _sug(c).lower()
              for c in _pages))
    check("sugerido: DALTILE sin nombre, empresa de cerámica",
          "DALTILE" not in _sug("DALTILE")
          and "empresa de cerámica en San Pedro" in _sug("DALTILE"))
    check("sugerido: Panduit Planta 2 fijo lun-jue",
          "Planta 2" in _sug("PANDUIT", "Ayudante General Planta 2")
          and "lunes a jueves" in _sug("PANDUIT", "Ayudante General Planta 2"))
    # Botón copiar reenvía solo el texto.
    upd, m = query_update(_u444, "copiar:LENOVO")
    await H.copiar_callback(upd, ctx)
    check("copiar: reenvía solo el texto sugerido",
          m.replies and m.replies[-1] == _sug("LENOVO"))
    # Tarjeta de empresa trae sección y botón copiar.
    upd, m = query_update(_u444, "company:LENOVO")
    await H.vacantes_callback(upd, ctx)
    _todo = " ".join(m.replies + m.edits)
    _cbs = [b.callback_data for mk in m.markups if mk
            for row in getattr(mk, "inline_keyboard", []) for b in row]
    check("tarjeta: texto sugerido + botón copiar",
          "Texto sugerido para tu candidato" in _todo
          and "copiar:LENOVO" in _cbs)
    # Nuevo vs experimentado: texto corto sin guion para experimentado.
    _res_nuevo = H._ofrezco_result_text(
        "LENOVO", [], {"colonia": "Apodaca"}, 0, 1, nuevo=True)
    _res_exp = H._ofrezco_result_text(
        "LENOVO", [], {"colonia": "Apodaca"}, 0, 1, nuevo=False)
    check("nuevo trae checklist, experimentado versión corta",
          "Checklist antes de la cita" in _res_nuevo
          and "Checklist antes de la cita" not in _res_exp
          and "Texto sugerido para tu candidato" in _res_exp)
    _fichas_prev = H.load_fichas()
    H.save_fichas([{"telegram_id": 444}] * 3)
    check("experimentado: 3+ fichas ya no es nuevo",
          H._es_reclutador_nuevo(444) is False)
    H.save_fichas(_fichas_prev)

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FALLAS: {FAILURES}")
        sys.exit(1)
    print("Todos los tests de flujo pasaron.")


if __name__ == "__main__":
    asyncio.run(main())
