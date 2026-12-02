"""Punto de entrada del bot de Telegram (Grupo Master RH, solo reclutadores).

Modos (variable RUN_MODE):
- webhook (por defecto, para Render): recibe updates por HTTPS.
- polling (para pruebas locales): hace long-polling a Telegram.

Variables de entorno obligatorias:
  TELEGRAM_BOT_TOKEN, FABLEAI_API_KEY, SANTIAGO_TELEGRAM_ID
En modo webhook también: RENDER_EXTERNAL_URL (Render la inyecta sola).
Opcionales: BOT_DISPLAY_NAME, FABLEAI_MODEL, RUN_MODE, PORT.
"""
import logging

from telegram.ext import Application

import config
from handlers import build_handlers

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def main() -> None:
    missing = config.check_required()
    if missing:
        raise SystemExit(
            "Faltan variables de entorno: " + ", ".join(missing)
            + ". Revisa el README."
        )

    app = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()
    for handler in build_handlers():
        app.add_handler(handler)

    if config.RUN_MODE == "polling":
        logger.info("Modo polling (pruebas locales).")
        app.run_polling(allowed_updates=["message", "callback_query"])
    else:
        webhook_url = f"{config.WEBHOOK_BASE_URL}/{config.TELEGRAM_BOT_TOKEN}"
        logger.info("Modo webhook en puerto %s: %s", config.PORT, webhook_url)
        app.run_webhook(
            listen="0.0.0.0",
            port=config.PORT,
            url_path=config.TELEGRAM_BOT_TOKEN,
            webhook_url=webhook_url,
            allowed_updates=["message", "callback_query"],
        )


if __name__ == "__main__":
    main()
