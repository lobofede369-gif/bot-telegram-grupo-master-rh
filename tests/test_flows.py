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

    async def edit_message_text(self, text, **kwargs):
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
    check("registrado recibe menú", any("¿Qué necesitas?" in r for r in m.replies))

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
    check("capacitación paso 12 trae $540", any("$540" in e for e in m.edits))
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
    check("botón Ver vacantes abre lista", any("¿De cuál quieres ver" in e for e in m.edits))
    upd, m = msg_update(user, "/vacantes")
    await H.cmd_vacantes(upd, ctx)
    check("vacantes muestra lista", any("¿De cuál quieres ver" in r for r in m.replies))
    upd, m = query_update(user, "company:CEDIS")
    await H.vacantes_callback(upd, ctx)
    check("página CEDIS trae Santander", any("Santander" in e for e in m.edits))
    check("página CEDIS trae $472.95", any("$472.95" in e for e in m.edits))
    upd, m = query_update(user, "company:PIASA")
    await H.vacantes_callback(upd, ctx)
    check("página PIASA trae Banamex", any("Banamex" in e for e in m.edits))
    check("página PIASA trae desfasada", any("desfasada" in e for e in m.edits))
    check("página PIASA trae punto AutoZone", any("AutoZone del centro de Apodaca" in e for e in m.edits))
    check("página PIASA documentos se confirman", any("documentos" in e.lower() and "coordinador" in e.lower() for e in m.edits))
    upd, m = query_update(user, "company:PCN")
    await H.vacantes_callback(upd, ctx)
    check("página PCN trae aguinaldo", any("Aguinaldo 30 días" in e for e in m.edits))
    check("página PCN nómina se confirma", any("se confirma con el coordinador" in e for e in m.edits))
    upd, m = query_update(user, "company:NIDEC")
    await H.vacantes_callback(upd, ctx)
    check("página NIDEC trae HSBC", any("HSBC" in e for e in m.edits))
    check("página NIDEC experiencia sin confirmar", any("SIN CONFIRMAR" in e for e in m.edits))
    upd, m = query_update(user, "vac:list")
    await H.vacantes_callback(upd, ctx)
    check("volver a lista de vacantes", any("¿De cuál quieres ver" in e for e in m.edits))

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
    upd, m = query_update(user, "ficha:empresa:PCN")
    state = await H.ficha_empresa_callback(upd, ctx)
    check("ficha empresa PCN -> PUESTO", state == H.FICHA_PUESTO)
    upd, m = query_update(user, "ficha:puesto:Ayudante General")
    state = await H.ficha_puesto_callback(upd, ctx)
    check("ficha puesto -> FECHA", state == H.FICHA_FECHA)
    upd, m = msg_update(user, "mañana")
    state = await H.ficha_fecha(upd, ctx)
    check("fecha inválida se rechaza", state == H.FICHA_FECHA)
    upd, m = msg_update(user, "02/12")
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
    check("ficha guardada", len(fichas) == 1 and fichas[0]["empresa"] == "PCN")
    check("ficha enviada a Santiago", any(
        c == 999 and "FICHA" in t and "Jesús Emmanuel" in t for c, t in bot.sent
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
    check("ficha ofrece 4 empresas", kb is not None and {
        b.callback_data for row in kb.inline_keyboard for b in row
    } == {"ficha:empresa:PCN", "ficha:empresa:NIDEC",
          "ficha:empresa:CEDIS", "ficha:empresa:PIASA"})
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
    upd, m = msg_update(user, "03/12")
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
    upd, m = msg_update(user, "03/12")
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

    # 6d. Ficha PIASA: punto AutoZone y hora 9:00/10:00, como NIDEC.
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
    upd, m = query_update(user, "ficha:empresa:PIASA")
    state = await H.ficha_empresa_callback(upd, ctx)
    check("ficha empresa PIASA -> PUESTO", state == H.FICHA_PUESTO)
    check("ficha PIASA ofrece Ayudante General", any(
        b.callback_data == "ficha:puesto:Ayudante General"
        for row in m.markups[-1].inline_keyboard for b in row
    ))
    upd, m = query_update(user, "ficha:puesto:Ayudante General")
    state = await H.ficha_puesto_callback(upd, ctx)
    upd, m = msg_update(user, "04/12")
    state = await H.ficha_fecha(upd, ctx)
    check("ficha PIASA fecha -> HORA", state == H.FICHA_HORA)
    upd, m = query_update(user, "ficha:hora:10:00")
    state = await H.ficha_hora_callback(upd, ctx)
    check("ficha PIASA hora -> PUNTO", state == H.FICHA_PUNTO)
    upd, m = query_update(user, "ficha:punto:autozone")
    state = await H.ficha_punto_callback(upd, ctx)
    check("ficha PIASA punto -> LIDER", state == H.FICHA_LIDER)
    upd, m = msg_update(user, "Nidia")
    state = await H.ficha_lider(upd, ctx)
    upd, m = query_update(user, "ficha:confirm")
    state = await H.ficha_confirm_callback(upd, ctx)
    check("ficha PIASA termina", state == -1)
    fichas = json.load(open(config.FICHAS_FILE))
    check("ficha PIASA guardada", len(fichas) == 4
          and fichas[3]["empresa"] == "PIASA"
          and fichas[3]["punto"] == "AutoZone del centro de Apodaca"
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
    upd, m = msg_update(user, "03/12")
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
    upd, m = msg_update(user, "05/12")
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
    # 6 fichas (PCN 1, CEDIS 4, PIASA 1) = $540 + $2,000 + $500.
    upd, m = msg_update(user, "/avance")
    await H.cmd_avance(upd, ctx)
    check("avance muestra capacitación completa", any(
        "Capacitación completa" in r for r in m.replies
    ))
    check("avance muestra 6 fichas", any(
        "Fichas enviadas: 6" in r for r in m.replies
    ))
    check("avance trae estimado $3,040", any(
        "$3,040" in r for r in m.replies
    ))
    upd, m = query_update(user, "menu:avance")
    await H.menu_callback(upd, ctx)
    check("botón Mi avance abre el avance", any(
        "Capacitación completa" in e for e in m.edits
    ))
    _r = await _preguntar("¿Cuánto llevo ganado?")
    check("cuánto llevo ganado trae $3,040 y estimado", any(
        "$3,040" in r and "Estimado" in r for r in _r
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
    _r = await _preguntar("¿Hay ruta en Juárez para PCN?")
    check("ruta PCN Juárez trae ruta y horas", any("Juárez–Guadalupe" in r and "5:00" in r and "8:30" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Prados de la Cieneguita para PCN?")
    check("ruta PCN Prados trae Metroplex 6:10", any("Metroplex" in r and "6:10" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Lomas de San Martín para PCN?")
    check("ruta PCN Lomas no inventa parada cercana", any("no hay parada cercana" in r and "9.3 km" in r for r in _r))
    _r = await _preguntar("¿Hay ruta en Cantoral para PIASA?")
    check("ruta PIASA Cantoral trae 4:40 y llegada 5:45", any("4:40" in r and "5:45" in r for r in _r))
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

    # 11e. Fuera de la ventana (21:10 y 20:00) no se manda.
    _ahora_2110 = _dt.datetime.combine(
        _hoy_cdmx, _dt.time(21, 10), tzinfo=_ZoneInfo("America/Mexico_City")
    )
    _ahora_2000 = _dt.datetime.combine(
        _hoy_cdmx, _dt.time(20, 0), tzinfo=_ZoneInfo("America/Mexico_City")
    )
    check(
        "resumen nocturno 21:10 no se manda",
        await H.maybe_send_nightly_resumen(bot, _ahora_2110) is False,
    )
    check(
        "resumen nocturno 20:00 no se manda",
        await H.maybe_send_nightly_resumen(bot, _ahora_2000) is False,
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

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FALLAS: {FAILURES}")
        sys.exit(1)
    print("Todos los tests de flujo pasaron.")


if __name__ == "__main__":
    asyncio.run(main())
