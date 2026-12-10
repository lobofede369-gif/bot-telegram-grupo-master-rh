"""Persistencia de estados PTB sobre el store del bot (Supabase o JSON).

Sin esto, al reiniciar Render se perdían el estado de las
conversaciones (ficha/registro/filtrado a medias) y los botones
inline viejos quedaban vencidos, aunque el borrador de ficha sí
estuviera guardado. Con esto, PTB guarda user_data/chat_data/
bot_data y el estado de cada ConversationHandler persistente en la
colección `meta` (clave ptb_persistence_v1, JSON en texto): en
Supabase sobrevive a reinicios y redeploys; en local, al JSON.
No requiere tablas nuevas.
"""
import copy
import json
import logging

from telegram.ext import BasePersistence, PersistenceInput

from store import get_meta, set_meta

logger = logging.getLogger(__name__)

_META_KEY = "ptb_persistence_v1"


def _json_safe(value):
    """Solo datos JSON: lo no serializable se descarta, nunca truena."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return None


class StorePersistence(BasePersistence):
    """BasePersistence respaldada por store.meta (Supabase/JSON)."""

    def __init__(self, update_interval: float = 5.0):
        super().__init__(
            store_data=PersistenceInput(
                user_data=True, chat_data=True, bot_data=True,
                callback_data=False,
            ),
            update_interval=update_interval,
        )
        self._blob: dict | None = None

    # --- blob en meta ---
    def _load(self) -> dict:
        if self._blob is None:
            raw = None
            try:
                raw = get_meta(_META_KEY)
            except Exception:
                logger.warning("No se pudo leer la persistencia PTB.",
                               exc_info=True)
            try:
                data = json.loads(raw) if raw else {}
            except (TypeError, ValueError):
                data = {}
            if not isinstance(data, dict):
                data = {}
            self._blob = {
                "user_data": data.get("user_data") or {},
                "chat_data": data.get("chat_data") or {},
                "bot_data": data.get("bot_data") or {},
                "conversations": data.get("conversations") or {},
            }
        return self._blob

    def _save(self) -> None:
        try:
            set_meta(_META_KEY, json.dumps(self._load(), ensure_ascii=False))
        except Exception:
            logger.warning("No se pudo guardar la persistencia PTB.",
                           exc_info=True)

    # --- lectura ---
    async def get_user_data(self) -> dict:
        out = {}
        for uid, data in (self._load()["user_data"] or {}).items():
            try:
                out[int(uid)] = copy.deepcopy(data or {})
            except (TypeError, ValueError):
                continue
        return out

    async def get_chat_data(self) -> dict:
        out = {}
        for cid, data in (self._load()["chat_data"] or {}).items():
            try:
                out[int(cid)] = copy.deepcopy(data or {})
            except (TypeError, ValueError):
                continue
        return out

    async def get_bot_data(self) -> dict:
        return copy.deepcopy(self._load()["bot_data"] or {})

    async def get_callback_data(self):
        return None

    async def get_conversations(self, name: str) -> dict:
        out = {}
        convs = (self._load()["conversations"] or {}).get(name) or {}
        for key_str, state in convs.items():
            try:
                parts = tuple(
                    int(p) if str(p).lstrip("-").isdigit() else p
                    for p in str(key_str).split(",")
                )
            except Exception:
                continue
            out[parts] = state
        return out

    # --- escritura ---
    async def update_user_data(self, user_id: int, data) -> None:
        self._load()["user_data"][str(user_id)] = _json_safe(data or {})
        self._save()

    async def update_chat_data(self, chat_id: int, data) -> None:
        self._load()["chat_data"][str(chat_id)] = _json_safe(data or {})
        self._save()

    async def update_bot_data(self, data) -> None:
        self._load()["bot_data"] = _json_safe(data or {})
        self._save()

    async def update_callback_data(self, data) -> None:
        return None

    async def update_conversation(self, name: str, key, new_state) -> None:
        convs = self._load()["conversations"].setdefault(name, {})
        key_str = ",".join(str(p) for p in key)
        if new_state is None:
            convs.pop(key_str, None)
        else:
            convs[key_str] = _json_safe(new_state)
        self._save()

    async def drop_user_data(self, user_id: int) -> None:
        self._load()["user_data"].pop(str(user_id), None)
        self._save()

    async def drop_chat_data(self, chat_id: int) -> None:
        self._load()["chat_data"].pop(str(chat_id), None)
        self._save()

    async def flush(self) -> None:
        self._save()

    # Una sola instancia: la memoria es la fuente viva y el store es
    # el respaldo al reiniciar. Recargar en cada update pisaría
    # estado aún no guardado (intervalo de 5 s), así que refresh es
    # no-op a propósito.
    async def refresh_user_data(self, user_id: int, user_data) -> None:
        return None

    async def refresh_chat_data(self, chat_id: int, chat_data) -> None:
        return None

    async def refresh_bot_data(self, bot_data) -> None:
        return None
