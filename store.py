"""Almacenamiento del bot: JSON local o Supabase (memoria persistente).

Colecciones (mismo contenido en los dos backends):
- registered: allowlist {user_id: {nombre, username, registrado_en}}
- recruiters: registros {user_id: {nombre, cuenta, ciudad, ...,
  training_step, capacitacion, capacitacion_en}}
- fichas: lista de fichas enviadas a Santiago.
- drafts: borradores de ficha por reclutador {user_id: {campo: valor}}.
- meta: valores meta {clave: {"valor": ...}} (p. ej. fecha del último
  resumen nocturno).

Backend:
- Local (por defecto): archivos JSON en ./data/. En el plan gratis de
  Render el disco es efímero: si se redespliega se reinician los datos.
- Supabase (si están SUPABASE_URL y SUPABASE_SERVICE_KEY): tablas
  Postgres vía REST con httpx (ver supabase_schema.sql). Los datos
  sobreviven a los redeploys.
- Si Supabase falla (sin red, clave mala, tabla sin crear), se registra
  el error y esa operación cae al JSON local: el bot nunca se cae por
  el almacenamiento.
"""
import base64
import json
import logging
import os
import threading

import httpx

import config

logger = logging.getLogger(__name__)

# Candado para las operaciones de lectura-modificación-escritura
# (save_draft, set_training_step, ...): python-telegram-bot procesa
# updates en paralelo y dos guardados simultáneos sin candado pueden
# pisarse y perder datos. Es reentrante: las funciones públicas se
# llaman entre sí (save_draft -> load_collection + save_collection).
_STORE_LOCK = threading.RLock()

# Colección -> archivo JSON local (se lee de config en cada llamada para
# que los tests puedan apuntar a un directorio temporal).
_LOCAL_FILES = {
    "registered": lambda: config.REGISTERED_FILE,
    "recruiters": lambda: config.RECRUITERS_FILE,
    "fichas": lambda: config.FICHAS_FILE,
    "drafts": lambda: config.DRAFTS_FILE,
    "meta": lambda: config.META_FILE,
}

_COLLECTION_DEFAULTS = {
    "registered": {},
    "recruiters": {},
    "fichas": [],
    "drafts": {},
    "meta": {},
}

# Colección -> (tabla Supabase, clave primaria).
_SUPABASE_TABLES = {
    "registered": ("registered", "user_id"),
    "recruiters": ("recruiters", "user_id"),
    "fichas": ("fichas", None),
    "drafts": ("ficha_drafts", "telegram_id"),
    "meta": ("meta", "clave"),
}

# Columnas permitidas por tabla (el upsert descarta el resto).
_SUPABASE_COLUMNS = {
    "registered": {"user_id", "nombre", "username", "registrado_en"},
    "recruiters": {
        "user_id", "nombre", "cuenta", "ciudad", "username",
        "registrado_en", "training_step", "capacitacion", "capacitacion_en",
    },
    "fichas": {
        "telegram_id", "fecha", "nombre", "edad", "telefono", "colonia",
        "punto", "hora", "empresa", "puesto", "reclutador", "lider",
        "enviado_en",
    },
    "ficha_drafts": {"telegram_id", "draft"},
    "meta": {"clave", "valor"},
}


def load_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def save_json(path: str, data) -> None:
    carpeta = os.path.dirname(path)
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


class LocalBackend:
    """JSON local: mismo comportamiento que v1."""

    def load(self, name: str):
        return load_json(_LOCAL_FILES[name](), _COLLECTION_DEFAULTS[name])

    def save(self, name: str, data) -> None:
        save_json(_LOCAL_FILES[name](), data)


class SupabaseBackend:
    """Supabase vía REST (PostgREST) con httpx. Sin dependencias nuevas."""

    def __init__(self, url: str, key: str, client: httpx.Client | None = None):
        self.url = url.rstrip("/")
        self.key = key
        # trust_env=False: las variables de proxy del entorno (p. ej. las
        # del sandbox de pruebas) no deben romper ni desviar al cliente.
        self._client = client or httpx.Client(timeout=10.0, trust_env=False)

    def _headers(self) -> dict:
        return {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
        }

    def _rows(self, table: str) -> list[dict]:
        # Paginación: PostgREST limita a 1000 filas por defecto; sin
        # offset, una lista larga (fichas) se truncaría en silencio y
        # el dinero estimado y el resumen perderían fichas viejas.
        rows: list[dict] = []
        offset = 0
        while True:
            resp = self._client.get(
                f"{self.url}/rest/v1/{table}",
                params={"select": "*", "limit": 1000, "offset": offset},
                headers=self._headers(),
            )
            resp.raise_for_status()
            data = resp.json()
            if not isinstance(data, list):
                return rows
            rows.extend(data)
            if len(data) < 1000:
                return rows
            offset += 1000

    def _upsert(self, table: str, rows: list[dict], on_conflict: str) -> None:
        if not rows:
            return
        resp = self._client.post(
            f"{self.url}/rest/v1/{table}",
            params={"on_conflict": on_conflict},
            headers={
                **self._headers(),
                "Prefer": "resolution=merge-duplicates",
            },
            json=rows,
        )
        resp.raise_for_status()

    def _delete(self, table: str, query: str) -> None:
        resp = self._client.delete(
            f"{self.url}/rest/v1/{table}?{query}",
            headers=self._headers(),
        )
        resp.raise_for_status()

    def _clean_row(self, table: str, row: dict) -> dict:
        allowed = _SUPABASE_COLUMNS[table]
        return {k: v for k, v in row.items() if k in allowed}

    def load(self, name: str):
        table, pk = _SUPABASE_TABLES[name]
        rows = self._rows(table)
        if name == "fichas":
            return [
                {k: v for k, v in row.items() if k != "id"} for row in rows
            ]
        if name == "drafts":
            return {
                str(row["telegram_id"]): row.get("draft") or {}
                for row in rows
                if row.get("telegram_id") is not None
            }
        return {
            str(row[pk]): {k: v for k, v in row.items() if k != pk}
            for row in rows
            if row.get(pk) is not None
        }

    def save(self, name: str, data) -> None:
        table, pk = _SUPABASE_TABLES[name]
        if name == "fichas":
            # Reemplazo completo: borra e inserta (la lista es corta).
            self._delete(table, "id=gt.0")
            rows = [
                self._clean_row(table, {**row})
                for row in (data or [])
            ]
            if rows:
                resp = self._client.post(
                    f"{self.url}/rest/v1/{table}",
                    headers=self._headers(),
                    json=rows,
                )
                resp.raise_for_status()
            return
        if name == "drafts":
            rows = [
                {"telegram_id": uid, "draft": draft}
                for uid, draft in (data or {}).items()
            ]
            # Primero se borran los borradores que ya no están (ficha
            # enviada o cancelada) y luego se insertan los vigentes:
            # si el upsert fallara después, Supabase quedaría con los
            # borradores viejos (no con borradores fantasma que
            # disparen recordatorios de fichas ya enviadas), y el
            # respaldo local tiene los datos correctos.
            if data:
                keep = ",".join(str(uid) for uid in data.keys())
                self._delete(table, f"telegram_id=not.in.({keep})")
            else:
                self._delete(table, "telegram_id=not.is.null")
            self._upsert(table, rows, "telegram_id")
            return
        rows = [
            self._clean_row(table, {pk: uid, **rec})
            for uid, rec in (data or {}).items()
        ]
        # Borrar los que ya no están: sin esto, un reclutador quitado
        # de la allowlist resucitaba desde Supabase en la próxima carga.
        if data:
            keep = ",".join(str(uid) for uid in data.keys()
                            if str(uid).replace("-", "").isalnum())
            if keep:
                self._delete(table, f"{pk}=not.in.({keep})")
        else:
            self._delete(table, f"{pk}=not.is.null")
        self._upsert(table, rows, pk)


_BACKEND = None


def reset_backend() -> None:
    """Olvida el backend en caché (para tests)."""
    global _BACKEND
    _BACKEND = None


def supabase_key_role(key: str) -> str:
    """Tipo de clave Supabase SIN exponerla: service_role / anon /
    secret / publishable / desconocida. Solo se lee el claim `role`
    del JWT (no es secreto) o el prefijo de las claves nuevas."""
    key = (key or "").strip()
    if not key:
        return "sin clave"
    if key.startswith("sb_secret_"):
        return "secret"
    if key.startswith("sb_publishable_"):
        return "publishable"
    parts = key.split(".")
    if len(parts) == 3:
        try:
            payload = parts[1] + "=" * (-len(parts[1]) % 4)
            data = json.loads(base64.urlsafe_b64decode(payload))
            role = str(data.get("role") or "").strip()
            if role in ("service_role", "anon", "authenticated"):
                return role
        except Exception:
            pass
    return "desconocida"


def supabase_diagnostic(probe_write: bool = False) -> dict:
    """Diagnóstico seguro de Supabase: nunca incluye URL ni clave.

    - configured: están SUPABASE_URL y SUPABASE_SERVICE_KEY.
    - key_role: tipo de clave (service_role es la correcta; anon/
      publishable con RLS lee vacío y no puede escribir).
    - read_ok / write_ok: prueba real contra la tabla meta
      (write solo si probe_write: escribe y borra una clave de
      diagnóstico). None = no se probó.
    - detail: explicación corta y segura para logs/Santiago.
    """
    url, key = config.supabase_config()
    diag = {
        "configured": bool(url and key),
        "backend": "supabase" if (url and key) else "json_local",
        "key_role": supabase_key_role(key) if key else "sin clave",
        "read_ok": None,
        "write_ok": None,
        "detail": "",
    }
    if not diag["configured"]:
        diag["detail"] = (
            "Supabase no configurado: faltan SUPABASE_URL y/o "
            "SUPABASE_SERVICE_KEY; se usa JSON local (se pierde en "
            "redeploy de Render)."
        )
        return diag
    backend = SupabaseBackend(url, key)
    try:
        resp = backend._client.get(
            f"{backend.url}/rest/v1/meta",
            params={"select": "clave", "limit": 1},
            headers=backend._headers(),
        )
        diag["read_ok"] = resp.status_code == 200
        if not diag["read_ok"]:
            diag["detail"] = f"Lectura Supabase falló (HTTP {resp.status_code})."
    except Exception as exc:
        diag["read_ok"] = False
        diag["detail"] = f"Lectura Supabase falló ({type(exc).__name__})."
    if probe_write:
        try:
            backend._upsert(
                "meta",
                [{"clave": "__diagnostico__", "valor": "ok"}],
                "clave",
            )
            backend._delete("meta", "clave=eq.__diagnostico__")
            diag["write_ok"] = True
        except Exception as exc:
            diag["write_ok"] = False
            diag["detail"] = (
                f"Escritura Supabase falló ({type(exc).__name__}). "
                "Si la clave es anon/publishable, es RLS: se necesita "
                "la service_role (Settings → API)."
            )
    if not diag["detail"]:
        if diag["key_role"] in ("anon", "publishable", "authenticated"):
            diag["detail"] = (
                f"La clave es {diag['key_role']}, no service_role: con "
                "RLS puede leer vacío y fallar al escribir. Cambia "
                "SUPABASE_SERVICE_KEY por la service_role."
            )
        elif diag["key_role"] in ("service_role", "secret"):
            diag["detail"] = "Clave correcta (service_role/secret)."
        else:
            diag["detail"] = "Tipo de clave no reconocido; verifica que sea service_role."
    return diag


def get_backend():
    """Supabase si están las dos variables, si no JSON local."""
    global _BACKEND
    if _BACKEND is None:
        url, key = config.supabase_config()
        if url and key:
            _BACKEND = SupabaseBackend(url, key)
            logger.info(
                "Backend de memoria: Supabase (clave tipo %s).",
                supabase_key_role(key),
            )
            if supabase_key_role(key) in ("anon", "publishable", "authenticated"):
                logger.warning(
                    "SUPABASE_SERVICE_KEY parece anon/publishable, no "
                    "service_role: con RLS las escrituras pueden fallar "
                    "y las lecturas venir vacías."
                )
        else:
            _BACKEND = LocalBackend()
            logger.info("Backend de memoria: JSON local.")
    return _BACKEND


def _fallback():
    return LocalBackend()


def _is_empty_collection(data) -> bool:
    return not data


def load_collection(name: str, default=None, backend=None):
    """Carga una colección del backend activo; si falla, del JSON local.

    Si el backend activo (Supabase) devuelve la colección VACÍA pero
    el JSON local tiene datos, manda el JSON local: con RLS activado
    y una clave que no es service_role, PostgREST devuelve [] con
    200 (sin error) en las lecturas y 403 en las escrituras, así que
    sin esto el bot "olvidaría" registros, fichas y borradores aunque
    los datos existan. El espejo local de save_collection hace que
    el JSON local esté actualizado, así que preferirlo cuando
    Supabase viene vacío es seguro (vacío de verdad solo si el
    local también está vacío).
    """
    if default is None:
        # Copia: el default compartido no debe mutarse por el caller.
        import copy as _copy
        default = _copy.deepcopy(_COLLECTION_DEFAULTS[name])
    with _STORE_LOCK:
        try:
            result = (backend or get_backend()).load(name)
        except Exception:
            logger.warning(
                "Fallo al cargar %s del backend activo; uso JSON local.",
                name,
                exc_info=True,
            )
            try:
                return _fallback().load(name)
            except Exception:
                return default
        if backend is None and _is_empty_collection(result):
            try:
                local = _fallback().load(name)
            except Exception:
                local = None
            if not _is_empty_collection(local):
                logger.warning(
                    "Supabase devolvió %s vacío y el JSON local tiene "
                    "datos; uso JSON local.",
                    name,
                )
                return local
        return result


def save_collection(name: str, data, backend=None) -> None:
    """Guarda una colección en el backend activo; si falla, en JSON local.

    Tras guardar bien en Supabase, la misma colección se espeja en el
    JSON local (sin romper nada si el espejo falla): el JSON queda como
    respaldo actualizado y es lo que lee el respaldo de load_collection.
    """
    with _STORE_LOCK:
        active = backend or get_backend()
        try:
            active.save(name, data)
        except Exception:
            logger.warning(
                "Fallo al guardar %s en el backend activo; uso JSON local.",
                name,
                exc_info=True,
            )
            try:
                _fallback().save(name, data)
            except Exception:
                logger.warning("También falló el JSON local al guardar %s.",
                               name, exc_info=True)
            return
        if not isinstance(active, LocalBackend):
            try:
                _fallback().save(name, data)
            except Exception:
                logger.warning(
                    "No se pudo espejar %s en JSON local.",
                    name,
                    exc_info=True,
                )


# --- Borradores de ficha (corto plazo) ---
def load_draft(user_id: int) -> dict:
    drafts = load_collection("drafts", {})
    return dict(drafts.get(str(user_id)) or {})


def save_draft(user_id: int, draft: dict) -> None:
    # La lectura y la escritura van bajo el mismo candado: sin esto,
    # dos hilos podían leer el mismo dict, guardar cada uno lo suyo y
    # perder el borrador del otro.
    with _STORE_LOCK:
        drafts = load_collection("drafts", {})
        drafts[str(user_id)] = dict(draft or {})
        save_collection("drafts", drafts)


def clear_draft(user_id: int) -> None:
    with _STORE_LOCK:
        drafts = load_collection("drafts", {})
        if str(user_id) in drafts:
            del drafts[str(user_id)]
            save_collection("drafts", drafts)


# --- Valores meta (p. ej. fecha del último resumen nocturno) ---
def get_meta(clave: str) -> str | None:
    """Lee un valor meta; None si no existe."""
    meta = load_collection("meta", {})
    value = meta.get(clave)
    if isinstance(value, dict):
        value = value.get("valor")
    return value if isinstance(value, str) else None


def set_meta(clave: str, valor: str) -> None:
    """Guarda un valor meta (persiste como el resto: Supabase o JSON)."""
    with _STORE_LOCK:
        meta = load_collection("meta", {})
        meta[clave] = {"valor": valor}
        save_collection("meta", meta)


# --- Avance de capacitación (largo plazo) ---
def get_training_step(user_id: int) -> int:
    recs = load_collection("recruiters", {})
    rec = recs.get(str(user_id)) or {}
    try:
        step = int(rec.get("training_step") or 0)
    except (TypeError, ValueError):
        return 0
    # Un paso corrupto (p. ej. 99) nunca debe romper la capacitación:
    # se limita a 0-12 (12 = completa).
    return max(0, min(step, 12))


def set_training_step(user_id: int, step: int) -> None:
    with _STORE_LOCK:
        recs = load_collection("recruiters", {})
        rec = dict(recs.get(str(user_id)) or {})
        rec["training_step"] = max(0, min(int(step), 12))
        recs[str(user_id)] = rec
        save_collection("recruiters", recs)
