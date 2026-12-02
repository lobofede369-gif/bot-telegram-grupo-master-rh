"""Almacenamiento local en JSON (v1: sin Google Sheets).

Archivos en ./data/:
- registered.json: allowlist {user_id: {nombre, username, registrado_en}}
- recruiters.json: registros {user_id: {nombre, cuenta, ciudad, ...}}
- fichas.json: lista de fichas enviadas a Santiago.
Escritura atómica (tmp + replace). En el plan gratis de Render el disco es
efímero: si se redespliega se reinician los datos; la sincronización con
Google Sheets queda para una versión posterior.
"""
import json
import os


def load_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def save_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
