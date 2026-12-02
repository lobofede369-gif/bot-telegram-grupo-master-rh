"""Configuración del bot: solo variables de entorno, nunca secretos en código."""
import os


def _int_env(name: str, default: int | None = None) -> int | None:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


TELEGRAM_BOT_TOKEN: str = os.environ.get("TELEGRAM_BOT_TOKEN", "")
FABLEAI_API_KEY: str = os.environ.get("FABLEAI_API_KEY", "")
FABLEAI_BASE_URL: str = os.environ.get(
    "FABLEAI_BASE_URL", "https://api.fableaiapi.com/v1"
)
FABLEAI_MODEL: str = os.environ.get("FABLEAI_MODEL", "claude-sonnet-5-5")
SANTIAGO_TELEGRAM_ID: int | None = _int_env("SANTIAGO_TELEGRAM_ID")
BOT_DISPLAY_NAME: str = os.environ.get("BOT_DISPLAY_NAME", "Asistente Grupo Master RH")

# webhook | polling
RUN_MODE: str = os.environ.get("RUN_MODE", "webhook").lower()
PORT: int = _int_env("PORT", 10000) or 10000
# URL pública de Render (Render la inyecta como RENDER_EXTERNAL_URL)
WEBHOOK_BASE_URL: str = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")

BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
DATA_DIR: str = os.path.join(BASE_DIR, "data")
REGISTERED_FILE: str = os.path.join(DATA_DIR, "registered.json")
RECRUITERS_FILE: str = os.path.join(DATA_DIR, "recruiters.json")
FICHAS_FILE: str = os.path.join(DATA_DIR, "fichas.json")
DRAFTS_FILE: str = os.path.join(DATA_DIR, "drafts.json")
META_FILE: str = os.path.join(DATA_DIR, "meta.json")

# Hora (Ciudad de México) del resumen nocturno automático para Santiago.
RESUMEN_HOUR: int = max(0, min(23, _int_env("RESUMEN_HOUR", 21)))


def supabase_config() -> tuple[str, str]:
    """URL y clave de Supabase, leídas en cada llamada (los tests
    cambian las variables de entorno). Vacías si no están puestas:
    el bot usa JSON local."""
    return (
        os.environ.get("SUPABASE_URL", "").strip(),
        os.environ.get("SUPABASE_SERVICE_KEY", "").strip(),
    )


def check_required() -> list[str]:
    """Devuelve la lista de variables obligatorias que faltan."""
    missing: list[str] = []
    if not TELEGRAM_BOT_TOKEN:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not FABLEAI_API_KEY:
        missing.append("FABLEAI_API_KEY")
    if SANTIAGO_TELEGRAM_ID is None:
        missing.append("SANTIAGO_TELEGRAM_ID")
    if RUN_MODE == "webhook" and not WEBHOOK_BASE_URL:
        missing.append("RENDER_EXTERNAL_URL (para modo webhook)")
    return missing
