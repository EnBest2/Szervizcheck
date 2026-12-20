#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Szervizcheck – Autós Szerviznyilvántartó (Asztali, teljes ablakos kiadás)
PySide6 natív asztali alkalmazás sötét műhely-témával, többjárműves váltó- és törlőmenüvel,
importálható felső emblémával, 1 éves Egyéb szűréssel és offline JSON adatbázissal.
"""

from __future__ import annotations

import base64
import copy
import ctypes
import json
import os
import ssl
import struct
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from PySide6.QtCore import (
    QBuffer,
    QDate,
    QEvent,
    QIODevice,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QThread,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetrics,
    QIcon,
    QImage,
    QIntValidator,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)


# ==============================================================================
# KONSTANSOK ÉS ELÉRÉSI UTAK
# ==============================================================================

APP_NAME = "Szervizcheck"
APP_VERSION = "1.1.0"
APP_TITLE = "Szervizcheck – Autós Szerviznyilvántartó"

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
    RESOURCE_DIR = getattr(sys, "_MEIPASS", APP_DIR)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    RESOURCE_DIR = APP_DIR


def get_default_data_file() -> str:
    """Telepített EXE esetén %APPDATA%\\Szervizcheck alá ment (frissítéskor is megmaradnak az adatok)."""
    if getattr(sys, "frozen", False):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        data_dir = os.path.join(base, "Szervizcheck")
        os.makedirs(data_dir, exist_ok=True)
        return os.path.join(data_dir, "szervizcheck_data.json")
    return os.path.join(APP_DIR, "szervizcheck_data.json")


DATA_FILE = get_default_data_file()
GIST_FILENAME = "szervizcheck_data.json"


def get_default_sync_file(data_file: str = DATA_FILE) -> str:
    """A felhő szinkron beállításait az adatfájl mellé menti (lokális, privát fájl)."""
    base_dir = os.path.dirname(os.path.abspath(data_file))
    os.makedirs(base_dir, exist_ok=True)
    return os.path.join(base_dir, "szervizcheck_sync.json")

DEFAULT_SETTINGS: Dict[str, Any] = {
    "oilInterval": 10000,
    "oilWarn": 1000,
    "timingInterval": 60000,
    "motWarnDays": 30,
    "notifEnabled": True,
    "customEmblem": "",
}

COLORS = {
    "outer_bg": "#0a0c10",
    "bg": "#0f1115",
    "sidebar": "#13171f",
    "surface": "#171b22",
    "card": "#1d222b",
    "input_bg": "#0d1016",
    "border": "#2a3140",
    "text": "#f1f5f9",
    "muted": "#94a3b8",
    "amber": "#f59e0b",
    "amber_text": "#fcd34d",
    "green": "#10b981",
    "green_text": "#6ee7b7",
    "red": "#ef4444",
    "red_text": "#fca5a5",
    "alfa": "#e11d48",
    "alfa_text": "#fda4af",
}

SVG_ICONS: Dict[str, str] = {
    "home": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 10.5L12 4l9 6.5V20a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-9.5z"/></svg>'
    ),
    "oil": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 2.7l5.6 5.6a8 8 0 1 1-11.2 0z"/></svg>'
    ),
    "other": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94'
        'l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>'
    ),
    "db": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<ellipse cx="12" cy="5" rx="8" ry="3"/>'
        '<path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/>'
        '<path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3"/></svg>'
    ),
    "costs": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 3v18h18"/><path d="M7 14l4-4 3 3 5-6"/></svg>'
    ),
    "garage": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 10l8-6 8 6v10H4z"/><path d="M9 20v-6h6v6"/></svg>'
    ),
    "settings": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06'
        'a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09'
        'a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06'
        'a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09'
        'a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06'
        'a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 .99-1.51V3a2 2 0 1 1 4 0v.09'
        'a1.65 1.65 0 0 0 1 1.51h.01a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06'
        'a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09'
        'a1.65 1.65 0 0 0-1.51 1z"/></svg>'
    ),
    "chevron": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m6 9 6 6 6-6"/></svg>'
    ),
    "calendar": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="4" width="18" height="18" rx="2"/>'
        '<path d="M16 2v4M8 2v4M3 10h18"/></svg>'
    ),
    "trash": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="3 6 5 6 21 6"/>'
        '<path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>'
        '<path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>'
    ),
    "edit": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>'
    ),
    "car_default": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M5 14l1.5-4.5A2 2 0 0 1 8.4 8h7.2a2 2 0 0 1 1.9 1.5L19 14"/>'
        '<rect x="3" y="13" width="18" height="5" rx="2"/>'
        '<circle cx="7.5" cy="18" r="1.5"/><circle cx="16.5" cy="18" r="1.5"/></svg>'
    ),
}


def create_empty_db() -> Dict[str, Any]:
    return {
        "updatedAt": 0,
        "activeVehicleId": None,
        "settings": dict(DEFAULT_SETTINGS),
        "vehicles": [],
        "entries": [],
    }


def normalize_db(raw: Any) -> Dict[str, Any]:
    out = create_empty_db()
    if not isinstance(raw, dict):
        return out
    try:
        out["updatedAt"] = max(0, int(raw.get("updatedAt") or 0))
    except (TypeError, ValueError):
        out["updatedAt"] = 0
    out["vehicles"] = raw["vehicles"] if isinstance(raw.get("vehicles"), list) else []
    out["entries"] = raw["entries"] if isinstance(raw.get("entries"), list) else []
    merged_st = dict(DEFAULT_SETTINGS)
    if isinstance(raw.get("settings"), dict):
        merged_st.update(raw["settings"])
    out["settings"] = merged_st
    aid = raw.get("activeVehicleId")
    if out["vehicles"] and not any(v.get("id") == aid for v in out["vehicles"]):
        out["activeVehicleId"] = out["vehicles"][0].get("id")
    elif not out["vehicles"]:
        out["activeVehicleId"] = None
    else:
        out["activeVehicleId"] = aid
    return out


def encode_pairing_code(token: str, gist_id: str) -> str:
    tok = (token or "").strip()
    gid = (gist_id or "").strip()
    if not tok or not gid:
        return ""
    payload = json.dumps({"t": tok, "g": gid}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "SZC1:" + base64.b64encode(payload).decode("ascii")


def decode_pairing_code(raw: str) -> Optional[Dict[str, str]]:
    s = (raw or "").strip()
    if not s.startswith("SZC1:"):
        return None
    try:
        decoded = base64.b64decode(s[5:].encode("ascii")).decode("utf-8")
        obj = json.loads(decoded)
        if not isinstance(obj, dict):
            return None
        tok = str(obj.get("t") or "").strip()
        gid = str(obj.get("g") or "").strip()
        if not tok or not gid:
            return None
        return {"token": tok, "gistId": gid}
    except Exception:
        return None


class CloudSyncWorker(QThread):
    """Háttérszálon futó GitHub Gist felhő szinkron (automatikus Gist-kereséssel és verziókövetéssel)."""

    finished_sync = Signal(dict)

    def __init__(
        self,
        action: str,
        token: str,
        gist_id: str,
        db_snapshot: Dict[str, Any],
        silent: bool = False,
        last_gist_version: str = "",
        local_dirty: bool = False,
        api_base: str = "https://api.github.com",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.action = action
        self.token = (token or "").strip()
        self.gist_id = (gist_id or "").strip()
        self.db_snapshot = copy.deepcopy(db_snapshot)
        self.silent = silent
        self.last_gist_version = (last_gist_version or "").strip()
        self.local_dirty = bool(local_dirty)
        self.api_base = api_base.rstrip("/")

    def _headers(self, has_body: bool = False) -> Dict[str, str]:
        h = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": f"Szervizcheck-Desktop/{APP_VERSION}",
        }
        if has_body:
            h["Content-Type"] = "application/json"
        return h

    def _request_json(self, method: str, url: str, body_obj: Optional[Dict[str, Any]] = None) -> Any:
        has_body = body_obj is not None
        data = json.dumps(body_obj, ensure_ascii=False).encode("utf-8") if has_body else None
        req = urllib.request.Request(url, data=data, headers=self._headers(has_body=has_body), method=method)
        ctx = ssl.create_default_context() if url.lower().startswith("https://") else None
        with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}

    @staticmethod
    def _extract_gist_version(gist: Any) -> str:
        if isinstance(gist, dict):
            hist = gist.get("history")
            if isinstance(hist, list) and hist and isinstance(hist[0], dict) and hist[0].get("version"):
                return str(hist[0]["version"])
            if gist.get("updated_at"):
                return str(gist["updated_at"])
        return ""

    @staticmethod
    def _db_summary(d: Optional[Dict[str, Any]]) -> str:
        vc = len(d.get("vehicles") or []) if isinstance(d, dict) else 0
        ec = len(d.get("entries") or []) if isinstance(d, dict) else 0
        return f"{vc} jármű, {ec} bejegyzés"

    def _find_existing_gist(self) -> Optional[Dict[str, Any]]:
        gists = self._request_json("GET", f"{self.api_base}/gists?per_page=100&t={int(time.time() * 1000)}")
        if not isinstance(gists, list):
            return None
        matches = [
            g for g in gists
            if isinstance(g, dict)
            and not g.get("public")
            and isinstance(g.get("files"), dict)
            and GIST_FILENAME in g["files"]
        ]
        if not matches:
            return None
        matches.sort(key=lambda g: str(g.get("updated_at") or ""), reverse=True)
        return matches[0]

    def _push_gist(self, gid: str) -> Dict[str, Any]:
        payload = {
            "files": {
                GIST_FILENAME: {
                    "content": json.dumps(self.db_snapshot, ensure_ascii=False, indent=2),
                }
            }
        }
        return self._request_json("PATCH", f"{self.api_base}/gists/{gid}", payload)

    def _get_gist_with_recovery(self, gid: str) -> tuple[str, Dict[str, Any]]:
        try:
            g = self._request_json("GET", f"{self.api_base}/gists/{gid}?t={int(time.time() * 1000)}")
            return gid, g
        except urllib.error.HTTPError as e:
            if e.code == 404:
                found = self._find_existing_gist()
                if found and found.get("id"):
                    new_gid = str(found["id"]).strip()
                    self.last_gist_version = ""
                    g = self._request_json("GET", f"{self.api_base}/gists/{new_gid}?t={int(time.time() * 1000)}")
                    return new_gid, g
            raise

    def _sync_against_gist(self, gid: str, res: Dict[str, Any]) -> None:
        gid, gist = self._get_gist_with_recovery(gid)
        res["gistId"] = gid
        remote_version = self._extract_gist_version(gist)
        files = gist.get("files") if isinstance(gist.get("files"), dict) else {}
        fobj = files.get(GIST_FILENAME) if isinstance(files, dict) else None
        remote_db: Optional[Dict[str, Any]] = None
        if isinstance(fobj, dict):
            content = fobj.get("content")
            if fobj.get("truncated") and fobj.get("raw_url"):
                req = urllib.request.Request(fobj["raw_url"], headers=self._headers(has_body=False), method="GET")
                ctx = ssl.create_default_context() if str(fobj["raw_url"]).lower().startswith("https://") else None
                with urllib.request.urlopen(req, timeout=20, context=ctx) as rr:
                    content = rr.read().decode("utf-8")
            if content:
                try:
                    remote_db = normalize_db(json.loads(content))
                except Exception:
                    remote_db = None

        local_empty = len(self.db_snapshot.get("vehicles") or []) == 0 and len(self.db_snapshot.get("entries") or []) == 0
        local_upd = int(self.db_snapshot.get("updatedAt") or 0)
        remote_has = bool(
            remote_db
            and (
                len(remote_db.get("vehicles") or []) > 0
                or len(remote_db.get("entries") or []) > 0
                or int(remote_db.get("updatedAt") or 0) > 0
            )
        )
        remote_upd = int(remote_db.get("updatedAt") or 0) if remote_db else 0
        remote_changed = bool(remote_version and remote_version != self.last_gist_version)

        should_pull = False
        should_push = False
        if remote_db and remote_changed and not self.local_dirty:
            should_pull = True
        elif remote_db and local_empty and local_upd == 0 and remote_has:
            should_pull = True
        elif self.local_dirty and (not self.last_gist_version or not remote_changed):
            should_push = True
        elif remote_db and remote_upd > local_upd:
            should_pull = True
        elif local_upd > remote_upd or (remote_db is None and not local_empty):
            should_push = True

        if should_pull and remote_db is not None:
            res["ok"] = True
            res["pulled"] = True
            res["remoteDb"] = remote_db
            res["gistVersion"] = remote_version
            res["message"] = f"Frissítve a felhőből ({self._db_summary(remote_db)})!"
        elif should_push:
            pushed_gist = self._push_gist(gid)
            res["ok"] = True
            res["pushed"] = True
            res["gistVersion"] = self._extract_gist_version(pushed_gist) or remote_version
            res["message"] = f"Feltöltve a felhőbe ({self._db_summary(self.db_snapshot)})!"
        else:
            res["ok"] = True
            res["gistVersion"] = remote_version or self.last_gist_version
            res["message"] = f"Minden adat naprakész ({self._db_summary(self.db_snapshot)})"

    def run(self) -> None:
        res: Dict[str, Any] = {
            "ok": False,
            "action": self.action,
            "silent": self.silent,
            "token": self.token,
            "gistId": self.gist_id,
            "gistVersion": self.last_gist_version,
            "remoteDb": None,
            "pulled": False,
            "pushed": False,
            "message": "",
        }
        try:
            if self.action in ("create", "connect"):
                # 1. Először megnézzük, létezik-e már Szervizcheck privát Gist a fiókban!
                existing = self._find_existing_gist()
                if existing and existing.get("id"):
                    self.gist_id = str(existing["id"]).strip()
                    self.last_gist_version = ""
                    self._sync_against_gist(self.gist_id, res)
                else:
                    if not self.db_snapshot.get("updatedAt"):
                        self.db_snapshot["updatedAt"] = int(time.time() * 1000)
                    body = {
                        "description": "Szervizcheck – privát felhő adatszinkron (PC ↔ Mobil)",
                        "public": False,
                        "files": {
                            GIST_FILENAME: {
                                "content": json.dumps(self.db_snapshot, ensure_ascii=False, indent=2),
                            }
                        },
                    }
                    gist = self._request_json("POST", f"{self.api_base}/gists", body)
                    res["gistId"] = str(gist.get("id") or "").strip()
                    if not res["gistId"]:
                        raise RuntimeError("Hiányzó Gist azonosító a válaszból")
                    res["ok"] = True
                    res["pushed"] = True
                    res["gistVersion"] = self._extract_gist_version(gist)
                    res["remoteDb"] = self.db_snapshot
                    res["message"] = "Privát felhő szinkron létrehozva!"

            elif self.action == "push":
                try:
                    pushed_gist = self._push_gist(self.gist_id)
                except urllib.error.HTTPError as e:
                    if e.code == 404:
                        found = self._find_existing_gist()
                        if found and found.get("id"):
                            self.gist_id = str(found["id"]).strip()
                            res["gistId"] = self.gist_id
                            pushed_gist = self._push_gist(self.gist_id)
                        else:
                            raise
                    else:
                        raise
                res["ok"] = True
                res["pushed"] = True
                res["gistVersion"] = self._extract_gist_version(pushed_gist) or self.last_gist_version
                res["message"] = f"Feltöltve a felhőbe ({self._db_summary(self.db_snapshot)})!"

            elif self.action == "sync":
                if not self.gist_id:
                    existing = self._find_existing_gist()
                    if existing and existing.get("id"):
                        self.gist_id = str(existing["id"]).strip()
                        self.last_gist_version = ""
                    else:
                        raise RuntimeError("Nincs Gist ID – használd a Csatlakozás / Keresés gombot!")
                self._sync_against_gist(self.gist_id, res)
        except urllib.error.HTTPError as e:
            res["message"] = f"HTTP {e.code}"
        except Exception as e:
            res["message"] = str(e) or "Hálózati hiba"
        self.finished_sync.emit(res)


def today_date() -> date:
    return date.today()


def today_str() -> str:
    return date.today().isoformat()


# ==============================================================================
# SEGÉDFÜGGVÉNYEK ÉS IKONKEZELÉS
# ==============================================================================

_SANS_FAMILY: Optional[str] = None
_MONO_FAMILY: Optional[str] = None


def sans_family() -> str:
    global _SANS_FAMILY
    if _SANS_FAMILY is None:
        fams = set(QFontDatabase.families())
        for candidate in ("Segoe UI", "Inter", "Roboto", "Arial"):
            if candidate in fams:
                _SANS_FAMILY = candidate
                break
        else:
            _SANS_FAMILY = "Sans Serif"
    return _SANS_FAMILY


def mono_family() -> str:
    global _MONO_FAMILY
    if _MONO_FAMILY is None:
        fams = set(QFontDatabase.families())
        for candidate in ("Cascadia Mono", "Consolas", "JetBrains Mono", "Courier New"):
            if candidate in fams:
                _MONO_FAMILY = candidate
                break
        else:
            _MONO_FAMILY = "Monospace"
    return _MONO_FAMILY


def find_app_icon_png() -> Optional[str]:
    search_dirs = [RESOURCE_DIR, APP_DIR]
    names = ("A0756501-FFE0-4A5C-B9F4-1A6CCD304E77.png", "szervizcheck.png")
    for d in search_dirs:
        for n in names:
            p = os.path.join(d, n)
            if os.path.isfile(p):
                return p
    for d in search_dirs:
        try:
            for name in sorted(os.listdir(d)):
                if name.lower().endswith(".png"):
                    return os.path.join(d, name)
        except OSError:
            pass
    return None


def load_app_icon() -> QIcon:
    png_path = find_app_icon_png()
    if png_path:
        src = QPixmap(png_path)
        if not src.isNull():
            icon = QIcon()
            for sz in (16, 24, 32, 48, 64, 128, 256):
                icon.addPixmap(src.scaled(sz, sz, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            return icon
    return QIcon(svg_pixmap("other", 48, COLORS["amber"], dpr=2.0))


def write_ico_from_png(png_path: str, ico_path: str) -> bool:
    img = QImage(png_path)
    if img.isNull():
        return False
    sizes = (16, 24, 32, 48, 64, 128, 256)
    png_blobs: List[bytes] = []
    for sz in sizes:
        scaled = img.scaled(sz, sz, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        scaled.save(buf, "PNG")
        png_blobs.append(bytes(buf.data()))
        buf.close()

    count = len(sizes)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries = bytearray()
    for sz, blob in zip(sizes, png_blobs):
        w = 0 if sz >= 256 else sz
        h = 0 if sz >= 256 else sz
        entries.extend(struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(blob), offset))
        offset += len(blob)

    with open(ico_path, "wb") as f:
        f.write(header)
        f.write(entries)
        for blob in png_blobs:
            f.write(blob)
    return True


def image_file_to_data_uri(path: str, max_dim: int = 256) -> Optional[str]:
    if not path or not os.path.isfile(path):
        return None
    if path.lower().endswith(".svg"):
        renderer = QSvgRenderer(path)
        if not renderer.isValid():
            return None
        img = QImage(max_dim, max_dim, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing, True)
        renderer.render(p, QRectF(0, 0, max_dim, max_dim))
        p.end()
    else:
        img = QImage(path)
        if img.isNull():
            return None
        if img.width() > max_dim or img.height() > max_dim:
            img = img.scaled(max_dim, max_dim, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    ok = img.save(buf, "PNG")
    raw = bytes(buf.data())
    buf.close()
    if not ok or not raw:
        return None
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def data_uri_to_pixmap(uri: str) -> Optional[QPixmap]:
    if not uri or not uri.startswith("data:image/"):
        return None
    try:
        _, b64 = uri.split(",", 1)
        raw = base64.b64decode(b64)
        pm = QPixmap()
        if pm.loadFromData(raw):
            return pm
    except Exception:
        pass
    return None


def make_circular_pixmap(src: QPixmap, diameter: int, dpr: float = 2.0) -> QPixmap:
    px = int(round(diameter * dpr))
    out = QPixmap(px, px)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    clip = QPainterPath()
    clip.addEllipse(QRectF(0, 0, px, px))
    p.setClipPath(clip)

    scaled = src.scaled(px, px, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    sx = (scaled.width() - px) / 2.0
    sy = (scaled.height() - px) / 2.0
    p.drawPixmap(QRectF(0, 0, px, px), scaled, QRectF(sx, sy, px, px))
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


def svg_pixmap(icon_key: str, size: int, color: str, dpr: float = 2.0) -> QPixmap:
    svg_data = SVG_ICONS[icon_key].replace("currentColor", color).encode("utf-8")
    renderer = QSvgRenderer(svg_data)
    px_size = int(round(size * dpr))
    pm = QPixmap(px_size, px_size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, px_size, px_size))
    painter.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def dot_icon(color_hex: str, size: int = 10, dpr: float = 2.0) -> QIcon:
    px = int(round(size * dpr))
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color_hex))
    margin = dpr
    p.drawEllipse(QRectF(margin, margin, px - 2 * margin, px - 2 * margin))
    p.end()
    pm.setDevicePixelRatio(dpr)
    return QIcon(pm)


def fmt_num(n: Any) -> str:
    try:
        val = int(round(float(n or 0)))
    except (TypeError, ValueError):
        val = 0
    return f"{val:,}".replace(",", " ")


def fmt_ft(n: Any) -> str:
    return f"{fmt_num(n)} Ft"


def fmt_date(d: Optional[str]) -> str:
    return str(d).replace("-", ".") + "." if d else "—"


def parse_iso_date(d: Optional[str]) -> Optional[date]:
    if not d:
        return None
    try:
        return date.fromisoformat(str(d)[:10])
    except ValueError:
        return None


def parse_nonneg_int(text: str, default: int = 0) -> int:
    s = (text or "").strip().replace(" ", "")
    if not s:
        return default
    try:
        return max(0, int(s))
    except ValueError:
        return default


def parse_optional_km(text: str) -> Optional[int]:
    s = (text or "").strip().replace(" ", "")
    if s == "":
        return None
    try:
        return max(0, int(s))
    except ValueError:
        return 0


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        else:
            sub = item.layout()
            if sub is not None:
                clear_layout(sub)


def make_badge(text: str, variant: str = "muted", mono: bool = False, font_px: int = 10) -> QLabel:
    styles = {
        "green": ("rgba(16, 185, 129, 0.14)", "#6ee7b7", "rgba(16, 185, 129, 0.50)"),
        "amber": ("rgba(245, 158, 11, 0.14)", "#fcd34d", "rgba(245, 158, 11, 0.50)"),
        "red": ("rgba(239, 68, 68, 0.14)", "#fca5a5", "rgba(239, 68, 68, 0.50)"),
        "alfa": ("rgba(225, 29, 72, 0.16)", "#fda4af", "rgba(225, 29, 72, 0.50)"),
        "muted": ("rgba(148, 163, 184, 0.12)", "#cbd5e1", "#2a3140"),
    }
    bg, fg, bd = styles.get(variant, styles["muted"])
    lbl = QLabel(text)
    lbl.setTextFormat(Qt.PlainText)
    lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
    fam = mono_family() if mono else sans_family()
    lbl.setStyleSheet(
        f"background-color: {bg}; color: {fg}; border: 1px solid {bd}; "
        f"border-radius: 10px; padding: 3px 9px; "
        f"font-family: '{fam}'; font-size: {font_px}px; font-weight: 700;"
    )
    return lbl


def make_button(text: str, variant: str = "default", small: bool = False, mono: bool = False) -> QPushButton:
    styles = {
        "default": ("#1d222b", "#f1f5f9", "#2a3140", "#262d3a"),
        "amber": ("#f59e0b", "#111318", "#f59e0b", "#fbbf24"),
        "green": ("#10b981", "#052e1e", "#10b981", "#34d399"),
        "alfa": ("#e11d48", "#ffffff", "#e11d48", "#f43f5e"),
        "red": ("rgba(239, 68, 68, 0.14)", "#fca5a5", "rgba(239, 68, 68, 0.50)", "rgba(239, 68, 68, 0.28)"),
    }
    bg, fg, bd, hov = styles.get(variant, styles["default"])
    btn = QPushButton(text)
    btn.setCursor(Qt.PointingHandCursor)
    fam = mono_family() if mono else sans_family()
    pad = "6px 11px" if small else "9px 14px"
    fpx = 11.5 if small else 12.5
    btn.setStyleSheet(
        f"QPushButton {{ background-color: {bg}; color: {fg}; border: 1px solid {bd}; "
        f"border-radius: 10px; padding: {pad}; font-family: '{fam}'; font-size: {fpx}px; font-weight: 700; }}"
        f"QPushButton:hover {{ background-color: {hov}; }}"
    )
    return btn


def make_card(radius: int = 16) -> QFrame:
    f = QFrame()
    f.setObjectName("scCard")
    f.setStyleSheet(f"#scCard {{ background-color: #171b22; border: 1px solid #2a3140; border-radius: {radius}px; }}")
    return f


def make_empty_box(text: str) -> QFrame:
    f = QFrame()
    f.setObjectName("scEmpty")
    f.setStyleSheet("#scEmpty { background: transparent; border: 1px dashed #2a3140; border-radius: 14px; }")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(16, 24, 16, 24)
    lbl = QLabel(text)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setWordWrap(True)
    lbl.setStyleSheet("font-size: 13px; color: #94a3b8;")
    lay.addWidget(lbl)
    return f


def make_field_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet("font-size: 11.5px; font-weight: 600; color: #94a3b8;")
    return lbl


def set_windows_app_id_and_dark_bar(window: Optional[QMainWindow] = None) -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Szervizcheck.Desktop.App.1")
    except Exception:
        pass
    if window is not None:
        try:
            hwnd = int(window.winId())
            value = ctypes.c_int(1)
            for attr in (20, 19):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
                )
        except Exception:
            pass


# ==============================================================================
# EGYEDI ASZTALI WIDGETEK
# ==============================================================================

class FlowLayout(QLayout):
    def __init__(self, parent: Optional[QWidget] = None, h_spacing: int = 6, v_spacing: int = 6):
        super().__init__(parent)
        self._items: List[Any] = []
        self._h_space = h_spacing
        self._v_space = v_spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return size + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line_h = eff.x(), eff.y(), 0
        for item in self._items:
            sz = item.sizeHint()
            next_x = x + sz.width() + self._h_space
            if next_x - self._h_space > eff.right() + 1 and line_h > 0:
                x = eff.x()
                y += line_h + self._v_space
                next_x = x + sz.width() + self._h_space
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), sz))
            x = next_x
            line_h = max(line_h, sz.height())
        return y + line_h - rect.y() + m.bottom()


class EmblemWidget(QPushButton):
    def __init__(self, diameter: int = 42, clickable: bool = True, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._diameter = diameter
        self._clickable = clickable
        self._pixmap: Optional[QPixmap] = None
        self._hovered = False
        self.setFixedSize(diameter, diameter)
        self.setAttribute(Qt.WA_Hover, True)
        if clickable:
            self.setCursor(Qt.PointingHandCursor)
            self.setToolTip("Kattints az embléma importálásához vagy cseréjéhez")
        else:
            self.setEnabled(False)

    def set_emblem_pixmap(self, pm: Optional[QPixmap]) -> None:
        self._pixmap = pm
        self.update()

    def enterEvent(self, event) -> None:
        if self._clickable:
            self._hovered = True
            self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if self._clickable:
            self._hovered = False
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        d = self._diameter
        p.setBrush(QColor(COLORS["input_bg"]))
        p.setPen(QPen(QColor(COLORS["amber"] if self._hovered else COLORS["border"]), 1.5))
        p.drawEllipse(QRectF(1.0, 1.0, d - 2.0, d - 2.0))

        inner_d = d - 4
        if self._pixmap and not self._pixmap.isNull():
            circ = make_circular_pixmap(self._pixmap, inner_d, dpr=self.devicePixelRatioF() or 2.0)
            p.drawPixmap(QPointF(2.0, 2.0), circ)
        else:
            ico_sz = int(d * 0.56)
            pm = svg_pixmap("car_default", ico_sz, COLORS["amber"], dpr=self.devicePixelRatioF() or 2.0)
            off = (d - ico_sz) / 2.0
            p.drawPixmap(QPointF(off, off), pm)
        p.end()


class SidebarNavButton(QPushButton):
    """Függőleges oldalsáv navigációs gomb az asztali nézethez."""

    def __init__(self, tab_id: str, icon_key: str, label: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.tab_id = tab_id
        self.icon_key = icon_key
        self._label = label
        self._active = False
        self._hovered = False
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(44)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAttribute(Qt.WA_Hover, True)

    def set_active(self, active: bool) -> None:
        if self._active != active:
            self._active = active
            self.update()

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()

        if self._active:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(245, 158, 11, 34))
            p.drawRoundedRect(QRectF(0, 0, w, h), 11, 11)
            p.setBrush(QColor(COLORS["amber"]))
            p.drawRoundedRect(QRectF(0, 9, 3.5, h - 18), 2, 2)
            color = COLORS["amber"]
        elif self._hovered:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 11))
            p.drawRoundedRect(QRectF(0, 0, w, h), 11, 11)
            color = COLORS["text"]
        else:
            color = COLORS["muted"]

        ico_sz = 18
        pm = svg_pixmap(self.icon_key, ico_sz, color, dpr=self.devicePixelRatioF() or 2.0)
        p.drawPixmap(QPointF(14, (h - ico_sz) / 2.0), pm)

        f = QFont(sans_family())
        f.setPixelSize(13)
        f.setWeight(QFont.Bold if self._active else QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(color))
        p.drawText(QRectF(42, 0, w - 50, h), Qt.AlignVCenter | Qt.AlignLeft, self._label)
        p.end()


class ClickableCard(QFrame):
    clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class VehicleSwitcherButton(QFrame):
    """Kattintható fejléc autóválasztó (a névre ÉS a nyílra kattintva is megnyitja a váltó/törlő menüt)."""

    clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("vehSwitcher")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumWidth(260)
        self.setMaximumWidth(460)
        self.setStyleSheet(
            "#vehSwitcher { background-color: #0d1016; border: 1px solid #2a3140; border-radius: 12px; }"
            "#vehSwitcher:hover { border-color: #f59e0b; background-color: #121620; }"
        )
        hl = QHBoxLayout(self)
        hl.setContentsMargins(12, 7, 8, 7)
        hl.setSpacing(10)

        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(1)
        self.name_lbl = QLabel("Nincs még autó")
        self.name_lbl.setTextFormat(Qt.PlainText)
        self.name_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #f1f5f9;")
        self.meta_lbl = QLabel("Adj hozzá egy autót a + Autó gombbal")
        self.meta_lbl.setTextFormat(Qt.PlainText)
        self.meta_lbl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 11px; color: #94a3b8;")
        col.addWidget(self.name_lbl)
        col.addWidget(self.meta_lbl)
        hl.addLayout(col, 1)

        self.arrow_btn = QPushButton()
        self.arrow_btn.setCursor(Qt.PointingHandCursor)
        self.arrow_btn.setFixedSize(30, 30)
        self.arrow_btn.setToolTip("Autó váltása vagy törlése")
        self.arrow_btn.setIcon(QIcon(svg_pixmap("chevron", 15, COLORS["amber"])))
        self.arrow_btn.setIconSize(QSize(15, 15))
        self.arrow_btn.setStyleSheet(
            "QPushButton { background-color: #171b22; border: 1px solid #2a3140; border-radius: 8px; }"
            "QPushButton:hover { background-color: rgba(245, 158, 11, 0.16); border-color: #f59e0b; }"
        )
        self.arrow_btn.clicked.connect(self.clicked.emit)
        hl.addWidget(self.arrow_btn, 0, Qt.AlignVCenter)

    def set_vehicle_info(self, name: str, meta: str) -> None:
        self.name_lbl.setText(name)
        self.meta_lbl.setText(meta)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class VehicleDropdownPopup(QWidget):
    """Ablakon belüli sötét lenyíló járműlista a fejléc nyílhoz: 1 kattintásos váltás, szerkesztés és törlés."""

    vehicleSelected = Signal(str)
    vehicleEditRequested = Signal(str)
    vehicleDeleteRequested = Signal(str)
    addVehicleRequested = Signal()

    def __init__(self, emblem_provider, parent: QWidget):
        super().__init__(parent)
        self._emblem_provider = emblem_provider
        self._anchor: Optional[QWidget] = None
        self.hide()

        self.panel = QFrame(self)
        self.panel.setObjectName("vehDropdown")
        self.panel.setStyleSheet(
            "#vehDropdown { background-color: #171b22; border: 1.5px solid #3a4356; border-radius: 14px; }"
        )
        self.root_lay = QVBoxLayout(self.panel)
        self.root_lay.setContentsMargins(10, 10, 10, 10)
        self.root_lay.setSpacing(6)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 55))
        p.end()

    def mousePressEvent(self, event) -> None:
        if not self.panel.geometry().contains(event.position().toPoint()):
            self.hide()
        else:
            super().mousePressEvent(event)

    def sync_geometry(self) -> None:
        if self.parentWidget():
            self.setGeometry(self.parentWidget().rect())
            if self.isVisible() and self._anchor is not None:
                self._position_panel()

    def _position_panel(self) -> None:
        if not self._anchor or not self.parentWidget():
            return
        parent = self.parentWidget()
        top_left = self._anchor.mapTo(parent, QPoint(0, self._anchor.height() + 6))
        width = max(380, self._anchor.width())
        self.panel.setFixedWidth(width)
        self.panel.adjustSize()
        h = self.panel.sizeHint().height()
        x = max(12, min(top_left.x(), parent.width() - width - 12))
        y = max(12, min(top_left.y(), parent.height() - h - 12))
        self.panel.setGeometry(x, y, width, h)

    def populate_and_show(
        self,
        vehicles: List[Dict[str, Any]],
        active_id: Optional[str],
        anchor: QWidget,
    ) -> None:
        self._anchor = anchor
        clear_layout(self.root_lay)

        hdr = QHBoxLayout()
        hdr.setContentsMargins(4, 0, 4, 2)
        hl = QLabel(f"JÁRMŰVEK ({len(vehicles)})")
        hl.setStyleSheet("font-size: 10.5px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        hint = QLabel("Váltás / Szerkesztés / Törlés")
        hint.setStyleSheet("font-size: 10.5px; color: #64748b;")
        hdr.addWidget(hl)
        hdr.addStretch(1)
        hdr.addWidget(hint)
        self.root_lay.addLayout(hdr)

        if not vehicles:
            emp = QLabel("Még nincs felvett autó.")
            emp.setAlignment(Qt.AlignCenter)
            emp.setStyleSheet("font-size: 12px; color: #94a3b8; padding: 14px 8px;")
            self.root_lay.addWidget(emp)
        else:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setStyleSheet("background: transparent;")

            body = QWidget()
            body.setStyleSheet("background: transparent;")
            bl = QVBoxLayout(body)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(6)

            for v in vehicles:
                is_active = v["id"] == active_id
                row = ClickableCard()
                row.setObjectName("dropVehRow")
                if is_active:
                    row.setStyleSheet(
                        "#dropVehRow { background-color: rgba(245, 158, 11, 0.12); "
                        "border: 1px solid rgba(245, 158, 11, 0.65); border-radius: 10px; }"
                    )
                else:
                    row.setStyleSheet(
                        "#dropVehRow { background-color: #0d1016; border: 1px solid #2a3140; border-radius: 10px; }"
                        "#dropVehRow:hover { border-color: #64748b; background-color: #131720; }"
                    )
                row.clicked.connect(lambda vid=v["id"]: (self.hide(), self.vehicleSelected.emit(vid)))

                rl = QHBoxLayout(row)
                rl.setContentsMargins(8, 7, 8, 7)
                rl.setSpacing(8)

                emb = EmblemWidget(diameter=30, clickable=False)
                emb.set_emblem_pixmap(self._emblem_provider(v))
                rl.addWidget(emb, 0, Qt.AlignVCenter)

                info = QVBoxLayout()
                info.setSpacing(1)
                t_row = QHBoxLayout()
                t_row.setSpacing(5)
                if is_active:
                    t_row.addWidget(make_badge("AKTÍV", "amber", font_px=9))
                nl = QLabel(v["name"])
                nl.setTextFormat(Qt.PlainText)
                nl.setStyleSheet("font-size: 13px; font-weight: 700; color: #f1f5f9;")
                t_row.addWidget(nl, 1)
                info.addLayout(t_row)

                ml = QLabel(f"{v.get('engine') or '—'} | {v.get('plate') or '—'} | {fmt_num(v.get('km', 0))} km")
                ml.setTextFormat(Qt.PlainText)
                ml.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 10.5px; color: #94a3b8;")
                info.addWidget(ml)
                rl.addLayout(info, 1)

                edit_btn = QPushButton()
                edit_btn.setCursor(Qt.PointingHandCursor)
                edit_btn.setFixedSize(28, 28)
                edit_btn.setToolTip("Autó szerkesztése")
                edit_btn.setIcon(QIcon(svg_pixmap("edit", 14, COLORS["amber_text"])))
                edit_btn.setIconSize(QSize(14, 14))
                edit_btn.setStyleSheet(
                    "QPushButton { background-color: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 7px; }"
                    "QPushButton:hover { background-color: rgba(245, 158, 11, 0.25); }"
                )
                edit_btn.clicked.connect(lambda checked=False, vid=v["id"]: (self.hide(), self.vehicleEditRequested.emit(vid)))
                rl.addWidget(edit_btn, 0, Qt.AlignVCenter)

                del_btn = QPushButton()
                del_btn.setCursor(Qt.PointingHandCursor)
                del_btn.setFixedSize(28, 28)
                del_btn.setToolTip("Autó törlése")
                del_btn.setIcon(QIcon(svg_pixmap("trash", 14, COLORS["red_text"])))
                del_btn.setIconSize(QSize(14, 14))
                del_btn.setStyleSheet(
                    "QPushButton { background-color: rgba(239, 68, 68, 0.14); border: 1px solid rgba(239, 68, 68, 0.45); border-radius: 7px; }"
                    "QPushButton:hover { background-color: rgba(239, 68, 68, 0.32); }"
                )
                del_btn.clicked.connect(lambda checked=False, vid=v["id"]: (self.hide(), self.vehicleDeleteRequested.emit(vid)))
                rl.addWidget(del_btn, 0, Qt.AlignVCenter)

                bl.addWidget(row)

            scroll.setWidget(body)
            scroll.setFixedHeight(min(300, len(vehicles) * 58 + 4))
            self.root_lay.addWidget(scroll)

        add_btn = make_button("+ Új autó felvétele", variant="amber", small=True)
        add_btn.clicked.connect(lambda: (self.hide(), self.addVehicleRequested.emit()))
        self.root_lay.addWidget(add_btn)

        if self.parentWidget():
            self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self._position_panel()


class ChevronComboBox(QComboBox):
    def __init__(self, mono: bool = False, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        fam = mono_family() if mono else sans_family()
        self.setStyleSheet(
            f"QComboBox {{ background-color: #0d1016; border: 1px solid #2a3140; border-radius: 10px; "
            f"padding: 8px 28px 8px 11px; color: #f1f5f9; font-family: '{fam}'; font-size: 13px; }}"
            f"QComboBox:focus {{ border-color: #f59e0b; }}"
            f"QComboBox::drop-down {{ border: none; width: 24px; }}"
            f"QComboBox::down-arrow {{ image: none; width: 0px; height: 0px; }}"
            f"QComboBox QAbstractItemView {{ background-color: #171b22; border: 1px solid #2a3140; "
            f"color: #f1f5f9; selection-background-color: #1d222b; selection-color: #f59e0b; padding: 4px; outline: 0px; }}"
        )

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pm = svg_pixmap("chevron", 13, COLORS["muted"], dpr=self.devicePixelRatioF() or 2.0)
        p.drawPixmap(QPointF(self.width() - 21, (self.height() - 13) / 2.0), pm)
        p.end()


class StyledDateEdit(QDateEdit):
    def __init__(self, mono: bool = False, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setCalendarPopup(True)
        self.setDisplayFormat("yyyy-MM-dd")
        self.setDate(QDate.currentDate())
        fam = mono_family() if mono else sans_family()
        self.setStyleSheet(
            f"QDateEdit {{ background-color: #0d1016; border: 1px solid #2a3140; border-radius: 10px; "
            f"padding: 8px 26px 8px 11px; color: #f1f5f9; font-family: '{fam}'; font-size: 13px; }}"
            f"QDateEdit:focus {{ border-color: #f59e0b; }}"
            f"QDateEdit::drop-down {{ border: none; width: 26px; }}"
            f"QDateEdit::down-arrow {{ image: none; width: 0px; height: 0px; }}"
        )

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pm = svg_pixmap("calendar", 13, COLORS["muted"], dpr=self.devicePixelRatioF() or 2.0)
        p.drawPixmap(QPointF(self.width() - 22, (self.height() - 13) / 2.0), pm)
        p.end()


class CheckPill(QPushButton):
    def __init__(self, label: str, checked: bool = False, right_aligned_box: bool = False, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._label = label
        self._right_box = right_aligned_box
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.toggled.connect(lambda _: self.update())

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        checked = self.isChecked()

        p.setBrush(QColor(COLORS["input_bg"]))
        p.setPen(QPen(QColor(COLORS["green"] if checked else COLORS["border"]), 1.1))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 10, 10)

        box_sz = 15
        by = (self.height() - box_sz) / 2.0
        bx = (self.width() - box_sz - 11) if self._right_box else 10

        if checked:
            p.setBrush(QColor(COLORS["green"]))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(bx, by, box_sz, box_sz), 4, 4)
            f_chk = QFont(sans_family())
            f_chk.setPixelSize(11)
            f_chk.setWeight(QFont.Bold)
            p.setFont(f_chk)
            p.setPen(QColor("#052e1e"))
            p.drawText(QRectF(bx, by - 0.5, box_sz, box_sz), Qt.AlignCenter, "✓")
        else:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(COLORS["muted"]), 1.2))
            p.drawRoundedRect(QRectF(bx, by, box_sz, box_sz), 4, 4)

        f_txt = QFont(sans_family())
        f_txt.setPixelSize(12)
        p.setFont(f_txt)
        p.setPen(QColor(COLORS["text"]))
        if self._right_box:
            p.drawText(QRectF(11, 0, self.width() - box_sz - 28, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self._label)
        else:
            p.drawText(QRectF(bx + box_sz + 8, 0, self.width() - bx - box_sz - 14, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self._label)
        p.end()


class RoundedProgressBar(QWidget):
    def __init__(self, pct: int = 0, color: str = "#10b981", height: int = 8, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._pct = max(0, min(100, pct))
        self._color = QColor(color)
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        r = h / 2.0
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(COLORS["input_bg"]))
        p.drawRoundedRect(QRectF(0, 0, w, h), r, r)
        if self._pct > 0:
            fw = max(h, w * (self._pct / 100.0))
            p.setBrush(self._color)
            p.drawRoundedRect(QRectF(0, 0, min(w, fw), h), r, r)
        p.end()


class CenterModalOverlay(QWidget):
    """Középre igazított, sötét asztali modális ablak."""

    closed = Signal()

    def __init__(self, parent: QWidget, max_width: int = 500, max_height_ratio: float = 0.88):
        super().__init__(parent)
        self._max_w = max_width
        self._ratio = max_height_ratio
        self.hide()

        self.sheet = QFrame(self)
        self.sheet.setObjectName("modalBox")
        self.sheet.setStyleSheet(
            "#modalBox { background-color: #171b22; border: 1.5px solid #2a3140; border-radius: 20px; }"
        )
        self.sheet_layout = QVBoxLayout(self.sheet)
        self.sheet_layout.setContentsMargins(0, 0, 0, 0)
        self.sheet_layout.setSpacing(0)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 185))
        p.end()

    def mousePressEvent(self, event) -> None:
        if not self.sheet.geometry().contains(event.position().toPoint()):
            self.close_sheet()
        else:
            super().mousePressEvent(event)

    def _compute_desired_height(self, width: int) -> int:
        total = 0
        for i in range(self.sheet_layout.count()):
            w = self.sheet_layout.itemAt(i).widget()
            if w is None:
                continue
            if isinstance(w, QScrollArea) and w.widget() is not None:
                inner = w.widget()
                inner.setFixedWidth(max(120, width - 10))
                inner.adjustSize()
                if inner.layout():
                    inner.layout().activate()
                total += inner.sizeHint().height() + 10
                inner.setMinimumWidth(0)
                inner.setMaximumWidth(16777215)
            else:
                if w.layout():
                    w.layout().activate()
                total += w.sizeHint().height()
        return total + 6

    def _layout_sheet(self) -> QRect:
        pw, ph = self.width(), self.height()
        w = min(self._max_w, max(320, pw - 48))
        max_h = max(240, int(ph * self._ratio))
        self.sheet.setFixedWidth(w)
        sh = min(max_h, max(180, self._compute_desired_height(w)))
        return QRect((pw - w) // 2, (ph - sh) // 2, w, sh)

    def sync_geometry(self) -> None:
        if self.parentWidget():
            self.setGeometry(self.parentWidget().rect())
            if self.isVisible():
                self.sheet.setGeometry(self._layout_sheet())

    def open_sheet(self) -> None:
        if self.parentWidget():
            self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.sheet.setGeometry(self._layout_sheet())

    def close_sheet(self) -> None:
        self.hide()
        self.closed.emit()


class ToastNotification(QLabel):
    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAlignment(Qt.AlignCenter)
        self.setTextFormat(Qt.PlainText)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, msg: str, kind: str = "ok") -> None:
        if kind == "warn":
            bg, fg = COLORS["amber"], "#1c1202"
        elif kind == "err":
            bg, fg = COLORS["red"], "#ffffff"
        else:
            bg, fg = COLORS["green"], "#052e1e"

        self.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border-radius: 10px; "
            f"padding: 9px 16px; font-family: '{sans_family()}'; font-size: 12.5px; font-weight: 800;"
        )
        max_w = max(240, int(self.parentWidget().width() * 0.72)) if self.parentWidget() else 460
        f = QFont(sans_family())
        f.setPixelSize(13)
        f.setWeight(QFont.ExtraBold)
        single_w = QFontMetrics(f).horizontalAdvance(msg) + 38
        if single_w <= max_w:
            self.setWordWrap(False)
            self.setMaximumWidth(max_w)
            self.setText(msg)
            self.adjustSize()
            self.resize(single_w, self.sizeHint().height())
        else:
            self.setWordWrap(True)
            self.setMaximumWidth(max_w)
            self.setText(msg)
            self.setFixedWidth(max_w)
            self.adjustSize()
            self.setMinimumWidth(0)
            self.setMaximumWidth(max_w)
        self.reposition()
        self.raise_()
        self.show()
        self._timer.start(2800)

    def reposition(self) -> None:
        if self.parentWidget():
            pw = self.parentWidget().width()
            ph = self.parentWidget().height()
            x = max(16, pw - self.width() - 24)
            y = max(16, ph - self.height() - 24)
            self.move(x, y)


# ==============================================================================
# FŐ ASZTALI ALKALMAZÁS ABLAK
# ==============================================================================

class SzervizcheckApp(QMainWindow):
    def __init__(self, data_file: str = DATA_FILE):
        super().__init__()
        self.data_file = data_file
        self.sync_file = get_default_sync_file(data_file)
        self.db: Dict[str, Any] = create_empty_db()
        self.sync_cfg: Dict[str, Any] = {"token": "", "gistId": "", "lastSyncedAt": 0, "lastGistVersion": "", "localDirty": False}
        self._sync_state: str = "idle"  # idle | ok | busy | err
        self._sync_worker: Optional[CloudSyncWorker] = None
        self._pending_push: bool = False
        self._last_auto_sync: float = 0.0
        self._api_base: str = "https://api.github.com"
        self._push_timer = QTimer(self)
        self._push_timer.setSingleShot(True)
        self._push_timer.timeout.connect(lambda: self.cloud_push(silent=True))
        self._auto_sync_timer = QTimer(self)
        self._auto_sync_timer.setInterval(15000)
        self._auto_sync_timer.timeout.connect(self._trigger_auto_sync)
        self.ui: Dict[str, Any] = {
            "tab": "home",
            "dbSearch": "",
            "dbYear": "all",
            "dbCat": "all",
            "costYear": str(today_date().year),
            "motEditing": False,
        }
        self._car_modal_emblem: str = ""
        self._oil_km_edited: bool = False
        self._default_emblem_pm: Optional[QPixmap] = None
        self._tray: Optional[QSystemTrayIcon] = None

        icon_png = find_app_icon_png()
        if icon_png:
            pm = QPixmap(icon_png)
            if not pm.isNull():
                self._default_emblem_pm = pm

        self._app_icon = load_app_icon()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(self._app_icon)
        self._init_tray()
        self._apply_global_stylesheet()
        self._build_ui()
        self._build_modals()

        self.veh_dropdown = VehicleDropdownPopup(self.get_emblem_pixmap_for, self.root_widget)
        self.veh_dropdown.vehicleSelected.connect(self._activate_vehicle)
        self.veh_dropdown.vehicleEditRequested.connect(self.open_car_modal)
        self.veh_dropdown.vehicleDeleteRequested.connect(self.delete_vehicle)
        self.veh_dropdown.addVehicleRequested.connect(lambda: self.open_car_modal(None))

        self.toast = ToastNotification(self.root_widget)

        self.load_sync_cfg()
        self.load_db()
        self.switch_tab("home")
        self._configure_initial_size()
        set_windows_app_id_and_dark_bar(self)
        if self.is_sync_configured():
            QTimer.singleShot(450, lambda: self.cloud_sync_now(silent=True))
        self._auto_sync_timer.start()

    def _init_tray(self) -> None:
        try:
            if QSystemTrayIcon.isSystemTrayAvailable():
                self._tray = QSystemTrayIcon(self._app_icon, self)
                self._tray.setToolTip(APP_NAME)
                self._tray.show()
        except Exception:
            self._tray = None

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.ActivationChange and self.isActiveWindow():
            self._trigger_auto_sync()

    def closeEvent(self, event) -> None:
        self._push_timer.stop()
        self._auto_sync_timer.stop()
        if self._sync_worker and self._sync_worker.isRunning():
            self._sync_worker.wait(1500)
        if self._tray:
            self._tray.hide()
        super().closeEvent(event)

    def _configure_initial_size(self) -> None:
        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            w = min(1180, avail.width() - 60)
            h = min(780, avail.height() - 60)
            self.resize(w, h)
            self.move(avail.x() + (avail.width() - w) // 2, avail.y() + (avail.height() - h) // 2)
        else:
            self.resize(1180, 780)
        self.setMinimumSize(840, 580)

    def _apply_global_stylesheet(self) -> None:
        sf = sans_family()
        mf = mono_family()
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: transparent;
                color: #f1f5f9;
                font-family: '{sf}';
            }}
            #rootDesktop {{
                background-color: #0f1115;
            }}
            #leftSidebar {{
                background-color: #13171f;
                border-right: 1px solid #2a3140;
            }}
            #appHeader {{
                background-color: #171b22;
                border-bottom: 1px solid #2a3140;
            }}
            #pagesStack {{
                background-color: #0f1115;
            }}
            QScrollArea {{
                border: none;
                background-color: transparent;
            }}
            QScrollArea > QWidget > QWidget {{
                background-color: transparent;
            }}
            QScrollBar:vertical {{
                background: #0f1115;
                width: 7px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background: #2a3140;
                min-height: 28px;
                border-radius: 3px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: #475569;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: none;
                height: 0px;
            }}
            QLineEdit {{
                background-color: #0d1016;
                border: 1px solid #2a3140;
                border-radius: 10px;
                padding: 8px 11px;
                color: #f1f5f9;
                font-size: 13px;
                selection-background-color: #f59e0b;
                selection-color: #111318;
            }}
            QLineEdit:focus {{
                border: 1px solid #f59e0b;
            }}
            QLineEdit[mono="true"] {{
                font-family: '{mf}';
            }}
            QCalendarWidget QWidget {{
                background-color: #171b22;
                color: #f1f5f9;
            }}
            QCalendarWidget QToolButton {{
                color: #f1f5f9;
                background-color: #1d222b;
                border-radius: 6px;
                padding: 4px 8px;
                font-weight: 700;
            }}
            QCalendarWidget QToolButton:hover {{
                background-color: #2a3140;
                color: #f59e0b;
            }}
            QCalendarWidget QAbstractItemView:enabled {{
                background-color: #171b22;
                color: #f1f5f9;
                selection-background-color: #f59e0b;
                selection-color: #111318;
            }}
            QCalendarWidget QAbstractItemView:disabled {{
                color: #475569;
            }}
            QMenu {{
                background-color: #171b22;
                border: 1px solid #2a3140;
                border-radius: 10px;
                padding: 4px;
                color: #f1f5f9;
            }}
            QMenu::item {{
                padding: 7px 14px;
                border-radius: 6px;
                font-size: 12px;
            }}
            QMenu::item:selected {{
                background-color: #1d222b;
                color: #f59e0b;
            }}
            QPushButton[linkDel="true"] {{
                background: transparent;
                border: none;
                color: #fca5a5;
                font-size: 11.5px;
                font-weight: 700;
                padding: 2px 6px;
            }}
            QPushButton[linkDel="true"]:hover {{
                color: #ef4444;
            }}
            QPushButton[linkEdit="true"] {{
                background: transparent;
                border: none;
                color: #fcd34d;
                font-size: 11.5px;
                font-weight: 700;
                padding: 2px 6px;
            }}
            QPushButton[linkEdit="true"]:hover {{
                color: #f59e0b;
            }}
        """)

    # --------------------------------------------------------------------------
    # ASZTALI TELJES ABLAKOS UI FELÉPÍTÉS
    # --------------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.root_widget = QWidget()
        self.root_widget.setObjectName("rootDesktop")
        self.root_widget.installEventFilter(self)
        self.setCentralWidget(self.root_widget)

        root_lay = QHBoxLayout(self.root_widget)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        # BAL OLDALI NAVIGÁCIÓS OLDALSÁV
        root_lay.addWidget(self._build_sidebar())

        # JOBB OLDALI FŐ TARTALOM OSZLOP (FEJLÉC + 7 TELJES ABLAKOS NÉZET)
        right_col = QWidget()
        rc_lay = QVBoxLayout(right_col)
        rc_lay.setContentsMargins(0, 0, 0, 0)
        rc_lay.setSpacing(0)

        rc_lay.addWidget(self._build_header())

        self.pages = QStackedWidget()
        self.pages.setObjectName("pagesStack")
        self._tab_order = ["home", "oil", "other", "db", "costs", "garage", "settings"]
        self.pages.addWidget(self._wrap_scroll(self._build_home_view()))
        self.pages.addWidget(self._wrap_scroll(self._build_oil_view()))
        self.pages.addWidget(self._wrap_scroll(self._build_other_view()))
        self.pages.addWidget(self._wrap_scroll(self._build_db_view()))
        self.pages.addWidget(self._wrap_scroll(self._build_costs_view()))
        self.pages.addWidget(self._wrap_scroll(self._build_garage_view()))
        self.pages.addWidget(self._wrap_scroll(self._build_settings_view()))
        rc_lay.addWidget(self.pages, 1)

        root_lay.addWidget(right_col, 1)

    def _wrap_scroll(self, content: QWidget) -> QScrollArea:
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sa.setFrameShape(QFrame.NoFrame)
        sa.setWidget(content)
        return sa

    def _build_sidebar(self) -> QWidget:
        side = QFrame()
        side.setObjectName("leftSidebar")
        side.setFixedWidth(220)
        vl = QVBoxLayout(side)
        vl.setContentsMargins(14, 16, 14, 14)
        vl.setSpacing(6)

        # Logó + márkanév blokk
        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(4, 2, 4, 8)
        brand_row.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setFixedSize(36, 36)
        if self._default_emblem_pm:
            logo_lbl.setPixmap(self._default_emblem_pm.scaled(36, 36, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            logo_lbl.setPixmap(svg_pixmap("other", 28, COLORS["amber"]))
        brand_row.addWidget(logo_lbl)

        btxt = QVBoxLayout()
        btxt.setSpacing(0)
        bn = QLabel("SZERVIZCHECK")
        bn.setStyleSheet("font-size: 13px; font-weight: 900; letter-spacing: 1.4px; color: #f59e0b;")
        bs = QLabel(f"Asztali v{APP_VERSION}")
        bs.setStyleSheet("font-size: 10.5px; color: #64748b;")
        btxt.addWidget(bn)
        btxt.addWidget(bs)
        brand_row.addLayout(btxt, 1)
        vl.addLayout(brand_row)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #2a3140;")
        vl.addWidget(sep)
        vl.addSpacing(6)

        self.nav_buttons: Dict[str, SidebarNavButton] = {}
        tabs = [
            ("home", "home", "Kezdő"),
            ("oil", "oil", "Olajcsere"),
            ("other", "other", "Egyéb (1 év)"),
            ("db", "db", "Adatbázis"),
            ("costs", "costs", "Költségek"),
            ("garage", "garage", "Garázs"),
            ("settings", "settings", "Beállítások"),
        ]
        for tid, icon_key, label in tabs:
            btn = SidebarNavButton(tid, icon_key, label)
            btn.clicked.connect(lambda checked=False, t=tid: self.switch_tab(t))
            self.nav_buttons[tid] = btn
            vl.addWidget(btn)

        vl.addStretch(1)

        sep2 = QFrame()
        sep2.setFixedHeight(1)
        sep2.setStyleSheet("background-color: #2a3140;")
        vl.addWidget(sep2)
        vl.addSpacing(4)

        self.sidebar_stats = QLabel("0 jármű • 0 bejegyzés")
        self.sidebar_stats.setAlignment(Qt.AlignCenter)
        self.sidebar_stats.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 10.5px; color: #64748b;")
        vl.addWidget(self.sidebar_stats)
        return side

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("appHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(24, 12, 24, 12)
        hl.setSpacing(14)

        # Kattintható kör embléma
        self.header_emblem = EmblemWidget(diameter=44, clickable=True)
        self.header_emblem.clicked.connect(self._on_header_emblem_clicked)
        hl.addWidget(self.header_emblem, 0, Qt.AlignVCenter)

        # Interaktív autóválasztó (név + meta + kattintható nyíl gomb)
        self.veh_switcher = VehicleSwitcherButton()
        self.veh_switcher.clicked.connect(self._open_vehicle_dropdown)
        hl.addWidget(self.veh_switcher, 1)

        hl.addStretch(1)

        # Jobb oldali műveletek: Felhő szinkron állapot + gyors autó törlés + "+ Autó"
        self.header_sync_btn = QPushButton(" Szinkron")
        self.header_sync_btn.setCursor(Qt.PointingHandCursor)
        self.header_sync_btn.setFixedHeight(36)
        self.header_sync_btn.setToolTip("GitHub felhő szinkron (PC ↔ Mobil)")
        self.header_sync_btn.setIconSize(QSize(10, 10))
        self.header_sync_btn.setStyleSheet(
            "QPushButton { background-color: #1d222b; color: #cbd5e1; "
            "border: 1px solid #2a3140; border-radius: 10px; "
            "padding: 6px 12px; font-size: 12px; font-weight: 700; }"
            "QPushButton:hover { border-color: #f59e0b; color: #f1f5f9; }"
        )
        self.header_sync_btn.clicked.connect(self._on_header_sync_clicked)
        hl.addWidget(self.header_sync_btn, 0, Qt.AlignVCenter)

        self.header_del_btn = QPushButton()
        self.header_del_btn.setCursor(Qt.PointingHandCursor)
        self.header_del_btn.setFixedHeight(36)
        self.header_del_btn.setToolTip("Aktív autó törlése")
        self.header_del_btn.setIcon(QIcon(svg_pixmap("trash", 15, COLORS["red_text"])))
        self.header_del_btn.setIconSize(QSize(15, 15))
        self.header_del_btn.setText(" Törlés")
        self.header_del_btn.setStyleSheet(
            "QPushButton { background-color: rgba(239, 68, 68, 0.12); color: #fca5a5; "
            "border: 1px solid rgba(239, 68, 68, 0.40); border-radius: 10px; "
            "padding: 6px 12px; font-size: 12px; font-weight: 700; }"
            "QPushButton:hover { background-color: rgba(239, 68, 68, 0.25); }"
        )
        self.header_del_btn.clicked.connect(self._delete_active_vehicle)
        self.header_del_btn.hide()
        hl.addWidget(self.header_del_btn, 0, Qt.AlignVCenter)

        add_car_btn = make_button("+ Autó", variant="alfa")
        add_car_btn.setFixedHeight(36)
        add_car_btn.clicked.connect(lambda: self.open_car_modal(None))
        hl.addWidget(add_car_btn, 0, Qt.AlignVCenter)

        return header

    def _open_vehicle_dropdown(self) -> None:
        if self.veh_dropdown.isVisible():
            self.veh_dropdown.hide()
            return
        self.veh_dropdown.populate_and_show(
            self.db.get("vehicles", []),
            self.db.get("activeVehicleId"),
            self.veh_switcher,
        )

    def _delete_active_vehicle(self) -> None:
        v = self.get_active_vehicle()
        if v:
            self.delete_vehicle(v["id"])

    # --------------------------------------------------------------------------
    # 1. NÉZET: KEZDŐ (2x2 ASZTALI DASHBOARD)
    # --------------------------------------------------------------------------

    def _build_home_view(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(16)

        self.home_alert_frame = QFrame()
        self.home_alert_frame.setObjectName("homeAlert")
        al = QHBoxLayout(self.home_alert_frame)
        al.setContentsMargins(14, 11, 14, 11)
        self.home_alert_lbl = QLabel("")
        self.home_alert_lbl.setTextFormat(Qt.PlainText)
        self.home_alert_lbl.setWordWrap(True)
        self.home_alert_lbl.setStyleSheet("font-size: 13px; font-weight: 700;")
        al.addWidget(self.home_alert_lbl)
        self.home_alert_frame.hide()
        lay.addWidget(self.home_alert_frame)

        # Üres induló üdvözlő kártya középen
        self.home_empty_wrap = QWidget()
        he_lay = QHBoxLayout(self.home_empty_wrap)
        he_lay.setContentsMargins(0, 36, 0, 0)
        empty_card = make_card(radius=20)
        empty_card.setMaximumWidth(520)
        ec_lay = QVBoxLayout(empty_card)
        ec_lay.setContentsMargins(28, 32, 28, 32)
        ec_lay.setSpacing(14)

        e_ico = QLabel()
        e_ico.setAlignment(Qt.AlignCenter)
        if self._default_emblem_pm:
            e_ico.setPixmap(self._default_emblem_pm.scaled(72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        ec_lay.addWidget(e_ico)

        et = QLabel("Üdv a Szervizcheck-ben!")
        et.setAlignment(Qt.AlignCenter)
        et.setStyleSheet("font-size: 20px; font-weight: 800; color: #f1f5f9;")
        es = QLabel(
            "Még nincs rögzített járműved. Add hozzá a saját autódat a + Autó gombbal — "
            "a bal felső kör emblémára kattintva bármikor saját márkalogót is importálhatsz."
        )
        es.setAlignment(Qt.AlignCenter)
        es.setWordWrap(True)
        es.setStyleSheet("font-size: 13px; color: #94a3b8; line-height: 1.5;")
        eb = make_button("+ Első autó felvétele", variant="amber")
        eb.clicked.connect(lambda: self.open_car_modal(None))
        ec_lay.addWidget(et)
        ec_lay.addWidget(es)
        ec_lay.addWidget(eb)
        he_lay.addStretch(1)
        he_lay.addWidget(empty_card)
        he_lay.addStretch(1)
        self.home_empty_wrap.hide()
        lay.addWidget(self.home_empty_wrap)

        # 2x2 Dashboard rács
        self.home_cards_wrap = QWidget()
        grid = QGridLayout(self.home_cards_wrap)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(16)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.card_oil = make_card()
        self.card_oil_lay = QVBoxLayout(self.card_oil)
        self.card_oil_lay.setContentsMargins(18, 16, 18, 16)
        self.card_oil_lay.setSpacing(10)
        grid.addWidget(self.card_oil, 0, 0)

        self.card_mot = make_card()
        self.card_mot_lay = QVBoxLayout(self.card_mot)
        self.card_mot_lay.setContentsMargins(18, 16, 18, 16)
        self.card_mot_lay.setSpacing(10)
        grid.addWidget(self.card_mot, 0, 1)

        self.card_timing = make_card()
        self.card_timing_lay = QVBoxLayout(self.card_timing)
        self.card_timing_lay.setContentsMargins(18, 16, 18, 16)
        self.card_timing_lay.setSpacing(10)
        grid.addWidget(self.card_timing, 1, 0)

        odo_card = make_card()
        ol = QVBoxLayout(odo_card)
        ol.setContentsMargins(18, 16, 18, 16)
        ol.setSpacing(10)

        oh = QHBoxLayout()
        ot = QLabel("GYORS KM-ÓRA FRISSÍTÉS")
        ot.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        self.odo_current_lbl = QLabel("0 km")
        self.odo_current_lbl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 13px; font-weight: 700; color: #94a3b8;")
        oh.addWidget(ot)
        oh.addStretch(1)
        oh.addWidget(self.odo_current_lbl)
        ol.addLayout(oh)

        in_row = QHBoxLayout()
        in_row.setSpacing(8)
        self.odo_input = QLineEdit()
        self.odo_input.setProperty("mono", "true")
        self.odo_input.setValidator(QIntValidator(0, 99999999))
        self.odo_input.setPlaceholderText("Új km-óra állás")
        self.odo_input.returnPressed.connect(self._on_odo_save)
        odo_btn = make_button("Frissít", variant="green")
        odo_btn.clicked.connect(self._on_odo_save)
        in_row.addWidget(self.odo_input, 1)
        in_row.addWidget(odo_btn)
        ol.addLayout(in_row)

        q_row = QHBoxLayout()
        q_row.setSpacing(8)
        for delta, lbl in ((500, "+500 km"), (1000, "+1 000 km"), (5000, "+5 000 km")):
            qb = make_button(lbl, variant="default", small=True, mono=True)
            qb.clicked.connect(lambda checked=False, d=delta: self._on_quick_add_km(d))
            q_row.addWidget(qb, 1)
        ol.addLayout(q_row)
        ol.addStretch(1)
        grid.addWidget(odo_card, 1, 1)

        lay.addWidget(self.home_cards_wrap)
        lay.addStretch(1)
        return page

    # --------------------------------------------------------------------------
    # 2. NÉZET: OLAJCSERE (2 OSZLOPOS ASZTALI SPLIT)
    # --------------------------------------------------------------------------

    def _build_oil_view(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(16)

        hdr = QHBoxLayout()
        ht = QVBoxLayout()
        ht.setSpacing(2)
        t = QLabel("Olajcsere napló")
        t.setStyleSheet("font-size: 20px; font-weight: 800; color: #f1f5f9;")
        self.oil_sub_interval = QLabel("10 000 km-es intervallum")
        self.oil_sub_interval.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        ht.addWidget(t)
        ht.addWidget(self.oil_sub_interval)
        hdr.addLayout(ht, 1)
        self.oil_badge_interval = make_badge("10 000 km", "amber", mono=True, font_px=11)
        hdr.addWidget(self.oil_badge_interval, 0, Qt.AlignVCenter)
        lay.addLayout(hdr)

        split = QHBoxLayout()
        split.setSpacing(18)

        # Bal: űrlap (fix 390px)
        form_card = make_card()
        form_card.setFixedWidth(390)
        fl = QVBoxLayout(form_card)
        fl.setContentsMargins(16, 16, 16, 16)
        fl.setSpacing(10)

        ft = QLabel("ÚJ OLAJCSERE RÖGZÍTÉSE")
        ft.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        fl.addWidget(ft)

        g1 = QGridLayout()
        g1.setSpacing(8)
        g1.setColumnStretch(0, 1)
        g1.setColumnStretch(1, 1)
        g1.addWidget(make_field_label("Dátum"), 0, 0)
        g1.addWidget(make_field_label("Km-óra"), 0, 1)
        self.oil_date = StyledDateEdit()
        self.oil_km = QLineEdit()
        self.oil_km.setProperty("mono", "true")
        self.oil_km.setValidator(QIntValidator(0, 99999999))
        self.oil_km.setPlaceholderText("pl. 210000")
        self.oil_km.textEdited.connect(lambda _: setattr(self, "_oil_km_edited", True))
        g1.addWidget(self.oil_date, 1, 0)
        g1.addWidget(self.oil_km, 1, 1)
        fl.addLayout(g1)

        g2 = QGridLayout()
        g2.setSpacing(8)
        g2.setColumnStretch(0, 1)
        g2.setColumnStretch(1, 1)
        g2.addWidget(make_field_label("Olaj típus / viszkozitás"), 0, 0)
        g2.addWidget(make_field_label("Olajszűrő"), 0, 1)
        self.oil_type = QLineEdit()
        self.oil_type.setPlaceholderText("pl. 5W-40")
        self.oil_filter = QLineEdit()
        self.oil_filter.setPlaceholderText("pl. Mann W719/30")
        g2.addWidget(self.oil_type, 1, 0)
        g2.addWidget(self.oil_filter, 1, 1)
        fl.addLayout(g2)

        fl.addWidget(make_field_label("További szűrők"))
        cg = QGridLayout()
        cg.setSpacing(6)
        cg.setColumnStretch(0, 1)
        cg.setColumnStretch(1, 1)
        self.chk_fuel = CheckPill("Üzemanyagszűrő")
        self.chk_air = CheckPill("Levegőszűrő")
        self.chk_cabin = CheckPill("Pollenszűrő")
        cg.addWidget(self.chk_fuel, 0, 0)
        cg.addWidget(self.chk_air, 0, 1)
        cg.addWidget(self.chk_cabin, 1, 0)
        fl.addLayout(cg)

        g3 = QGridLayout()
        g3.setSpacing(8)
        g3.setColumnStretch(0, 1)
        g3.setColumnStretch(1, 1)
        g3.addWidget(make_field_label("Költség (Ft)"), 0, 0)
        g3.addWidget(make_field_label("Megjegyzés"), 0, 1)
        self.oil_cost = QLineEdit("0")
        self.oil_cost.setProperty("mono", "true")
        self.oil_cost.setValidator(QIntValidator(0, 999999999))
        self.oil_note = QLineEdit()
        self.oil_note.setPlaceholderText("Opcionális")
        self.oil_note.returnPressed.connect(self.save_oil_entry)
        g3.addWidget(self.oil_cost, 1, 0)
        g3.addWidget(self.oil_note, 1, 1)
        fl.addLayout(g3)

        save_btn = make_button("+ Olajcsere mentése", variant="amber")
        save_btn.clicked.connect(self.save_oil_entry)
        fl.addWidget(save_btn)

        left_wrap = QVBoxLayout()
        left_wrap.setSpacing(0)
        left_wrap.addWidget(form_card)
        left_wrap.addStretch(1)
        split.addLayout(left_wrap, 0)

        # Jobb: előzmények
        right_wrap = QVBoxLayout()
        right_wrap.setSpacing(10)
        self.oil_list_layout = QVBoxLayout()
        self.oil_list_layout.setSpacing(10)
        right_wrap.addLayout(self.oil_list_layout)
        right_wrap.addStretch(1)
        split.addLayout(right_wrap, 1)

        lay.addLayout(split, 1)
        return page

    # --------------------------------------------------------------------------
    # 3. NÉZET: EGYÉB (2 OSZLOPOS SPLIT, 1 ÉVES SZŰRÉSSEL)
    # --------------------------------------------------------------------------

    def _build_other_view(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(16)

        t = QLabel("Egyéb javítások & feljegyzések")
        t.setStyleSheet("font-size: 20px; font-weight: 800; color: #f1f5f9;")
        s = QLabel("Fék, futómű, generátor, turbó, apróságok — az elmúlt 1 év bejegyzései")
        s.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        lay.addWidget(t)
        lay.addWidget(s)

        split = QHBoxLayout()
        split.setSpacing(18)

        form_card = make_card()
        form_card.setFixedWidth(390)
        fl = QVBoxLayout(form_card)
        fl.setContentsMargins(16, 16, 16, 16)
        fl.setSpacing(10)

        ft = QLabel("ÚJ BEJEGYZÉS RÖGZÍTÉSE")
        ft.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        fl.addWidget(ft)

        fl.addWidget(make_field_label("Megnevezés"))
        self.other_title = QLineEdit()
        self.other_title.setPlaceholderText("pl. Hátsó lengőkar szilentek")
        fl.addWidget(self.other_title)

        g1 = QGridLayout()
        g1.setSpacing(8)
        g1.setColumnStretch(0, 1)
        g1.setColumnStretch(1, 1)
        g1.addWidget(make_field_label("Dátum"), 0, 0)
        g1.addWidget(make_field_label("Km-óra (opcionális)"), 0, 1)
        self.other_date = StyledDateEdit()
        self.other_km = QLineEdit()
        self.other_km.setProperty("mono", "true")
        self.other_km.setValidator(QIntValidator(0, 99999999))
        self.other_km.setPlaceholderText("—")
        g1.addWidget(self.other_date, 1, 0)
        g1.addWidget(self.other_km, 1, 1)
        fl.addLayout(g1)

        g2 = QGridLayout()
        g2.setSpacing(8)
        g2.setColumnStretch(0, 1)
        g2.setColumnStretch(1, 1)
        g2.addWidget(make_field_label("Költség (Ft)"), 0, 0)
        g2.addWidget(make_field_label("Megjegyzés"), 0, 1)
        self.other_cost = QLineEdit("0")
        self.other_cost.setProperty("mono", "true")
        self.other_cost.setValidator(QIntValidator(0, 999999999))
        self.other_note = QLineEdit()
        self.other_note.setPlaceholderText("Opcionális")
        self.other_note.returnPressed.connect(self.save_other_entry)
        g2.addWidget(self.other_cost, 1, 0)
        g2.addWidget(self.other_note, 1, 1)
        fl.addLayout(g2)

        save_btn = make_button("+ Bejegyzés mentése", variant="green")
        save_btn.clicked.connect(self.save_other_entry)
        fl.addWidget(save_btn)

        left_wrap = QVBoxLayout()
        left_wrap.addWidget(form_card)
        left_wrap.addStretch(1)
        split.addLayout(left_wrap, 0)

        right_wrap = QVBoxLayout()
        right_wrap.setSpacing(10)
        self.other_list_layout = QVBoxLayout()
        self.other_list_layout.setSpacing(10)
        right_wrap.addLayout(self.other_list_layout)
        right_wrap.addStretch(1)
        split.addLayout(right_wrap, 1)

        lay.addLayout(split, 1)
        return page

    # --------------------------------------------------------------------------
    # 4. NÉZET: ADATBÁZIS (TELJES SZÉLESSÉG + 2 OSZLOPOS KÁRTYARÁCS)
    # --------------------------------------------------------------------------

    def _build_db_view(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(14)

        t = QLabel("Adatbázis")
        t.setStyleSheet("font-size: 20px; font-weight: 800; color: #f1f5f9;")
        s = QLabel("Teljes kereshető előzménylista (1 évnél régebbi tételekkel együtt)")
        s.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        lay.addWidget(t)
        lay.addWidget(s)

        filt = QHBoxLayout()
        filt.setSpacing(10)
        self.db_search_input = QLineEdit()
        self.db_search_input.setPlaceholderText("Keresés megnevezés, olaj, szűrő, megjegyzés alapján...")
        self.db_search_input.textChanged.connect(self._on_db_search_changed)

        self.db_year_combo = ChevronComboBox()
        self.db_year_combo.setMinimumWidth(140)
        self.db_year_combo.currentIndexChanged.connect(self._on_db_year_changed)

        self.db_cat_combo = ChevronComboBox()
        self.db_cat_combo.setMinimumWidth(160)
        for val, lbl in (("all", "Minden kategória"), ("oil", "Olajcsere"), ("timing", "Vezérléscsere"), ("other", "Egyéb javítás")):
            self.db_cat_combo.addItem(lbl, val)
        self.db_cat_combo.currentIndexChanged.connect(self._on_db_cat_changed)

        filt.addWidget(self.db_search_input, 2)
        filt.addWidget(self.db_year_combo, 0)
        filt.addWidget(self.db_cat_combo, 0)
        lay.addLayout(filt)

        sum_row = QHBoxLayout()
        sum_row.setContentsMargins(2, 0, 2, 0)
        self.db_sum_left = QLabel("0 találat")
        self.db_sum_left.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
        self.db_sum_right = QLabel("0 Ft")
        self.db_sum_right.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 13px; font-weight: 800; color: #f1f5f9;")
        sum_row.addWidget(self.db_sum_left)
        sum_row.addStretch(1)
        sum_row.addWidget(self.db_sum_right)
        lay.addLayout(sum_row)

        self.db_grid_layout = QGridLayout()
        self.db_grid_layout.setSpacing(12)
        self.db_grid_layout.setColumnStretch(0, 1)
        self.db_grid_layout.setColumnStretch(1, 1)
        lay.addLayout(self.db_grid_layout)
        lay.addStretch(1)
        return page

    # --------------------------------------------------------------------------
    # 5. NÉZET: KÖLTSÉG (3 OSZLOPOS KATEGÓRIA BONTÁS)
    # --------------------------------------------------------------------------

    def _build_costs_view(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(16)

        hdr = QHBoxLayout()
        ht = QVBoxLayout()
        ht.setSpacing(2)
        t = QLabel("Éves költségek")
        t.setStyleSheet("font-size: 20px; font-weight: 800; color: #f1f5f9;")
        s = QLabel("Kategória bontás és éves összesítő")
        s.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        ht.addWidget(t)
        ht.addWidget(s)
        hdr.addLayout(ht, 1)

        self.cost_year_combo = ChevronComboBox(mono=True)
        self.cost_year_combo.setMinimumWidth(130)
        self.cost_year_combo.currentIndexChanged.connect(self._on_cost_year_changed)
        hdr.addWidget(self.cost_year_combo, 0, Qt.AlignVCenter)
        lay.addLayout(hdr)

        self.cost_total_card = make_card()
        self.cost_total_lay = QVBoxLayout(self.cost_total_card)
        self.cost_total_lay.setContentsMargins(18, 16, 18, 16)
        self.cost_total_lay.setSpacing(4)
        lay.addWidget(self.cost_total_card)

        self.cost_cats_grid = QGridLayout()
        self.cost_cats_grid.setSpacing(14)
        self.cost_cats_grid.setColumnStretch(0, 1)
        self.cost_cats_grid.setColumnStretch(1, 1)
        self.cost_cats_grid.setColumnStretch(2, 1)
        lay.addLayout(self.cost_cats_grid)

        self.cost_archive_wrap = QVBoxLayout()
        self.cost_archive_wrap.setSpacing(10)
        lay.addLayout(self.cost_archive_wrap)
        lay.addStretch(1)
        return page

    # --------------------------------------------------------------------------
    # 6. NÉZET: GARÁZS (2 OSZLOPOS JÁRMŰRÁCS)
    # --------------------------------------------------------------------------

    def _build_garage_view(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(16)

        hdr = QHBoxLayout()
        ht = QVBoxLayout()
        ht.setSpacing(2)
        t = QLabel("Garázs")
        t.setStyleSheet("font-size: 20px; font-weight: 800; color: #f1f5f9;")
        s = QLabel("Járművek hozzáadása, szerkesztése, váltása és törlése")
        s.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        ht.addWidget(t)
        ht.addWidget(s)
        hdr.addLayout(ht, 1)

        add_btn = make_button("+ Új autó", variant="amber")
        add_btn.clicked.connect(lambda: self.open_car_modal(None))
        hdr.addWidget(add_btn, 0, Qt.AlignVCenter)
        lay.addLayout(hdr)

        self.garage_grid = QGridLayout()
        self.garage_grid.setSpacing(14)
        self.garage_grid.setColumnStretch(0, 1)
        self.garage_grid.setColumnStretch(1, 1)
        lay.addLayout(self.garage_grid)
        lay.addStretch(1)
        return page

    # --------------------------------------------------------------------------
    # 7. NÉZET: BEÁLLÍTÁSOK (2x2 ASZTALI RÁCS)
    # --------------------------------------------------------------------------

    def _build_settings_view(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(16)

        t = QLabel("Beállítások")
        t.setStyleSheet("font-size: 20px; font-weight: 800; color: #f1f5f9;")
        s = QLabel("GitHub felhő szinkron, értesítések, felső embléma, csereperiódusok és adatmentés")
        s.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        lay.addWidget(t)
        lay.addWidget(s)

        grid = QGridLayout()
        grid.setSpacing(16)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        # (0, 0..1) GitHub Felhő Szinkron (PC <-> Mobil) – teljes szélességű kártya
        sync_card = make_card()
        scl = QVBoxLayout(sync_card)
        scl.setContentsMargins(18, 16, 18, 16)
        scl.setSpacing(12)

        sh = QHBoxLayout()
        st_lbl = QLabel("GITHUB FELHŐ SZINKRON (PC ↔ MOBIL)")
        st_lbl.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        self.set_sync_badge = make_badge("Nincs beállítva", "muted")
        sh.addWidget(st_lbl)
        sh.addStretch(1)
        sh.addWidget(self.set_sync_badge)
        scl.addLayout(sh)

        sdesc = QLabel(
            "Kösd össze bármelyik PC-t és a GitHub Pages webes/mobilos verziót egy privát GitHub Gist segítségével. "
            "Másik gépen elég beilleszteni a párosítási kódot VAGY csak a GitHub tokent — a meglévő felhőt automatikusan megtalálja!"
        )
        sdesc.setWordWrap(True)
        sdesc.setStyleSheet("font-size: 12px; color: #94a3b8;")
        scl.addWidget(sdesc)

        sync_cols = QGridLayout()
        sync_cols.setSpacing(14)
        sync_cols.setColumnStretch(0, 1)
        sync_cols.setColumnStretch(1, 1)

        # Bal fél: 1 lépéses párosítási kód + másolás / leválasztás
        left_sync = QVBoxLayout()
        left_sync.setSpacing(8)
        left_sync.addWidget(make_field_label("1 lépéses párosítási kód (másik eszközről)"))
        pair_row = QHBoxLayout()
        pair_row.setSpacing(8)
        self.sync_pair_input = QLineEdit()
        self.sync_pair_input.setProperty("mono", "true")
        self.sync_pair_input.setEchoMode(QLineEdit.Password)
        self.sync_pair_input.setPlaceholderText("SZC1:...")
        self.sync_pair_input.returnPressed.connect(self.apply_pairing_code_from_ui)
        pair_btn = make_button("Összeköt", variant="amber", small=True)
        pair_btn.clicked.connect(self.apply_pairing_code_from_ui)
        pair_row.addWidget(self.sync_pair_input, 1)
        pair_row.addWidget(pair_btn)
        left_sync.addLayout(pair_row)

        pair_acts = QHBoxLayout()
        pair_acts.setSpacing(8)
        copy_pair_btn = make_button("Párosítási kód másolása", variant="default", small=True)
        copy_pair_btn.clicked.connect(self.copy_pairing_code)
        disc_btn = make_button("Szinkron leválasztása", variant="red", small=True)
        disc_btn.clicked.connect(self.disconnect_cloud_sync)
        pair_acts.addWidget(copy_pair_btn, 1)
        pair_acts.addWidget(disc_btn, 1)
        left_sync.addLayout(pair_acts)
        sync_cols.addLayout(left_sync, 0, 0)

        # Jobb fél: GitHub Token + Gist ID + csatlakozás / kézi szinkron
        right_sync = QVBoxLayout()
        right_sync.setSpacing(8)
        tg = QGridLayout()
        tg.setSpacing(8)
        tg.setColumnStretch(0, 1)
        tg.setColumnStretch(1, 1)
        tg.addWidget(make_field_label("GitHub Token (gist jog)"), 0, 0)
        tg.addWidget(make_field_label("Privát Gist ID (opcionális)"), 0, 1)
        self.sync_token_input = QLineEdit()
        self.sync_token_input.setProperty("mono", "true")
        self.sync_token_input.setEchoMode(QLineEdit.Password)
        self.sync_token_input.setPlaceholderText("ghp_... vagy gho_...")
        self.sync_gist_input = QLineEdit()
        self.sync_gist_input.setProperty("mono", "true")
        self.sync_gist_input.setPlaceholderText("Automatikusan megkeresi")
        tg.addWidget(self.sync_token_input, 1, 0)
        tg.addWidget(self.sync_gist_input, 1, 1)
        right_sync.addLayout(tg)

        sync_btns = QHBoxLayout()
        sync_btns.setSpacing(8)
        create_sync_btn = make_button("Csatlakozás / Keresés", variant="amber", small=True)
        create_sync_btn.clicked.connect(self.create_new_cloud_sync)
        sync_now_btn = make_button("Szinkronizálás most", variant="green", small=True)
        sync_now_btn.clicked.connect(self._on_sync_now_clicked)
        sync_btns.addWidget(create_sync_btn, 1)
        sync_btns.addWidget(sync_now_btn, 1)
        right_sync.addLayout(sync_btns)
        sync_cols.addLayout(right_sync, 0, 1)

        scl.addLayout(sync_cols)

        self.sync_last_lbl = QLabel("Még nincs felhő szinkron beállítva.")
        self.sync_last_lbl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 10.5px; color: #64748b;")
        scl.addWidget(self.sync_last_lbl)
        grid.addWidget(sync_card, 0, 0, 1, 2)

        # (1, 0) Értesítések
        notif_card = make_card()
        nl = QVBoxLayout(notif_card)
        nl.setContentsMargins(18, 16, 18, 16)
        nl.setSpacing(12)
        nh = QHBoxLayout()
        nt = QLabel("ÉRTESÍTÉSEK")
        nt.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        self.set_notif_badge = make_badge("Aktív", "green")
        nh.addWidget(nt)
        nh.addStretch(1)
        nh.addWidget(self.set_notif_badge)
        nl.addLayout(nh)

        self.set_notif_toggle = CheckPill("Értesítések engedélyezése az appban", checked=True, right_aligned_box=True)
        self.set_notif_toggle.toggled.connect(self._on_notif_toggled)
        nl.addWidget(self.set_notif_toggle)

        nb_row = QHBoxLayout()
        nb_row.setSpacing(8)
        req_btn = make_button("Asztali értesítés", variant="amber", small=True)
        req_btn.clicked.connect(self._on_notif_enable)
        test_btn = make_button("Teszt értesítés", variant="default", small=True)
        test_btn.clicked.connect(self._on_notif_test)
        nb_row.addWidget(req_btn, 1)
        nb_row.addWidget(test_btn, 1)
        nl.addLayout(nb_row)
        nl.addStretch(1)
        grid.addWidget(notif_card, 1, 0)

        # (1, 1) Felső embléma
        emb_card = make_card()
        el = QVBoxLayout(emb_card)
        el.setContentsMargins(18, 16, 18, 16)
        el.setSpacing(12)
        et = QLabel("FELSŐ EMBLÉMA")
        et.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        el.addWidget(et)

        emb_row = QHBoxLayout()
        emb_row.setSpacing(12)
        self.set_emblem_preview = EmblemWidget(diameter=46, clickable=False)
        emb_row.addWidget(self.set_emblem_preview)
        emb_info = QLabel("Saját márkalogó importálható (PNG, JPG, SVG, WEBP). Aktív autóhoz vagy alapértelmezettként mentődik.")
        emb_info.setWordWrap(True)
        emb_info.setStyleSheet("font-size: 12px; color: #94a3b8;")
        emb_row.addWidget(emb_info, 1)
        el.addLayout(emb_row)

        emb_btns = QHBoxLayout()
        emb_btns.setSpacing(8)
        imp_emb_btn = make_button("Embléma importálása", variant="amber", small=True)
        imp_emb_btn.clicked.connect(self.import_emblem_for_current)
        rst_emb_btn = make_button("Alapértelmezett", variant="default", small=True)
        rst_emb_btn.clicked.connect(self.reset_emblem_for_current)
        emb_btns.addWidget(imp_emb_btn, 1)
        emb_btns.addWidget(rst_emb_btn, 1)
        el.addLayout(emb_btns)
        el.addStretch(1)
        grid.addWidget(emb_card, 1, 1)

        # (2, 0) Csereperiódusok
        per_card = make_card()
        pl = QVBoxLayout(per_card)
        pl.setContentsMargins(18, 16, 18, 16)
        pl.setSpacing(10)
        pt = QLabel("CSEREPERIÓDUSOK")
        pt.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        pl.addWidget(pt)

        pg1 = QGridLayout()
        pg1.setSpacing(8)
        pg1.setColumnStretch(0, 1)
        pg1.setColumnStretch(1, 1)
        pg1.addWidget(make_field_label("Olajcsere (km)"), 0, 0)
        pg1.addWidget(make_field_label("Olaj előjelzés (km)"), 0, 1)
        self.set_oil_int = QLineEdit("10000")
        self.set_oil_int.setProperty("mono", "true")
        self.set_oil_int.setValidator(QIntValidator(500, 1000000))
        self.set_oil_warn = QLineEdit("1000")
        self.set_oil_warn.setProperty("mono", "true")
        self.set_oil_warn.setValidator(QIntValidator(50, 500000))
        pg1.addWidget(self.set_oil_int, 1, 0)
        pg1.addWidget(self.set_oil_warn, 1, 1)
        pl.addLayout(pg1)

        pg2 = QGridLayout()
        pg2.setSpacing(8)
        pg2.setColumnStretch(0, 1)
        pg2.setColumnStretch(1, 1)
        pg2.addWidget(make_field_label("Vezérlés (km)"), 0, 0)
        pg2.addWidget(make_field_label("Műszaki előjelzés (nap)"), 0, 1)
        self.set_timing_int = QLineEdit("60000")
        self.set_timing_int.setProperty("mono", "true")
        self.set_timing_int.setValidator(QIntValidator(5000, 1000000))
        self.set_mot_warn = QLineEdit("30")
        self.set_mot_warn.setProperty("mono", "true")
        self.set_mot_warn.setValidator(QIntValidator(1, 365))
        pg2.addWidget(self.set_timing_int, 1, 0)
        pg2.addWidget(self.set_mot_warn, 1, 1)
        pl.addLayout(pg2)

        save_per_btn = make_button("Mentés", variant="green")
        save_per_btn.clicked.connect(self.save_settings)
        pl.addWidget(save_per_btn)
        grid.addWidget(per_card, 2, 0)

        # (2, 1) Mentés / Visszaállítás / Teljes nullázás
        bak_card = make_card()
        bl = QVBoxLayout(bak_card)
        bl.setContentsMargins(18, 16, 18, 16)
        bl.setSpacing(10)
        bt = QLabel("MENTÉS / VISSZAÁLLÍTÁS")
        bt.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.6px;")
        bl.addWidget(bt)

        path_lbl = QLabel(f"Adatfájl: {self.data_file}")
        path_lbl.setWordWrap(True)
        path_lbl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 10.5px; color: #64748b;")
        bl.addWidget(path_lbl)

        ex_row = QHBoxLayout()
        ex_row.setSpacing(8)
        exp_btn = make_button("JSON export", variant="default")
        exp_btn.clicked.connect(self.export_json)
        imp_btn = make_button("JSON import", variant="default")
        imp_btn.clicked.connect(self.import_json)
        ex_row.addWidget(exp_btn, 1)
        ex_row.addWidget(imp_btn, 1)
        bl.addLayout(ex_row)

        reset_btn = make_button("Teljes nullázás (minden adat törlése)", variant="red")
        reset_btn.clicked.connect(self.open_reset_confirm_modal)
        bl.addWidget(reset_btn)
        bl.addStretch(1)
        grid.addWidget(bak_card, 2, 1)

        lay.addLayout(grid)
        lay.addStretch(1)
        return page

    # --------------------------------------------------------------------------
    # KÖZÉPRE IGAZÍTOTT ASZTALI MODÁLOK
    # --------------------------------------------------------------------------

    def _build_modals(self) -> None:
        # 1) Autó hozzáadása / szerkesztése
        self.car_modal = CenterModalOverlay(self.root_widget, max_width=490, max_height_ratio=0.88)
        c_scroll = QScrollArea()
        c_scroll.setWidgetResizable(True)
        c_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        c_scroll.setFrameShape(QFrame.NoFrame)
        c_body = QWidget()
        cl = QVBoxLayout(c_body)
        cl.setContentsMargins(20, 18, 20, 20)
        cl.setSpacing(11)

        ch = QHBoxLayout()
        self.car_modal_title = QLabel("Új autó felvétele")
        self.car_modal_title.setStyleSheet("font-size: 16px; font-weight: 800; color: #f1f5f9;")
        c_close = make_button("Bezár", variant="default", small=True)
        c_close.clicked.connect(self.car_modal.close_sheet)
        ch.addWidget(self.car_modal_title, 1)
        ch.addWidget(c_close)
        cl.addLayout(ch)

        self._car_edit_id: Optional[str] = None

        cl.addWidget(make_field_label("Autó neve / típus"))
        self.car_name_input = QLineEdit()
        self.car_name_input.setPlaceholderText("pl. Audi A4 B7 1.9 TDI")
        cl.addWidget(self.car_name_input)

        cg1 = QGridLayout()
        cg1.setSpacing(8)
        cg1.setColumnStretch(0, 1)
        cg1.setColumnStretch(1, 1)
        cg1.addWidget(make_field_label("Motorkód"), 0, 0)
        cg1.addWidget(make_field_label("Rendszám"), 0, 1)
        self.car_engine_input = QLineEdit()
        self.car_engine_input.setProperty("mono", "true")
        self.car_engine_input.setPlaceholderText("pl. 932A2000")
        self.car_plate_input = QLineEdit()
        self.car_plate_input.setProperty("mono", "true")
        self.car_plate_input.setPlaceholderText("pl. ABC-123")
        cg1.addWidget(self.car_engine_input, 1, 0)
        cg1.addWidget(self.car_plate_input, 1, 1)
        cl.addLayout(cg1)

        cg2 = QGridLayout()
        cg2.setSpacing(8)
        cg2.setColumnStretch(0, 1)
        cg2.setColumnStretch(1, 1)
        cg2.addWidget(make_field_label("Jelenlegi km"), 0, 0)
        cg2.addWidget(make_field_label("Műszaki lejárat (opcionális)"), 0, 1)
        self.car_km_input = QLineEdit("0")
        self.car_km_input.setProperty("mono", "true")
        self.car_km_input.setValidator(QIntValidator(0, 99999999))
        self.car_mot_has_date = CheckPill("Műszaki dátum megadása", checked=False)
        self.car_mot_date = StyledDateEdit(mono=True)
        self.car_mot_date.setEnabled(False)
        self.car_mot_has_date.toggled.connect(self.car_mot_date.setEnabled)
        cg2.addWidget(self.car_km_input, 1, 0)
        cg2.addWidget(self.car_mot_date, 1, 1)
        cl.addLayout(cg2)
        cl.addWidget(self.car_mot_has_date)

        cl.addWidget(make_field_label("Autó embléma (opcionális)"))
        ce_row = QHBoxLayout()
        ce_row.setSpacing(8)
        self.car_emblem_preview = EmblemWidget(diameter=40, clickable=False)
        ce_pick = make_button("Embléma importálása...", variant="default", small=True)
        ce_pick.clicked.connect(self._pick_car_modal_emblem)
        ce_clr = make_button("Alap", variant="default", small=True)
        ce_clr.clicked.connect(self._clear_car_modal_emblem)
        ce_row.addWidget(self.car_emblem_preview)
        ce_row.addWidget(ce_pick, 1)
        ce_row.addWidget(ce_clr)
        cl.addLayout(ce_row)

        car_save_btn = make_button("Autó mentése", variant="amber")
        car_save_btn.clicked.connect(self.save_car)
        cl.addWidget(car_save_btn)

        c_scroll.setWidget(c_body)
        self.car_modal.sheet_layout.addWidget(c_scroll, 1)

        # 2) Vezérléscsere rögzítése
        self.timing_modal = CenterModalOverlay(self.root_widget, max_width=460, max_height_ratio=0.80)
        t_body = QWidget()
        tl = QVBoxLayout(t_body)
        tl.setContentsMargins(20, 18, 20, 20)
        tl.setSpacing(11)

        th = QHBoxLayout()
        tt = QLabel("Vezérléscsere rögzítése")
        tt.setStyleSheet("font-size: 16px; font-weight: 800; color: #f1f5f9;")
        t_close = make_button("Bezár", variant="default", small=True)
        t_close.clicked.connect(self.timing_modal.close_sheet)
        th.addWidget(tt, 1)
        th.addWidget(t_close)
        tl.addLayout(th)

        tg1 = QGridLayout()
        tg1.setSpacing(8)
        tg1.setColumnStretch(0, 1)
        tg1.setColumnStretch(1, 1)
        tg1.addWidget(make_field_label("Dátum"), 0, 0)
        tg1.addWidget(make_field_label("Km-óra"), 0, 1)
        self.tim_date = StyledDateEdit()
        self.tim_km = QLineEdit()
        self.tim_km.setProperty("mono", "true")
        self.tim_km.setValidator(QIntValidator(0, 99999999))
        tg1.addWidget(self.tim_date, 1, 0)
        tg1.addWidget(self.tim_km, 1, 1)
        tl.addLayout(tg1)

        tg2 = QGridLayout()
        tg2.setSpacing(8)
        tg2.setColumnStretch(0, 1)
        tg2.setColumnStretch(1, 1)
        tg2.addWidget(make_field_label("Költség (Ft)"), 0, 0)
        tg2.addWidget(make_field_label("Megjegyzés"), 0, 1)
        self.tim_cost = QLineEdit("0")
        self.tim_cost.setProperty("mono", "true")
        self.tim_cost.setValidator(QIntValidator(0, 999999999))
        self.tim_note = QLineEdit()
        self.tim_note.setPlaceholderText("pl. szíj, görgők, vízpumpa")
        self.tim_note.returnPressed.connect(self.save_timing_entry)
        tg2.addWidget(self.tim_cost, 1, 0)
        tg2.addWidget(self.tim_note, 1, 1)
        tl.addLayout(tg2)

        tim_save = make_button("Vezérléscsere mentése", variant="alfa")
        tim_save.clicked.connect(self.save_timing_entry)
        tl.addWidget(tim_save)
        self.timing_modal.sheet_layout.addWidget(t_body)

        # 3) Teljes nullázás megerősítő modal
        self.reset_modal = CenterModalOverlay(self.root_widget, max_width=440, max_height_ratio=0.50)
        r_body = QWidget()
        rl = QVBoxLayout(r_body)
        rl.setContentsMargins(20, 20, 20, 20)
        rl.setSpacing(12)

        rt = QLabel("Teljes nullázás")
        rt.setStyleSheet("font-size: 17px; font-weight: 800; color: #fca5a5;")
        rs = QLabel(
            "Biztosan törölni szeretnéd az összes járművet, szervizbejegyzést és egyéni beállítást? "
            "Ez a művelet nem vonható vissza (előtte érdemes JSON exportot készíteni)."
        )
        rs.setWordWrap(True)
        rs.setStyleSheet("font-size: 13px; color: #94a3b8;")
        rl.addWidget(rt)
        rl.addWidget(rs)

        rb_row = QHBoxLayout()
        rb_row.setSpacing(10)
        r_cancel = make_button("Mégse", variant="default")
        r_cancel.clicked.connect(self.reset_modal.close_sheet)
        r_ok = make_button("Igen, mindent nulláz", variant="red")
        r_ok.clicked.connect(self.confirm_reset_all)
        rb_row.addWidget(r_cancel, 1)
        rb_row.addWidget(r_ok, 1)
        rl.addLayout(rb_row)
        self.reset_modal.sheet_layout.addWidget(r_body)

        self._all_modals = [self.car_modal, self.timing_modal, self.reset_modal]

    def eventFilter(self, watched, event) -> bool:
        if watched is self.root_widget and event.type() == QEvent.Resize:
            for m in self._all_modals:
                m.sync_geometry()
            self.veh_dropdown.sync_geometry()
            self.toast.reposition()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            if self.veh_dropdown.isVisible():
                self.veh_dropdown.hide()
                return
            for m in reversed(self._all_modals):
                if m.isVisible():
                    m.close_sheet()
                    return
        super().keyPressEvent(event)

    # --------------------------------------------------------------------------
    # ADATKEZELÉS ÉS ÜZLETI LOGIKA
    # --------------------------------------------------------------------------

    def load_sync_cfg(self) -> None:
        try:
            if os.path.exists(self.sync_file):
                with open(self.sync_file, "r", encoding="utf-8") as f:
                    parsed = json.load(f)
                if isinstance(parsed, dict):
                    self.sync_cfg = {
                        "token": str(parsed.get("token") or "").strip(),
                        "gistId": str(parsed.get("gistId") or "").strip(),
                        "lastSyncedAt": int(parsed.get("lastSyncedAt") or 0),
                        "lastGistVersion": str(parsed.get("lastGistVersion") or "").strip(),
                        "localDirty": bool(parsed.get("localDirty", False)),
                    }
                    return
        except Exception:
            pass
        self.sync_cfg = {"token": "", "gistId": "", "lastSyncedAt": 0, "lastGistVersion": "", "localDirty": False}

    def save_sync_cfg(self) -> None:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.sync_file)), exist_ok=True)
            with open(self.sync_file, "w", encoding="utf-8") as f:
                json.dump(self.sync_cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def is_sync_configured(self) -> bool:
        return bool(self.sync_cfg.get("token") and self.sync_cfg.get("gistId"))

    def load_db(self) -> None:
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, "r", encoding="utf-8") as f:
                    parsed = json.load(f)
                if isinstance(parsed, dict) and isinstance(parsed.get("vehicles"), list) and isinstance(parsed.get("entries"), list):
                    self.db = normalize_db(parsed)
                    return
        except Exception:
            pass
        self.db = create_empty_db()
        self.save_local_only()

    def save_local_only(self) -> None:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.data_file)), exist_ok=True)
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(self.db, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def save_db(self, trigger_cloud: bool = True) -> None:
        self.db["updatedAt"] = int(time.time() * 1000)
        self.save_local_only()
        if trigger_cloud:
            self.sync_cfg["localDirty"] = True
            self.save_sync_cfg()
            if self.is_sync_configured():
                self.schedule_cloud_push()

    def schedule_cloud_push(self) -> None:
        self._push_timer.start(700)

    def _trigger_auto_sync(self) -> None:
        if not self.isVisible() or not self.is_sync_configured():
            return
        if self._sync_worker is not None and self._sync_worker.isRunning():
            return
        now = time.time()
        if now - self._last_auto_sync < 3.0:
            return
        self._last_auto_sync = now
        self.cloud_sync_now(silent=True)

    def update_sync_indicators(self) -> None:
        if not self.is_sync_configured():
            self.header_sync_btn.setIcon(dot_icon("#64748b", 9))
            self.header_sync_btn.setText(" Szinkron")
            self.set_sync_badge.setText("Nincs beállítva")
            self.set_sync_badge.setStyleSheet(
                f"background-color: rgba(148, 163, 184, 0.12); color: #cbd5e1; border: 1px solid #2a3140; "
                f"border-radius: 10px; padding: 3px 9px; font-family: '{sans_family()}'; font-size: 10px; font-weight: 700;"
            )
        elif self._sync_state == "busy":
            self.header_sync_btn.setIcon(dot_icon(COLORS["amber"], 9))
            self.header_sync_btn.setText(" Szinkron...")
            self.set_sync_badge.setText("Folyamatban...")
            self.set_sync_badge.setStyleSheet(
                f"background-color: rgba(245, 158, 11, 0.14); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.50); "
                f"border-radius: 10px; padding: 3px 9px; font-family: '{sans_family()}'; font-size: 10px; font-weight: 700;"
            )
        elif self._sync_state == "err":
            self.header_sync_btn.setIcon(dot_icon(COLORS["red"], 9))
            self.header_sync_btn.setText(" Hiba")
            self.set_sync_badge.setText("Szinkron hiba")
            self.set_sync_badge.setStyleSheet(
                f"background-color: rgba(239, 68, 68, 0.14); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.50); "
                f"border-radius: 10px; padding: 3px 9px; font-family: '{sans_family()}'; font-size: 10px; font-weight: 700;"
            )
        else:
            self.header_sync_btn.setIcon(dot_icon(COLORS["green"], 9))
            self.header_sync_btn.setText(" Szinkronizálva")
            self.set_sync_badge.setText("Aktív (GitHub)")
            self.set_sync_badge.setStyleSheet(
                f"background-color: rgba(16, 185, 129, 0.14); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.50); "
                f"border-radius: 10px; padding: 3px 9px; font-family: '{sans_family()}'; font-size: 10px; font-weight: 700;"
            )

        last_ts = int(self.sync_cfg.get("lastSyncedAt") or 0)
        if not self.is_sync_configured():
            self.sync_last_lbl.setText("Még nincs felhő szinkron beállítva.")
        elif last_ts > 0:
            dt_str = datetime.fromtimestamp(last_ts / 1000.0).strftime("%Y.%m.%d. %H:%M:%S")
            self.sync_last_lbl.setText(f"Utolsó szinkron: {dt_str}  •  Gist: {self.sync_cfg['gistId'][:10]}...")
        else:
            self.sync_last_lbl.setText(f"Összekötve (Gist: {self.sync_cfg['gistId'][:10]}...) – szinkronra kész.")

    def _on_header_sync_clicked(self) -> None:
        if self.is_sync_configured():
            self.cloud_sync_now(silent=False)
        else:
            self.switch_tab("settings")
            self.show_toast("Állítsd be a GitHub felhő szinkront!", "warn")

    def _start_sync_worker(self, action: str, token: str, gist_id: str, silent: bool = False) -> bool:
        if self._sync_worker is not None and self._sync_worker.isRunning():
            if action == "push":
                self._pending_push = True
            elif not silent:
                self.show_toast("Szinkronizálás már folyamatban...", "warn")
            return False
        self._sync_state = "busy"
        self.update_sync_indicators()
        worker = CloudSyncWorker(
            action=action,
            token=token,
            gist_id=gist_id,
            db_snapshot=self.db,
            silent=silent,
            last_gist_version=str(self.sync_cfg.get("lastGistVersion") or ""),
            local_dirty=bool(self.sync_cfg.get("localDirty", False)),
            api_base=self._api_base,
            parent=self,
        )
        worker.finished_sync.connect(self._on_sync_finished)
        self._sync_worker = worker
        worker.start()
        return True

    def _on_sync_finished(self, res: Dict[str, Any]) -> None:
        action = res.get("action")
        silent = bool(res.get("silent"))
        if res.get("ok"):
            if res.get("token"):
                self.sync_cfg["token"] = res["token"]
            if res.get("gistId"):
                self.sync_cfg["gistId"] = res["gistId"]
            if res.get("gistVersion"):
                self.sync_cfg["lastGistVersion"] = res["gistVersion"]
            if action in ("create", "connect") and res.get("pushed") and isinstance(res.get("remoteDb"), dict):
                self.db["updatedAt"] = res["remoteDb"].get("updatedAt") or int(time.time() * 1000)
                self.save_local_only()
            if res.get("pulled") and isinstance(res.get("remoteDb"), dict):
                self.db = normalize_db(res["remoteDb"])
                self.ui["motEditing"] = False
                self._oil_km_edited = False
                self.save_local_only()
            self.sync_cfg["localDirty"] = False
            self.sync_cfg["lastSyncedAt"] = int(time.time() * 1000)
            self.save_sync_cfg()
            self._sync_state = "ok"
            self.render_all()
            if (not silent or res.get("pulled")) and res.get("message"):
                self.show_toast(res["message"])
        else:
            self._sync_state = "err"
            self.update_sync_indicators()
            if not silent:
                err_msg = res.get("message") or "Hiba"
                self.show_toast(f"Felhő szinkron hiba ({err_msg})", "err")

        if self._pending_push and self.is_sync_configured():
            self._pending_push = False
            QTimer.singleShot(250, lambda: self.cloud_push(silent=True))

    def cloud_push(self, silent: bool = False) -> None:
        if not self.is_sync_configured():
            return
        self._start_sync_worker("push", self.sync_cfg["token"], self.sync_cfg["gistId"], silent=silent)

    def cloud_sync_now(self, silent: bool = False) -> None:
        if not self.sync_cfg.get("token"):
            if not silent:
                self.switch_tab("settings")
                self.show_toast("Állítsd be a GitHub tokent vagy párosítási kódot!", "warn")
            return
        if not self.sync_cfg.get("gistId"):
            self._start_sync_worker("connect", self.sync_cfg["token"], "", silent=silent)
            return
        self._start_sync_worker("sync", self.sync_cfg["token"], self.sync_cfg["gistId"], silent=silent)

    def _on_sync_now_clicked(self) -> None:
        tok = self.sync_token_input.text().strip()
        gid = self.sync_gist_input.text().strip()
        if not tok:
            self.show_toast("Add meg a GitHub tokent (vagy illessz be párosítási kódot)!", "warn")
            self.sync_token_input.setFocus()
            return
        if gid != self.sync_cfg.get("gistId", ""):
            self.sync_cfg["lastGistVersion"] = ""
        self.sync_cfg["token"] = tok
        self.sync_cfg["gistId"] = gid
        self.save_sync_cfg()
        self.cloud_sync_now(silent=False)

    def create_new_cloud_sync(self) -> None:
        tok = self.sync_token_input.text().strip()
        if not tok:
            self.show_toast("Add meg a GitHub tokent (gist joggal)!", "warn")
            self.sync_token_input.setFocus()
            return
        self.sync_cfg["token"] = tok
        self.sync_cfg["lastGistVersion"] = ""
        self.save_sync_cfg()
        self._start_sync_worker("connect", tok, "", silent=False)

    def copy_pairing_code(self) -> None:
        code = encode_pairing_code(self.sync_cfg.get("token", ""), self.sync_cfg.get("gistId", ""))
        if not code:
            self.show_toast("Előbb csatlakozz a GitHub felhőhöz!", "warn")
            return
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(code)
        self.show_toast("Párosítási kód vágólapra másolva! Illeszd be a másik eszközön.")

    def apply_pairing_code(self, raw: str, trigger_sync: bool = True) -> bool:
        parsed = decode_pairing_code(raw)
        if not parsed:
            self.show_toast("Érvénytelen párosítási kód!", "err")
            return False
        self.sync_cfg["token"] = parsed["token"]
        self.sync_cfg["gistId"] = parsed["gistId"]
        self.sync_cfg["lastGistVersion"] = ""
        self.sync_cfg["localDirty"] = False
        self.save_sync_cfg()
        self.sync_pair_input.clear()
        self.render_settings()
        if trigger_sync:
            self.cloud_sync_now(silent=False)
        return True

    def apply_pairing_code_from_ui(self) -> None:
        self.apply_pairing_code(self.sync_pair_input.text(), trigger_sync=True)

    def disconnect_cloud_sync(self) -> None:
        self._push_timer.stop()
        self.sync_cfg = {"token": "", "gistId": "", "lastSyncedAt": 0, "lastGistVersion": "", "localDirty": False}
        self.save_sync_cfg()
        self._sync_state = "idle"
        self.sync_token_input.clear()
        self.sync_gist_input.clear()
        self.sync_pair_input.clear()
        self.render_settings()
        self.show_toast("Felhő szinkron leválasztva (helyi adatok megmaradtak)", "warn")

    def _next_entry_id(self) -> int:
        now_ms = int(time.time() * 1000)
        existing = [int(e.get("id", 0)) for e in self.db.get("entries", []) if isinstance(e.get("id"), int)]
        return max(now_ms, (max(existing) + 1) if existing else now_ms)

    def get_settings(self) -> Dict[str, Any]:
        s = self.db.get("settings") or {}
        return {
            "oilInterval": max(500, int(s.get("oilInterval") or 10000)),
            "oilWarn": max(50, int(s.get("oilWarn") or 1000)),
            "timingInterval": max(5000, int(s.get("timingInterval") or 60000)),
            "motWarnDays": max(1, int(s.get("motWarnDays") or 30)),
            "notifEnabled": s.get("notifEnabled", True) is not False,
            "customEmblem": s.get("customEmblem") or "",
        }

    def get_active_vehicle(self) -> Optional[Dict[str, Any]]:
        aid = self.db.get("activeVehicleId")
        for v in self.db.get("vehicles", []):
            if v.get("id") == aid:
                return v
        return None

    def get_entries(self, vid: str) -> List[Dict[str, Any]]:
        return [e for e in self.db.get("entries", []) if e.get("vehicleId") == vid]

    @staticmethod
    def sort_desc(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return sorted(
            items,
            key=lambda e: (str(e.get("date") or "0000-00-00"), int(e.get("id") or 0)),
            reverse=True,
        )

    def get_emblem_pixmap_for(self, veh: Optional[Dict[str, Any]]) -> Optional[QPixmap]:
        if veh and veh.get("emblem"):
            pm = data_uri_to_pixmap(veh["emblem"])
            if pm:
                return pm
        custom_global = self.get_settings().get("customEmblem")
        if custom_global:
            pm = data_uri_to_pixmap(custom_global)
            if pm:
                return pm
        return self._default_emblem_pm

    def get_oil_status(self, veh: Dict[str, Any]) -> Dict[str, Any]:
        st = self.get_settings()
        oils = self.sort_desc([e for e in self.get_entries(veh["id"]) if e.get("category") == "oil"])
        last = oils[0] if oils else None
        if not last:
            return {"last": None, "lastKm": None, "targetKm": None, "remaining": None, "pct": 0, "interval": st["oilInterval"], "warn": st["oilWarn"]}
        cur_km = int(veh.get("km") or 0)
        last_km = int(last["km"]) if last.get("km") is not None else cur_km
        target_km = last_km + st["oilInterval"]
        driven = max(0, cur_km - last_km)
        remaining = target_km - cur_km
        pct = min(100, max(0, int((driven / st["oilInterval"]) * 100 + 0.5)))
        return {"last": last, "lastKm": last_km, "targetKm": target_km, "remaining": remaining, "pct": pct, "interval": st["oilInterval"], "warn": st["oilWarn"]}

    def get_timing_status(self, veh: Dict[str, Any]) -> Dict[str, Any]:
        st = self.get_settings()
        tims = self.sort_desc([e for e in self.get_entries(veh["id"]) if e.get("category") == "timing"])
        last = tims[0] if tims else None
        if not last:
            return {"last": None, "lastKm": None, "targetKm": None, "remaining": None, "pct": 0, "interval": st["timingInterval"]}
        cur_km = int(veh.get("km") or 0)
        last_km = int(last["km"]) if last.get("km") is not None else cur_km
        target_km = last_km + st["timingInterval"]
        driven = max(0, cur_km - last_km)
        remaining = target_km - cur_km
        pct = min(100, max(0, int((driven / st["timingInterval"]) * 100 + 0.5)))
        return {"last": last, "lastKm": last_km, "targetKm": target_km, "remaining": remaining, "pct": pct, "interval": st["timingInterval"]}

    @staticmethod
    def get_mot_days(veh: Optional[Dict[str, Any]]) -> Optional[int]:
        if not veh or not veh.get("motExpiry"):
            return None
        d = parse_iso_date(veh["motExpiry"])
        return (d - today_date()).days if d is not None else None

    def collect_alerts(self, veh: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not veh:
            return []
        st = self.get_settings()
        msgs: List[Dict[str, Any]] = []

        oil = self.get_oil_status(veh)
        if oil["remaining"] is not None:
            if oil["remaining"] <= 0:
                msgs.append({"danger": True, "text": f"Olajcsere túlfutás: {fmt_num(abs(oil['remaining']))} km!"})
            elif oil["remaining"] <= oil["warn"]:
                msgs.append({"danger": False, "text": f"Olajcsere esedékes: {fmt_num(oil['remaining'])} km múlva."})

        tim = self.get_timing_status(veh)
        if tim["remaining"] is not None:
            if tim["remaining"] <= 0:
                msgs.append({"danger": True, "text": f"Vezérléscsere túlfutás: {fmt_num(abs(tim['remaining']))} km!"})
            elif tim["remaining"] <= 5000:
                msgs.append({"danger": False, "text": f"Vezérléscsere hamarosan: {fmt_num(tim['remaining'])} km múlva."})

        mot_days = self.get_mot_days(veh)
        if mot_days is not None:
            if mot_days < 0:
                msgs.append({"danger": True, "text": f"A műszaki vizsga lejárt {abs(mot_days)} napja!"})
            elif mot_days <= st["motWarnDays"]:
                msgs.append({"danger": False, "text": f"Műszaki vizsga lejár {mot_days} nap múlva."})

        return msgs

    def show_toast(self, msg: str, kind: str = "ok") -> None:
        self.toast.show_message(msg, kind=kind)

    def send_desktop_notification(self, title: str, body: str) -> None:
        try:
            if self._tray and self._tray.supportsMessages():
                self._tray.showMessage(title, body, self._app_icon, 4500)
        except Exception:
            pass

    def check_and_notify(self, veh: Optional[Dict[str, Any]]) -> None:
        st = self.get_settings()
        if not st["notifEnabled"] or not veh:
            return
        alerts = self.collect_alerts(veh)
        if alerts:
            self.send_desktop_notification(f"{APP_NAME} – {veh['name']}", alerts[0]["text"])

    # --------------------------------------------------------------------------
    # NAVIGÁCIÓ ÉS TELJES RENDERELÉS
    # --------------------------------------------------------------------------

    def switch_tab(self, tab: str) -> None:
        if tab not in self._tab_order:
            return
        self.ui["tab"] = tab
        self.pages.setCurrentIndex(self._tab_order.index(tab))
        for tid, btn in self.nav_buttons.items():
            btn.set_active(tid == tab)
        self.render_all()

    def render_all(self) -> None:
        self.render_header()
        self.render_home()
        self.render_oil()
        self.render_other()
        self.render_db()
        self.render_costs()
        self.render_garage()
        self.render_settings()

    # ---------- FEJLÉC ----------
    def render_header(self) -> None:
        v_cnt = len(self.db.get("vehicles", []))
        e_cnt = len(self.db.get("entries", []))
        self.sidebar_stats.setText(f"{v_cnt} jármű • {e_cnt} bejegyzés")

        active = self.get_active_vehicle()
        self.header_emblem.set_emblem_pixmap(self.get_emblem_pixmap_for(active))
        if active:
            eng = active.get("engine") or "—"
            plate = active.get("plate") or "—"
            km = fmt_num(active.get("km", 0))
            self.veh_switcher.set_vehicle_info(active["name"], f"{eng} | {plate} | {km} km")
            self.header_del_btn.show()
        else:
            self.veh_switcher.set_vehicle_info("Nincs még autó", "Adj hozzá egy autót a + Autó gombbal")
            self.header_del_btn.hide()
        self.update_sync_indicators()

    def _on_header_emblem_clicked(self) -> None:
        veh = self.get_active_vehicle()
        has_custom = bool((veh and veh.get("emblem")) or self.get_settings().get("customEmblem"))
        menu = QMenu(self)
        act_imp = menu.addAction("Embléma importálása (kép)...")
        act_rst = menu.addAction("Alapértelmezett embléma visszaállítása") if has_custom else None
        chosen = menu.exec(self.header_emblem.mapToGlobal(QPoint(0, self.header_emblem.height() + 4)))
        if chosen == act_imp:
            self.import_emblem_for_current()
        elif act_rst is not None and chosen == act_rst:
            self.reset_emblem_for_current()

    def import_emblem_for_current(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Felső embléma importálása",
            APP_DIR,
            "Képfájlok (*.png *.jpg *.jpeg *.webp *.svg *.bmp);;Minden fájl (*)",
        )
        if not path:
            return
        uri = image_file_to_data_uri(path, max_dim=256)
        if not uri:
            self.show_toast("Nem sikerült beolvasni a képet", "err")
            return
        veh = self.get_active_vehicle()
        if veh:
            veh["emblem"] = uri
        else:
            self.db["settings"]["customEmblem"] = uri
        self.save_db()
        self.render_all()
        self.show_toast("Embléma importálva")

    def reset_emblem_for_current(self) -> None:
        veh = self.get_active_vehicle()
        if veh and veh.get("emblem"):
            veh["emblem"] = ""
        else:
            self.db["settings"]["customEmblem"] = ""
        self.save_db()
        self.render_all()
        self.show_toast("Alapértelmezett embléma visszaállítva", "warn")

    # ---------- 1. KEZDŐ ----------
    def render_home(self) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            self.home_alert_frame.hide()
            self.home_cards_wrap.hide()
            self.home_empty_wrap.show()
            return

        self.home_empty_wrap.hide()
        self.home_cards_wrap.show()

        self.odo_current_lbl.setText(f"{fmt_num(veh.get('km', 0))} km")
        if not self.odo_input.hasFocus():
            self.odo_input.setText(str(veh.get("km", 0)))

        alerts = self.collect_alerts(veh)
        if alerts:
            has_danger = any(a["danger"] for a in alerts)
            if has_danger:
                self.home_alert_frame.setStyleSheet(
                    "#homeAlert { background-color: rgba(239, 68, 68, 0.14); "
                    "border: 1px solid rgba(239, 68, 68, 0.60); border-radius: 12px; }"
                )
                self.home_alert_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #fecaca;")
            else:
                self.home_alert_frame.setStyleSheet(
                    "#homeAlert { background-color: rgba(245, 158, 11, 0.14); "
                    "border: 1px solid rgba(245, 158, 11, 0.55); border-radius: 12px; }"
                )
                self.home_alert_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #fde68a;")
            self.home_alert_lbl.setText(" • ".join(a["text"] for a in alerts))
            self.home_alert_frame.show()
        else:
            self.home_alert_frame.hide()

        # 1) OLAJCSERE PERIÓDUS
        clear_layout(self.card_oil_lay)
        oil = self.get_oil_status(veh)
        if oil["last"] is None:
            o_bv, o_bt, o_bar = "muted", "Nincs adat", COLORS["muted"]
            o_big, o_sub = "—", "Utolsó: nincs adat — rögzíts egy olajcserét"
        else:
            rem = oil["remaining"]
            o_bv = "red" if rem <= 0 else ("amber" if rem <= oil["warn"] else "green")
            o_bt = f"Túlfutás: {fmt_num(abs(rem))} km" if rem <= 0 else f"Hátra: {fmt_num(rem)} km"
            o_bar = COLORS["red"] if rem <= 0 else (COLORS["amber"] if rem <= oil["warn"] else COLORS["green"])
            o_big = f"{fmt_num(oil['targetKm'])} km"
            o_sub = f"Utolsó: {fmt_date(oil['last']['date'])} | {fmt_num(oil['lastKm'])} km"

        otop = QHBoxLayout()
        ol_col = QVBoxLayout()
        ol_col.setSpacing(3)
        ot1 = QLabel(f"1. OLAJCSERE PERIÓDUS ({fmt_num(oil['interval'])} KM)")
        ot1.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.5px;")
        ot2 = QLabel(o_big)
        ot2.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 24px; font-weight: 800; color: #f1f5f9;")
        ot3 = QLabel(o_sub)
        ot3.setWordWrap(True)
        ot3.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
        ol_col.addWidget(ot1)
        ol_col.addWidget(ot2)
        ol_col.addWidget(ot3)
        otop.addLayout(ol_col, 1)
        otop.addWidget(make_badge(o_bt, o_bv, mono=True, font_px=11), 0, Qt.AlignTop)
        self.card_oil_lay.addLayout(otop)
        self.card_oil_lay.addStretch(1)
        self.card_oil_lay.addWidget(RoundedProgressBar(oil["pct"], o_bar, height=9))

        # 2) MŰSZAKI VIZSGA
        clear_layout(self.card_mot_lay)
        st = self.get_settings()
        mot_days = self.get_mot_days(veh)
        if mot_days is None:
            m_bv, m_bt, m_sub = "muted", "—", "Állítsd be a lejáratot"
        elif mot_days < 0:
            m_bv, m_bt, m_sub = "red", "Lejárt", f"Lejárt {abs(mot_days)} napja"
        elif mot_days <= st["motWarnDays"]:
            m_bv, m_bt, m_sub = "amber", f"{mot_days} nap", f"{mot_days} nap (~{mot_days // 30} hó)"
        else:
            m_bv, m_bt, m_sub = "green", f"{mot_days} nap", f"{mot_days} nap (~{mot_days // 30} hó)"

        mtop = QHBoxLayout()
        ml_col = QVBoxLayout()
        ml_col.setSpacing(3)
        mt1 = QLabel("2. MŰSZAKI VIZSGA")
        mt1.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.5px;")
        mt2 = QLabel(fmt_date(veh.get("motExpiry")))
        mt2.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 24px; font-weight: 800; color: #f1f5f9;")
        mt3 = QLabel(m_sub)
        mt3.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        ml_col.addWidget(mt1)
        ml_col.addWidget(mt2)
        ml_col.addWidget(mt3)
        mtop.addLayout(ml_col, 1)

        mr_col = QVBoxLayout()
        mr_col.setSpacing(6)
        mr_col.setAlignment(Qt.AlignTop | Qt.AlignRight)
        mr_col.addWidget(make_badge(m_bt, m_bv, mono=True, font_px=11), 0, Qt.AlignRight)
        mot_toggle = make_button("Mégse" if self.ui["motEditing"] else "Módosít", variant="default", small=True)
        mot_toggle.clicked.connect(self._toggle_mot_edit)
        mr_col.addWidget(mot_toggle, 0, Qt.AlignRight)
        mtop.addLayout(mr_col, 0)
        self.card_mot_lay.addLayout(mtop)

        if self.ui["motEditing"]:
            mrow = QHBoxLayout()
            mrow.setSpacing(8)
            self._mot_quick_edit = StyledDateEdit(mono=True)
            d_parsed = parse_iso_date(veh.get("motExpiry"))
            if d_parsed:
                self._mot_quick_edit.setDate(QDate(d_parsed.year, d_parsed.month, d_parsed.day))
            else:
                self._mot_quick_edit.setDate(QDate.currentDate().addYears(2))
            msave = make_button("Mentés", variant="green", small=True)
            msave.clicked.connect(self._save_quick_mot)
            mclr = make_button("Törlés", variant="red", small=True)
            mclr.clicked.connect(self._clear_quick_mot)
            mrow.addWidget(self._mot_quick_edit, 1)
            mrow.addWidget(msave)
            mrow.addWidget(mclr)
            self.card_mot_lay.addLayout(mrow)
        self.card_mot_lay.addStretch(1)

        # 3) VEZÉRLÉS PERIÓDUS
        clear_layout(self.card_timing_lay)
        tim = self.get_timing_status(veh)
        if tim["last"] is None:
            t_bv, t_bt, t_bar = "muted", "Nincs adat", COLORS["muted"]
            t_big, t_sub = "—", "Utolsó: nincs adat"
        else:
            trem = tim["remaining"]
            t_bv = "red" if trem <= 0 else ("amber" if trem <= 5000 else "green")
            t_bt = f"Túlfutás: {fmt_num(abs(trem))} km" if trem <= 0 else f"Hátra: {fmt_num(trem)} km"
            t_bar = COLORS["red"] if trem <= 0 else (COLORS["amber"] if trem <= 5000 else COLORS["green"])
            t_big = f"{fmt_num(tim['targetKm'])} km"
            t_sub = f"Utolsó: {fmt_date(tim['last']['date'])} | {fmt_num(tim['lastKm'])} km"

        ttop = QHBoxLayout()
        tl_col = QVBoxLayout()
        tl_col.setSpacing(3)
        tt1 = QLabel(f"3. VEZÉRLÉS PERIÓDUS ({fmt_num(tim['interval'])} KM)")
        tt1.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.5px;")
        tt2 = QLabel(t_big)
        tt2.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 24px; font-weight: 800; color: #f1f5f9;")
        tt3 = QLabel(t_sub)
        tt3.setWordWrap(True)
        tt3.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
        tl_col.addWidget(tt1)
        tl_col.addWidget(tt2)
        tl_col.addWidget(tt3)
        ttop.addLayout(tl_col, 1)
        ttop.addWidget(make_badge(t_bt, t_bv, mono=True, font_px=11), 0, Qt.AlignTop)
        self.card_timing_lay.addLayout(ttop)
        self.card_timing_lay.addWidget(RoundedProgressBar(tim["pct"], t_bar, height=9))
        tim_btn = make_button("+ Vezérléscsere rögzítése", variant="default", small=True)
        tim_btn.clicked.connect(self.open_timing_modal)
        self.card_timing_lay.addWidget(tim_btn)

    def _toggle_mot_edit(self) -> None:
        self.ui["motEditing"] = not self.ui["motEditing"]
        self.render_home()

    def _save_quick_mot(self) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            return
        veh["motExpiry"] = self._mot_quick_edit.date().toString("yyyy-MM-dd")
        self.ui["motEditing"] = False
        self.save_db()
        self.render_all()
        self.check_and_notify(veh)
        self.show_toast("Műszaki vizsga dátuma mentve")

    def _clear_quick_mot(self) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            return
        veh["motExpiry"] = ""
        self.ui["motEditing"] = False
        self.save_db()
        self.render_all()
        self.show_toast("Műszaki dátum törölve", "warn")

    def update_km(self, new_km: int) -> None:
        veh = self.get_active_vehicle()
        if not veh or new_km < 0:
            return
        veh["km"] = int(new_km)
        self._oil_km_edited = False
        self.save_db()
        self.render_all()
        self.check_and_notify(veh)

    def _on_odo_save(self) -> None:
        raw = self.odo_input.text().strip()
        if raw.isdigit():
            val = int(raw)
            self.update_km(val)
            self.show_toast(f"Km frissítve: {fmt_num(val)} km")

    def _on_quick_add_km(self, delta: int) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            return
        self.update_km(int(veh.get("km") or 0) + delta)
        self.show_toast(f"+{fmt_num(delta)} km")

    # ---------- 2. OLAJ ----------
    def render_oil(self) -> None:
        clear_layout(self.oil_list_layout)
        st = self.get_settings()
        self.oil_sub_interval.setText(f"{fmt_num(st['oilInterval'])} km-es intervallum")
        self.oil_badge_interval.setText(f"{fmt_num(st['oilInterval'])} km")

        veh = self.get_active_vehicle()
        if not veh:
            self.oil_list_layout.addWidget(make_empty_box("Először adj hozzá egy autót a + Autó gombbal."))
            return

        if not self._oil_km_edited or not self.oil_km.text().strip():
            self.oil_km.setText(str(veh.get("km", 0)))

        oils = self.sort_desc([e for e in self.get_entries(veh["id"]) if e.get("category") == "oil"])
        if not oils:
            self.oil_list_layout.addWidget(make_empty_box("Még nincs olajcsere rögzítve."))
            return

        for idx, item in enumerate(oils):
            prev = oils[idx + 1] if idx + 1 < len(oils) else None
            diff_km = (int(item["km"]) - int(prev["km"])) if (item.get("km") is not None and prev and prev.get("km") is not None) else None

            card = make_card(radius=14)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 13, 14, 13)
            cl.setSpacing(6)

            top = QHBoxLayout()
            top.setSpacing(6)
            top.addWidget(make_badge("OLAJ", "amber"))
            dl = QLabel(fmt_date(item.get("date")))
            dl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
            top.addWidget(dl)
            top.addStretch(1)
            del_btn = QPushButton("Törlés")
            del_btn.setProperty("linkDel", "true")
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.clicked.connect(lambda checked=False, eid=item["id"]: self.delete_entry(eid))
            top.addWidget(del_btn)
            cl.addLayout(top)

            title = QLabel(item.get("oilType") or item.get("title") or "Olajcsere")
            title.setTextFormat(Qt.PlainText)
            title.setWordWrap(True)
            title.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #f1f5f9;")
            cl.addWidget(title)

            parts = [f"{fmt_num(item['km'])} km" if item.get("km") is not None else "km nincs"]
            if diff_km is not None and diff_km >= 0:
                parts[0] += f" (+{fmt_num(diff_km)} km)"
            if item.get("oilFilter"):
                parts.append(f"Szűrő: {item['oilFilter']}")
            parts.append(fmt_ft(item.get("cost") or 0))
            sub = QLabel(" • ".join(parts))
            sub.setTextFormat(Qt.PlainText)
            sub.setWordWrap(True)
            sub.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
            cl.addWidget(sub)

            f_wrap = QWidget()
            fl = FlowLayout(f_wrap, h_spacing=6, v_spacing=5)
            fl.addWidget(make_badge("Üzemanyag", "green" if item.get("fuelFilter") else "muted"))
            fl.addWidget(make_badge("Levegő", "green" if item.get("airFilter") else "muted"))
            fl.addWidget(make_badge("Pollen", "green" if item.get("cabinFilter") else "muted"))
            cl.addWidget(f_wrap)

            if item.get("note"):
                nl = QLabel(item["note"])
                nl.setTextFormat(Qt.PlainText)
                nl.setWordWrap(True)
                nl.setStyleSheet("font-size: 12px; color: #94a3b8;")
                cl.addWidget(nl)

            self.oil_list_layout.addWidget(card)

    def save_oil_entry(self) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            self.show_toast("Először adj hozzá egy autót!", "warn")
            self.open_car_modal(None)
            return

        km_raw = self.oil_km.text().strip()
        if not km_raw:
            self.show_toast("Add meg a km-óra állást!", "warn")
            self.oil_km.setFocus()
            return

        km = parse_nonneg_int(km_raw, 0)
        oil_type = self.oil_type.text().strip()
        date_s = self.oil_date.date().toString("yyyy-MM-dd")

        entry = {
            "id": self._next_entry_id(),
            "vehicleId": veh["id"],
            "date": date_s,
            "km": km,
            "title": f"Olajcsere ({oil_type})" if oil_type else "Olajcsere",
            "category": "oil",
            "oilType": oil_type,
            "oilFilter": self.oil_filter.text().strip(),
            "fuelFilter": self.chk_fuel.isChecked(),
            "airFilter": self.chk_air.isChecked(),
            "cabinFilter": self.chk_cabin.isChecked(),
            "cost": parse_nonneg_int(self.oil_cost.text(), 0),
            "note": self.oil_note.text().strip(),
        }
        self.db["entries"].insert(0, entry)
        if km > int(veh.get("km") or 0):
            veh["km"] = km
        self.save_db()

        self.oil_date.setDate(QDate.currentDate())
        self.oil_type.clear()
        self.oil_filter.clear()
        self.chk_fuel.setChecked(False)
        self.chk_air.setChecked(False)
        self.chk_cabin.setChecked(False)
        self.oil_cost.setText("0")
        self.oil_note.clear()
        self._oil_km_edited = False

        self.render_all()
        self.check_and_notify(veh)
        self.show_toast("Olajcsere mentve")

    # ---------- 3. EGYÉB (1 ÉVRE VISSZAMENŐLEG) ----------
    def render_other(self) -> None:
        clear_layout(self.other_list_layout)
        veh = self.get_active_vehicle()
        if not veh:
            self.other_list_layout.addWidget(make_empty_box("Először adj hozzá egy autót a + Autó gombbal."))
            return

        cutoff = today_date() - timedelta(days=365)
        items = []
        for e in self.get_entries(veh["id"]):
            if e.get("category") in ("oil", "timing"):
                continue
            d = parse_iso_date(e.get("date"))
            if d is None or d >= cutoff:
                items.append(e)
        items = self.sort_desc(items)

        info_card = make_card(radius=14)
        il = QHBoxLayout(info_card)
        il.setContentsMargins(14, 11, 14, 11)
        il.setSpacing(10)
        inf_lbl = QLabel("Csak az elmúlt 1 év bejegyzései láthatók. A régebbi tételeket az Adatbázis fülön találod.")
        inf_lbl.setWordWrap(True)
        inf_lbl.setStyleSheet("font-size: 12px; color: #94a3b8;")
        jump_btn = make_button("Adatbázis", variant="default", small=True)
        jump_btn.clicked.connect(lambda: self.switch_tab("db"))
        il.addWidget(inf_lbl, 1)
        il.addWidget(jump_btn, 0, Qt.AlignVCenter)
        self.other_list_layout.addWidget(info_card)

        if not items:
            self.other_list_layout.addWidget(make_empty_box("Nincs egyéb bejegyzés az elmúlt 1 évben."))
            return

        for item in items:
            card = make_card(radius=14)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 13, 14, 13)
            cl.setSpacing(6)

            top = QHBoxLayout()
            top.setSpacing(6)
            top.addWidget(make_badge("EGYÉB", "muted"))
            dl = QLabel(fmt_date(item.get("date")))
            dl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
            top.addWidget(dl)
            top.addStretch(1)
            del_btn = QPushButton("Törlés")
            del_btn.setProperty("linkDel", "true")
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.clicked.connect(lambda checked=False, eid=item["id"]: self.delete_entry(eid))
            top.addWidget(del_btn)
            cl.addLayout(top)

            title = QLabel(item.get("title") or "")
            title.setTextFormat(Qt.PlainText)
            title.setWordWrap(True)
            title.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #f1f5f9;")
            cl.addWidget(title)

            km_part = f"{fmt_num(item['km'])} km" if item.get("km") is not None else "km nincs"
            sub = QLabel(f"{km_part} • {fmt_ft(item.get('cost') or 0)}")
            sub.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
            cl.addWidget(sub)

            if item.get("note"):
                nl = QLabel(item["note"])
                nl.setTextFormat(Qt.PlainText)
                nl.setWordWrap(True)
                nl.setStyleSheet("font-size: 12px; color: #94a3b8;")
                cl.addWidget(nl)

            self.other_list_layout.addWidget(card)

    def save_other_entry(self) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            self.show_toast("Először adj hozzá egy autót!", "warn")
            self.open_car_modal(None)
            return

        title = self.other_title.text().strip()
        if not title:
            self.show_toast("Add meg a megnevezést!", "warn")
            self.other_title.setFocus()
            return

        date_s = self.other_date.date().toString("yyyy-MM-dd")
        km = parse_optional_km(self.other_km.text())

        entry = {
            "id": self._next_entry_id(),
            "vehicleId": veh["id"],
            "date": date_s,
            "km": km,
            "title": title,
            "category": "other",
            "cost": parse_nonneg_int(self.other_cost.text(), 0),
            "note": self.other_note.text().strip(),
        }
        self.db["entries"].insert(0, entry)
        if km is not None and km > int(veh.get("km") or 0):
            veh["km"] = km
            self._oil_km_edited = False
        self.save_db()

        self.other_title.clear()
        self.other_date.setDate(QDate.currentDate())
        self.other_km.clear()
        self.other_cost.setText("0")
        self.other_note.clear()

        self.render_all()
        d_parsed = parse_iso_date(date_s)
        if d_parsed and d_parsed < (today_date() - timedelta(days=365)):
            self.show_toast("Mentve (1 évnél régebbi → az Adatbázis fülön látható)", "warn")
        else:
            self.show_toast("Bejegyzés mentve")

    # ---------- 4. ADATBÁZIS ----------
    def _on_db_search_changed(self, text: str) -> None:
        self.ui["dbSearch"] = text
        self.render_db()

    def _on_db_year_changed(self, idx: int) -> None:
        self.ui["dbYear"] = self.db_year_combo.itemData(idx) or "all"
        self.render_db()

    def _on_db_cat_changed(self, idx: int) -> None:
        self.ui["dbCat"] = self.db_cat_combo.itemData(idx) or "all"
        self.render_db()

    def render_db(self) -> None:
        clear_layout(self.db_grid_layout)
        veh = self.get_active_vehicle()

        self.db_year_combo.blockSignals(True)
        self.db_year_combo.clear()
        self.db_year_combo.addItem("Minden év", "all")

        if not veh:
            self.db_year_combo.blockSignals(False)
            self.db_sum_left.setText("0 találat")
            self.db_sum_right.setText("0 Ft")
            self.db_grid_layout.addWidget(make_empty_box("Nincs aktív autó."), 0, 0, 1, 2)
            return

        entries = self.get_entries(veh["id"])
        years = sorted({str(e.get("date") or "")[:4] for e in entries if len(str(e.get("date") or "")) >= 4}, reverse=True)
        sel_idx = 0
        for idx, y in enumerate(years, start=1):
            self.db_year_combo.addItem(y, y)
            if y == self.ui["dbYear"]:
                sel_idx = idx
        self.db_year_combo.setCurrentIndex(sel_idx)
        self.ui["dbYear"] = self.db_year_combo.currentData() or "all"
        self.db_year_combo.blockSignals(False)

        q = self.ui["dbSearch"].strip().lower()
        cat_f = self.ui["dbCat"]
        filtered = []
        for e in entries:
            ey = str(e.get("date") or "")[:4]
            if self.ui["dbYear"] != "all" and ey != self.ui["dbYear"]:
                continue
            if cat_f != "all":
                ec = e.get("category") if e.get("category") in ("oil", "timing") else "other"
                if ec != cat_f:
                    continue
            if q:
                hay = " ".join([
                    str(e.get("title") or ""),
                    str(e.get("oilType") or ""),
                    str(e.get("oilFilter") or ""),
                    str(e.get("note") or ""),
                    str(e.get("date") or ""),
                ]).lower()
                if q not in hay:
                    continue
            filtered.append(e)
        filtered = self.sort_desc(filtered)

        total_cost = sum(int(e.get("cost") or 0) for e in filtered)
        self.db_sum_left.setText(f"{len(filtered)} találat")
        self.db_sum_right.setText(fmt_ft(total_cost))

        if not filtered:
            self.db_grid_layout.addWidget(make_empty_box("Nincs találat a megadott szűrőkkel."), 0, 0, 1, 2)
            return

        for idx, item in enumerate(filtered):
            card = make_card(radius=14)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 13, 14, 13)
            cl.setSpacing(6)

            top = QHBoxLayout()
            top.setSpacing(6)
            cat = item.get("category")
            if cat == "oil":
                top.addWidget(make_badge("OLAJ", "amber"))
            elif cat == "timing":
                top.addWidget(make_badge("VEZÉRLÉS", "alfa"))
            else:
                top.addWidget(make_badge("EGYÉB", "muted"))

            dl = QLabel(fmt_date(item.get("date")))
            dl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 12px; color: #94a3b8;")
            top.addWidget(dl)
            top.addStretch(1)

            del_btn = QPushButton("Törlés")
            del_btn.setProperty("linkDel", "true")
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.clicked.connect(lambda checked=False, eid=item["id"]: self.delete_entry(eid))
            top.addWidget(del_btn)
            cl.addLayout(top)

            title = QLabel(item.get("title") or item.get("oilType") or "")
            title.setTextFormat(Qt.PlainText)
            title.setWordWrap(True)
            title.setStyleSheet("font-size: 14px; font-weight: 700; color: #f1f5f9;")
            cl.addWidget(title)

            parts = [f"{fmt_num(item['km'])} km" if item.get("km") is not None else "km nincs"]
            if cat == "oil" and item.get("oilFilter"):
                parts.append(f"Szűrő: {item['oilFilter']}")
            parts.append(fmt_ft(item.get("cost") or 0))
            sub = QLabel(" • ".join(parts))
            sub.setTextFormat(Qt.PlainText)
            sub.setWordWrap(True)
            sub.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 11.5px; color: #94a3b8;")
            cl.addWidget(sub)

            if item.get("note"):
                nl = QLabel(item["note"])
                nl.setTextFormat(Qt.PlainText)
                nl.setWordWrap(True)
                nl.setStyleSheet("font-size: 12px; color: #94a3b8;")
                cl.addWidget(nl)
            cl.addStretch(1)

            self.db_grid_layout.addWidget(card, idx // 2, idx % 2)

    # ---------- 5. KÖLTSÉG ----------
    def _on_cost_year_changed(self, idx: int) -> None:
        y = self.cost_year_combo.itemData(idx)
        if y:
            self.ui["costYear"] = str(y)
            self.render_costs()

    def set_cost_year(self, y: str) -> None:
        self.ui["costYear"] = str(y)
        self.render_costs()

    def render_costs(self) -> None:
        clear_layout(self.cost_total_lay)
        clear_layout(self.cost_cats_grid)
        clear_layout(self.cost_archive_wrap)

        cur_year = str(today_date().year)
        veh = self.get_active_vehicle()
        entries = self.get_entries(veh["id"]) if veh else []

        year_set = {cur_year} | {str(e.get("date") or "")[:4] for e in entries if len(str(e.get("date") or "")) >= 4}
        years = sorted(year_set, reverse=True)
        if self.ui["costYear"] not in years:
            self.ui["costYear"] = cur_year

        self.cost_year_combo.blockSignals(True)
        self.cost_year_combo.clear()
        sel_idx = 0
        for idx, y in enumerate(years):
            self.cost_year_combo.addItem(y, y)
            if y == self.ui["costYear"]:
                sel_idx = idx
        self.cost_year_combo.setCurrentIndex(sel_idx)
        self.cost_year_combo.blockSignals(False)

        y_entries = [e for e in entries if str(e.get("date") or "")[:4] == self.ui["costYear"]]
        totals = {"oil": 0, "timing": 0, "other": 0}
        counts = {"oil": 0, "timing": 0, "other": 0}
        for e in y_entries:
            c = e.get("category")
            key = c if c in totals else "other"
            totals[key] += int(e.get("cost") or 0)
            counts[key] += 1
        grand = sum(totals.values())

        t1 = QLabel(f"{self.ui['costYear']}. ÉVI ÖSSZES KÖLTSÉG")
        t1.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.5px;")
        t2 = QLabel(fmt_ft(grand))
        t2.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 28px; font-weight: 800; color: #f1f5f9;")
        t3 = QLabel(f"{len(y_entries)} bejegyzés ebben az évben")
        t3.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
        self.cost_total_lay.addWidget(t1)
        self.cost_total_lay.addWidget(t2)
        self.cost_total_lay.addWidget(t3)

        cat_specs = [
            ("oil", "Olajcserék", "amber", COLORS["amber"]),
            ("timing", "Vezérléscserék", "alfa", COLORS["alfa"]),
            ("other", "Egyéb javítások", "green", COLORS["green"]),
        ]
        for col_idx, (key, label, badge_v, bar_col) in enumerate(cat_specs):
            val = totals[key]
            cnt = counts[key]
            pct = int((val / grand) * 100 + 0.5) if grand > 0 else 0
            card = make_card(radius=14)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 14, 16, 14)
            cl.setSpacing(8)

            top = QHBoxLayout()
            l_lbl = QLabel(label)
            l_lbl.setStyleSheet("font-size: 13.5px; font-weight: 700; color: #f1f5f9;")
            top.addWidget(l_lbl)
            top.addStretch(1)
            top.addWidget(make_badge(f"{cnt} db", badge_v, mono=True))
            cl.addLayout(top)

            val_lbl = QLabel(f"{fmt_ft(val)}  ({pct}%)")
            val_lbl.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 16px; font-weight: 800; color: #f1f5f9;")
            cl.addWidget(val_lbl)
            cl.addWidget(RoundedProgressBar(pct, bar_col, height=8))
            self.cost_cats_grid.addWidget(card, 0, col_idx)

        arch_card = make_card(radius=16)
        al = QVBoxLayout(arch_card)
        al.setContentsMargins(16, 14, 16, 16)
        al.setSpacing(8)
        ah = QLabel("ÉVES ÖSSZESÍTŐ")
        ah.setStyleSheet("font-size: 11px; font-weight: 800; color: #94a3b8; letter-spacing: 0.5px;")
        al.addWidget(ah)
        for y in years:
            yl = [e for e in entries if str(e.get("date") or "")[:4] == y]
            ysum = sum(int(e.get("cost") or 0) for e in yl)
            row_card = ClickableCard()
            row_card.setObjectName("costArchRow")
            bd = "#f59e0b" if y == self.ui["costYear"] else "#2a3140"
            row_card.setStyleSheet(
                f"#costArchRow {{ background-color: #0d1016; border: 1px solid {bd}; border-radius: 10px; }}"
                f"#costArchRow:hover {{ border-color: #f59e0b; }}"
            )
            hl = QHBoxLayout(row_card)
            hl.setContentsMargins(14, 10, 14, 10)
            ly = QLabel(y)
            ly.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 13px; font-weight: 700; color: #f1f5f9;")
            lc = QLabel(f"{len(yl)} tétel")
            lc.setStyleSheet("font-size: 12.5px; color: #94a3b8;")
            ls = QLabel(fmt_ft(ysum))
            ls.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 13px; font-weight: 700; color: #6ee7b7;")
            hl.addWidget(ly, 1)
            hl.addWidget(lc, 1, Qt.AlignCenter)
            hl.addWidget(ls, 1, Qt.AlignRight)
            row_card.clicked.connect(lambda yr=y: self.set_cost_year(yr))
            al.addWidget(row_card)
        self.cost_archive_wrap.addWidget(arch_card)

    # ---------- 6. GARÁZS ----------
    def render_garage(self) -> None:
        clear_layout(self.garage_grid)
        vehicles = self.db.get("vehicles", [])
        if not vehicles:
            self.garage_grid.addWidget(make_empty_box("Üres a garázs. Kattints a + Új autó gombra!"), 0, 0, 1, 2)
            return

        for idx, v in enumerate(vehicles):
            active = v["id"] == self.db.get("activeVehicleId")
            count = len(self.get_entries(v["id"]))

            card = ClickableCard()
            card.setObjectName("garageCarCard")
            if active:
                card.setStyleSheet(
                    "#garageCarCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #211c14, stop:1 #171b22); "
                    "border: 1.5px solid #f59e0b; border-radius: 14px; }"
                )
            else:
                card.setStyleSheet(
                    "#garageCarCard { background-color: #171b22; border: 1px solid #2a3140; border-radius: 14px; }"
                    "#garageCarCard:hover { border-color: #475569; }"
                )
            card.clicked.connect(lambda vid=v["id"]: self._activate_vehicle(vid))

            hl = QHBoxLayout(card)
            hl.setContentsMargins(14, 14, 14, 14)
            hl.setSpacing(12)

            emb = EmblemWidget(diameter=44, clickable=False)
            emb.set_emblem_pixmap(self.get_emblem_pixmap_for(v))
            hl.addWidget(emb, 0, Qt.AlignTop)

            mid = QVBoxLayout()
            mid.setSpacing(4)
            trow = QHBoxLayout()
            trow.setSpacing(6)
            if active:
                trow.addWidget(make_badge("AKTÍV", "amber", font_px=9))
            nl = QLabel(v["name"])
            nl.setTextFormat(Qt.PlainText)
            nl.setWordWrap(True)
            nl.setStyleSheet("font-size: 14.5px; font-weight: 700; color: #f1f5f9;")
            trow.addWidget(nl, 1)
            mid.addLayout(trow)

            meta = QLabel(f"{v.get('engine') or '—'} | {v.get('plate') or '—'} | {fmt_num(v.get('km', 0))} km")
            meta.setTextFormat(Qt.PlainText)
            meta.setWordWrap(True)
            meta.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 11.5px; color: #94a3b8;")
            mid.addWidget(meta)

            mot_txt = f" • Műszaki: {fmt_date(v['motExpiry'])}" if v.get("motExpiry") else ""
            sub = QLabel(f"{count} bejegyzés{mot_txt}")
            sub.setStyleSheet("font-size: 11.5px; color: #94a3b8;")
            mid.addWidget(sub)
            hl.addLayout(mid, 1)

            acts = QVBoxLayout()
            acts.setSpacing(6)
            acts.setAlignment(Qt.AlignTop | Qt.AlignRight)
            edit_btn = QPushButton("Szerkesztés")
            edit_btn.setProperty("linkEdit", "true")
            edit_btn.setCursor(Qt.PointingHandCursor)
            edit_btn.clicked.connect(lambda checked=False, vid=v["id"]: self.open_car_modal(vid))
            del_btn = QPushButton("Törlés")
            del_btn.setProperty("linkDel", "true")
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.clicked.connect(lambda checked=False, vid=v["id"]: self.delete_vehicle(vid))
            acts.addWidget(edit_btn, 0, Qt.AlignRight)
            acts.addWidget(del_btn, 0, Qt.AlignRight)
            hl.addLayout(acts, 0)

            self.garage_grid.addWidget(card, idx // 2, idx % 2)

    def _activate_vehicle(self, vid: str) -> None:
        if self.db.get("activeVehicleId") == vid:
            return
        self.db["activeVehicleId"] = vid
        self.ui["motEditing"] = False
        self._oil_km_edited = False
        self.save_db()
        self.render_all()
        v = self.get_active_vehicle()
        if v:
            self.show_toast(f"Aktív: {v['name']}")

    def delete_vehicle(self, vid: str) -> None:
        self.db["vehicles"] = [v for v in self.db["vehicles"] if v["id"] != vid]
        self.db["entries"] = [e for e in self.db["entries"] if e.get("vehicleId") != vid]
        if self.db.get("activeVehicleId") == vid:
            self.db["activeVehicleId"] = self.db["vehicles"][0]["id"] if self.db["vehicles"] else None
        self.ui["motEditing"] = False
        self._oil_km_edited = False
        self.save_db()
        self.render_all()
        self.show_toast("Autó törölve", "warn")

    # ---------- 7. BEÁLLÍTÁSOK ----------
    def render_settings(self) -> None:
        st = self.get_settings()
        self.set_notif_toggle.blockSignals(True)
        self.set_notif_toggle.setChecked(st["notifEnabled"])
        self.set_notif_toggle.blockSignals(False)

        if st["notifEnabled"]:
            self.set_notif_badge.setText("Aktív")
            self.set_notif_badge.setStyleSheet(
                f"background-color: rgba(16, 185, 129, 0.14); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.50); "
                f"border-radius: 10px; padding: 3px 9px; font-family: '{sans_family()}'; font-size: 10px; font-weight: 700;"
            )
        else:
            self.set_notif_badge.setText("Kikapcsolva")
            self.set_notif_badge.setStyleSheet(
                f"background-color: rgba(148, 163, 184, 0.12); color: #cbd5e1; border: 1px solid #2a3140; "
                f"border-radius: 10px; padding: 3px 9px; font-family: '{sans_family()}'; font-size: 10px; font-weight: 700;"
            )

        self.set_emblem_preview.set_emblem_pixmap(self.get_emblem_pixmap_for(self.get_active_vehicle()))

        if not self.set_oil_int.hasFocus():
            self.set_oil_int.setText(str(st["oilInterval"]))
        if not self.set_oil_warn.hasFocus():
            self.set_oil_warn.setText(str(st["oilWarn"]))
        if not self.set_timing_int.hasFocus():
            self.set_timing_int.setText(str(st["timingInterval"]))
        if not self.set_mot_warn.hasFocus():
            self.set_mot_warn.setText(str(st["motWarnDays"]))

        if not self.sync_token_input.hasFocus():
            self.sync_token_input.setText(self.sync_cfg.get("token") or "")
        if not self.sync_gist_input.hasFocus():
            self.sync_gist_input.setText(self.sync_cfg.get("gistId") or "")
        self.update_sync_indicators()

    def _on_notif_toggled(self, checked: bool) -> None:
        self.db["settings"]["notifEnabled"] = checked
        self.save_db()
        self.render_settings()
        self.show_toast("Értesítések bekapcsolva" if checked else "Értesítések kikapcsolva", "ok" if checked else "warn")

    def _on_notif_enable(self) -> None:
        self.db["settings"]["notifEnabled"] = True
        self.save_db()
        self.render_settings()
        if self._tray and self._tray.supportsMessages():
            self.show_toast("Asztali értesítések aktívak!")
        else:
            self.show_toast("Értesítések az appban aktívak", "warn")

    def _on_notif_test(self) -> None:
        v = self.get_active_vehicle()
        alerts = self.collect_alerts(v)
        msg = alerts[0]["text"] if alerts else "Teszt értesítés: minden periódus rendben!"
        self.show_toast(msg, "warn" if alerts else "ok")
        self.send_desktop_notification(f"{APP_NAME} teszt", msg)

    def save_settings(self) -> None:
        self.db["settings"]["oilInterval"] = max(500, parse_nonneg_int(self.set_oil_int.text(), 10000))
        self.db["settings"]["oilWarn"] = max(50, parse_nonneg_int(self.set_oil_warn.text(), 1000))
        self.db["settings"]["timingInterval"] = max(5000, parse_nonneg_int(self.set_timing_int.text(), 60000))
        self.db["settings"]["motWarnDays"] = max(1, parse_nonneg_int(self.set_mot_warn.text(), 30))
        self.save_db()
        self.render_all()
        self.show_toast("Csereperiódusok mentve")

    def export_json(self) -> None:
        default_dir = os.path.expanduser("~\\Desktop") if os.path.isdir(os.path.expanduser("~\\Desktop")) else APP_DIR
        default_path = os.path.join(default_dir, f"szervizcheck-{today_str()}.json")
        path, _ = QFileDialog.getSaveFileName(self, "JSON exportálása", default_path, "JSON fájlok (*.json);;Minden fájl (*)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.db, f, ensure_ascii=False, indent=2)
            self.show_toast("JSON export elkészült")
        except Exception:
            self.show_toast("Export hiba", "err")

    def import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "JSON mentés betöltése", APP_DIR, "JSON fájlok (*.json);;Minden fájl (*)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                parsed = json.load(f)
            if not isinstance(parsed, dict) or not isinstance(parsed.get("vehicles"), list) or not isinstance(parsed.get("entries"), list):
                self.show_toast("Érvénytelen JSON fájl", "err")
                return
            self.db = normalize_db(parsed)
            self.ui["motEditing"] = False
            self._oil_km_edited = False
            self.save_db()
            self.render_all()
            self.show_toast("Mentés sikeresen betöltve")
        except Exception:
            self.show_toast("Hiba a fájl beolvasásakor", "err")

    def open_reset_confirm_modal(self) -> None:
        self.reset_modal.open_sheet()

    def confirm_reset_all(self) -> None:
        self.db = create_empty_db()
        self.ui["motEditing"] = False
        self.ui["dbYear"] = "all"
        self.ui["dbCat"] = "all"
        self.ui["dbSearch"] = ""
        self.ui["costYear"] = str(today_date().year)
        self._oil_km_edited = False
        self.db_search_input.clear()
        self.db_cat_combo.setCurrentIndex(0)
        self.save_db()
        self.reset_modal.close_sheet()
        self.render_all()
        self.show_toast("Minden adat sikeresen nullázva", "warn")

    # --------------------------------------------------------------------------
    # AUTÓ ÉS VEZÉRLÉS MODÁL MŰVELETEK
    # --------------------------------------------------------------------------

    def open_car_modal(self, edit_id: Optional[str]) -> None:
        found = next((v for v in self.db["vehicles"] if v["id"] == edit_id), None) if edit_id else None
        self._car_edit_id = found["id"] if found else None
        self.car_modal_title.setText("Autó szerkesztése" if found else "Új autó felvétele")
        self.car_name_input.setText(found["name"] if found else "")
        self.car_engine_input.setText((found.get("engine") or "") if found else "")
        self.car_plate_input.setText((found.get("plate") or "") if found else "")
        self.car_km_input.setText(str(found.get("km", 0)) if found else "0")

        mot_d = parse_iso_date(found.get("motExpiry")) if found else None
        self.car_mot_has_date.setChecked(mot_d is not None)
        if mot_d:
            self.car_mot_date.setDate(QDate(mot_d.year, mot_d.month, mot_d.day))
        else:
            self.car_mot_date.setDate(QDate.currentDate().addYears(2))
        self.car_mot_date.setEnabled(mot_d is not None)

        self._car_modal_emblem = (found.get("emblem") or "") if found else ""
        self._refresh_car_modal_emblem_preview()

        self.car_modal.open_sheet()
        self.car_name_input.setFocus()

    def _refresh_car_modal_emblem_preview(self) -> None:
        pm = data_uri_to_pixmap(self._car_modal_emblem) if self._car_modal_emblem else self._default_emblem_pm
        self.car_emblem_preview.set_emblem_pixmap(pm)

    def _pick_car_modal_emblem(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Autó embléma importálása",
            APP_DIR,
            "Képfájlok (*.png *.jpg *.jpeg *.webp *.svg *.bmp);;Minden fájl (*)",
        )
        if not path:
            return
        uri = image_file_to_data_uri(path, max_dim=256)
        if not uri:
            self.show_toast("Nem sikerült beolvasni a képet", "err")
            return
        self._car_modal_emblem = uri
        self._refresh_car_modal_emblem_preview()

    def _clear_car_modal_emblem(self) -> None:
        self._car_modal_emblem = ""
        self._refresh_car_modal_emblem_preview()

    def save_car(self) -> None:
        name = self.car_name_input.text().strip()
        if not name:
            self.show_toast("Add meg az autó nevét!", "warn")
            self.car_name_input.setFocus()
            return
        km_raw = self.car_km_input.text().strip()
        if not km_raw:
            self.show_toast("Add meg a jelenlegi km-óra állást!", "warn")
            self.car_km_input.setFocus()
            return

        data = {
            "name": name,
            "engine": self.car_engine_input.text().strip(),
            "plate": self.car_plate_input.text().strip().upper(),
            "km": parse_nonneg_int(km_raw, 0),
            "motExpiry": self.car_mot_date.date().toString("yyyy-MM-dd") if self.car_mot_has_date.isChecked() else "",
            "emblem": self._car_modal_emblem,
        }

        if self._car_edit_id:
            for v in self.db["vehicles"]:
                if v["id"] == self._car_edit_id:
                    v.update(data)
            self.show_toast("Autó adatai frissítve")
        else:
            new_car = {"id": f"car_{int(time.time() * 1000)}", **data}
            self.db["vehicles"].append(new_car)
            self.db["activeVehicleId"] = new_car["id"]
            self.show_toast("Új autó hozzáadva")

        self._oil_km_edited = False
        self.save_db()
        self.car_modal.close_sheet()
        self.render_all()

    def open_timing_modal(self) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            self.open_car_modal(None)
            return
        self.tim_date.setDate(QDate.currentDate())
        self.tim_km.setText(str(veh.get("km", 0)))
        self.tim_cost.setText("0")
        self.tim_note.clear()
        self.timing_modal.open_sheet()

    def save_timing_entry(self) -> None:
        veh = self.get_active_vehicle()
        if not veh:
            return
        km_raw = self.tim_km.text().strip()
        if not km_raw:
            self.show_toast("Add meg a km-óra állást!", "warn")
            self.tim_km.setFocus()
            return

        km = parse_nonneg_int(km_raw, 0)
        entry = {
            "id": self._next_entry_id(),
            "vehicleId": veh["id"],
            "date": self.tim_date.date().toString("yyyy-MM-dd"),
            "km": km,
            "title": "Vezérléscsere",
            "category": "timing",
            "cost": parse_nonneg_int(self.tim_cost.text(), 0),
            "note": self.tim_note.text().strip(),
        }
        self.db["entries"].insert(0, entry)
        if km > int(veh.get("km") or 0):
            veh["km"] = km
            self._oil_km_edited = False
        self.save_db()
        self.timing_modal.close_sheet()
        self.render_all()
        self.check_and_notify(veh)
        self.show_toast("Vezérléscsere mentve")

    def delete_entry(self, entry_id: int) -> None:
        self.db["entries"] = [e for e in self.db["entries"] if e.get("id") != entry_id]
        self.save_db()
        self.render_all()
        self.show_toast("Bejegyzés törölve", "warn")


# ==============================================================================
# SÖTÉT ELTÁVOLÍTÓ ABLAK (--uninstall)
# ==============================================================================

class DarkUninstallerDialog(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} – Eltávolítás")
        self.setWindowIcon(load_app_icon())
        self.setFixedSize(460, 290)
        set_windows_app_id_and_dark_bar(self)

        root = QWidget()
        root.setObjectName("uninstRoot")
        root.setStyleSheet(
            f"#uninstRoot {{ background-color: #0f1115; font-family: '{sans_family()}'; color: #f1f5f9; }}"
        )
        self.setCentralWidget(root)

        lay = QVBoxLayout(root)
        lay.setContentsMargins(24, 22, 24, 22)
        lay.setSpacing(14)

        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        ico = QLabel()
        ico.setFixedSize(44, 44)
        png = find_app_icon_png()
        if png:
            pm = QPixmap(png)
            if not pm.isNull():
                ico.setPixmap(pm.scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        hdr.addWidget(ico)

        ht = QVBoxLayout()
        ht.setSpacing(2)
        t = QLabel("Szervizcheck eltávolítása")
        t.setStyleSheet("font-size: 17px; font-weight: 800; color: #f1f5f9;")
        s = QLabel(f"Telepítési mappa: {APP_DIR}")
        s.setWordWrap(True)
        s.setStyleSheet(f"font-family: '{mono_family()}'; font-size: 10.5px; color: #94a3b8;")
        ht.addWidget(t)
        ht.addWidget(s)
        hdr.addLayout(ht, 1)
        lay.addLayout(hdr)

        desc = QLabel(
            "Eltávolítja a Szervizcheck alkalmazást, az Asztali és Start menü parancsikonokat, "
            "valamint a Windows regisztrációs bejegyzést."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 12.5px; color: #cbd5e1;")
        lay.addWidget(desc)

        self.keep_data_chk = CheckPill("Mentett szervizadatok megtartása (ajánlott)", checked=True)
        lay.addWidget(self.keep_data_chk)

        lay.addStretch(1)

        btns = QHBoxLayout()
        btns.setSpacing(10)
        cancel_btn = make_button("Mégse", variant="default")
        cancel_btn.clicked.connect(self.close)
        uninst_btn = make_button("Eltávolítás", variant="red")
        uninst_btn.clicked.connect(self._run_uninstall)
        btns.addWidget(cancel_btn, 1)
        btns.addWidget(uninst_btn, 1)
        lay.addLayout(btns)

    def _run_uninstall(self) -> None:
        import shutil
        import subprocess
        import winreg

        # 1. Parancsikonok törlése (normál és OneDrive Asztal + Start menü)
        desk_candidates = {
            os.path.join(os.path.expanduser("~"), "Desktop"),
            os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop"),
        }
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if res.stdout and res.stdout.strip():
                desk_candidates.add(res.stdout.strip())
        except Exception:
            pass
        for d in desk_candidates:
            lnk = os.path.join(d, f"{APP_NAME}.lnk")
            try:
                if os.path.exists(lnk):
                    os.remove(lnk)
            except OSError:
                pass
        start_dir = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", APP_NAME)
        try:
            if os.path.isdir(start_dir):
                shutil.rmtree(start_dir, ignore_errors=True)
        except OSError:
            pass

        # 2. Windows Uninstall kulcs törlése
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Szervizcheck")
        except OSError:
            pass

        # 3. Opcionálisan felhasználói adatok törlése
        if not self.keep_data_chk.isChecked():
            data_dir = os.path.dirname(get_default_data_file())
            try:
                if os.path.isdir(data_dir) and os.path.basename(data_dir).lower() == "szervizcheck":
                    shutil.rmtree(data_dir, ignore_errors=True)
            except OSError:
                pass

        # 4. Telepített mappa késleltetett törlése (kilépés után, ha fagyasztott EXE)
        if getattr(sys, "frozen", False):
            target = APP_DIR
            cmd = f'ping 127.0.0.1 -n 3 >nul & rmdir /s /q "{target}"'
            try:
                subprocess.Popen(
                    ["cmd", "/c", cmd],
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except Exception:
                pass
        self.close()


# ==============================================================================
# BELÉPÉSI PONT
# ==============================================================================

def main() -> int:
    set_windows_app_id_and_dark_bar()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(load_app_icon())
    if "--uninstall" in sys.argv:
        dlg = DarkUninstallerDialog()
        dlg.show()
        return app.exec()
    window = SzervizcheckApp()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
