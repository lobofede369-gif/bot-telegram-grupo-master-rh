"""Punto de entrada del bot de Telegram (Grupo Master RH, solo reclutadores).

Modos (variable RUN_MODE):
- webhook (por defecto, para Render): recibe updates por HTTPS.
- polling (para pruebas locales): hace long-polling a Telegram.

En webhook el servidor es un aiohttp propio (python-telegram-bot 21 no
permite inyectar rutas en su servidor): POST /<token> recibe los
updates de Telegram y GET /health responde "ok" para el monitoreo de
disponibilidad (UptimeRobot). Cualquier otra ruta devuelve 404.

Variables de entorno obligatorias:
  TELEGRAM_BOT_TOKEN, FABLEAI_API_KEY, SANTIAGO_TELEGRAM_ID
En modo webhook también: RENDER_EXTERNAL_URL (Render la inyecta sola).
Opcionales: BOT_DISPLAY_NAME, FABLEAI_MODEL, RUN_MODE, PORT.
"""
import asyncio
import logging
import signal

from aiohttp import web
from telegram import Update
from telegram.ext import Application

import config
from handlers import (build_handlers, maybe_send_candidato_reminders,
                      maybe_send_ficha_reminders, maybe_send_nightly_resumen)
from persistence import StorePersistence
from store import supabase_diagnostic

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

ALLOWED_UPDATES = ["message", "callback_query"]

_HEALTH_LOCK = asyncio.Lock()


async def _error_handler(update, context) -> None:
    """Ningún error de handler tumba el bot ni deja botón girando."""
    logger.warning("Error en handler: %s", context.error, exc_info=context.error)
    try:
        if update is not None and getattr(update, "callback_query", None):
            await update.callback_query.answer(
                "😕 Algo falló, toca el botón de nuevo 🙏", show_alert=False)
    except Exception:
        pass


def build_application() -> Application:
    """Crea la aplicación de python-telegram-bot con todos los handlers.

    Con persistencia (StorePersistence sobre Supabase/JSON): si Render
    se reinicia, las conversaciones a medias y los botones inline
    siguen donde iban, no se pierde la ficha en curso."""
    app = (
        Application.builder()
        .token(config.TELEGRAM_BOT_TOKEN)
        .persistence(StorePersistence())
        .build()
    )
    for handler in build_handlers():
        app.add_handler(handler)
    app.add_error_handler(_error_handler)
    return app


def make_web_app(ptb_app) -> web.Application:
    """Aplicación web: POST /<token> (webhook de Telegram) + GET /health.

    Cualquier otra ruta (incluido GET /) devuelve 404, como antes.
    """
    async def handle_health(request):
        # El ping de UptimeRobot (cada 5 min) es también el reloj del
        # resumen nocturno y de los recordatorios de ficha a medias:
        # si toca, se mandan. Si algo falla, /health sigue
        # respondiendo 200 "ok" igual.
        # Candado: pings simultáneos no duplican resumen/recordatorios.
        if not _HEALTH_LOCK.locked():
            async with _HEALTH_LOCK:
                for _fn, _nombre in (
                    (maybe_send_nightly_resumen, "Resumen nocturno"),
                    (maybe_send_candidato_reminders, "Recordatorios candidato"),
                    (maybe_send_ficha_reminders, "Recordatorios de ficha"),
                ):
                    try:
                        await _fn(ptb_app.bot)
                    except Exception:
                        logger.warning("%s falló en /health.", _nombre,
                                       exc_info=True)
        return web.Response(text="ok")

    async def handle_webhook(request):
        token = request.match_info["token"]
        if token != config.TELEGRAM_BOT_TOKEN:
            return web.Response(status=404)
        try:
            data = await request.json()
            update = Update.de_json(data, ptb_app.bot)
        except Exception:
            return web.Response(status=400)
        if update is None:
            return web.Response(status=400)
        await ptb_app.update_queue.put(update)
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/health", handle_health)
    app.router.add_post("/{token}", handle_webhook)
    return app


async def run_webhook_server(ptb_app) -> None:
    """Levanta el servidor webhook y corre hasta SIGINT/SIGTERM."""
    web_app = make_web_app(ptb_app)
    runner = web.AppRunner(web_app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", config.PORT)
    await ptb_app.initialize()
    await ptb_app.bot.set_webhook(
        url=f"{config.WEBHOOK_BASE_URL}/{config.TELEGRAM_BOT_TOKEN}",
        allowed_updates=ALLOWED_UPDATES,
    )
    await ptb_app.start()
    await site.start()
    logger.info(
        "Modo webhook en puerto %s: %s (health en /health)",
        config.PORT,
        config.WEBHOOK_BASE_URL,
    )
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    await stop.wait()
    await site.stop()
    await runner.cleanup()
    await ptb_app.stop()
    await ptb_app.shutdown()


def main() -> None:
    missing = config.check_required()
    if missing:
        raise SystemExit(
            "Faltan variables de entorno: " + ", ".join(missing)
            + ". Revisa el README."
        )

    # Diagnóstico seguro de Supabase en logs (sin URL ni clave).
    try:
        _diag = supabase_diagnostic()
        logger.info(
            "Supabase: configurado=%s clave=%s lectura_ok=%s. %s",
            _diag["configured"], _diag["key_role"], _diag["read_ok"],
            _diag["detail"],
        )
    except Exception:
        logger.warning("Diagnóstico Supabase falló.", exc_info=True)

    app = build_application()

    if config.RUN_MODE == "polling":
        logger.info("Modo polling (pruebas locales).")
        app.run_polling(allowed_updates=ALLOWED_UPDATES)
    else:
        asyncio.run(run_webhook_server(app))


if __name__ == "__main__":
    main()
