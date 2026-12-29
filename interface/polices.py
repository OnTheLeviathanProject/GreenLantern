"""Polices embarquées : Plus Jakarta Sans (titres, onglets), Inter à chiffres tabulaires (tableaux,
formulaires) et JetBrains Mono (matricules).

Tkinter ne sait pas charger un fichier de police directement. On rend donc les polices du dossier
ressources/polices visibles par le système AVANT de créer la fenêtre Tk :
  - Windows : AddFontResourceEx (police privée au programme, rien n'est installé) ;
  - Linux   : configuration fontconfig temporaire qui ajoute ce dossier (rien n'est copié) ;
  - macOS   : CoreText (CTFontManagerRegisterFontsForURL), si disponible.
Si l'enregistrement échoue, l'application garde la meilleure police déjà installée.
"""
from __future__ import annotations

import os
import sys
import tempfile

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ressources", "polices")
POLICE_TITRE = "Plus Jakarta Sans"
POLICE_TEXTE = "Inter Tabulaire"     # Inter dont les chiffres ont tous la même largeur (colonnes alignées)
POLICE_MONO = "JetBrains Mono"


def _fichiers() -> list[str]:
    try:
        return [os.path.join(DOSSIER, f) for f in sorted(os.listdir(DOSSIER)) if f.lower().endswith(".ttf")]
    except OSError:
        return []


def _windows(fichiers: list[str]) -> None:
    import ctypes
    FR_PRIVATE = 0x10
    for f in fichiers:
        ctypes.windll.gdi32.AddFontResourceExW(f, FR_PRIVATE, 0)


def _linux(fichiers: list[str]) -> None:
    if not fichiers or os.environ.get("GESTIONNOTES_POLICES") == "1":
        return
    systeme = os.environ.get("FONTCONFIG_FILE", "/etc/fonts/fonts.conf")
    conf = ('<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
            f'  <include ignore_missing="yes">{systeme}</include>\n'
            f'  <dir>{DOSSIER}</dir>\n</fontconfig>\n')
    chemin = os.path.join(tempfile.gettempdir(), f"gestionnotes-fonts-{os.getuid()}.conf")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(conf)
    os.environ["FONTCONFIG_FILE"] = chemin
    os.environ["GESTIONNOTES_POLICES"] = "1"


def _macos(fichiers: list[str]) -> None:
    import ctypes
    import ctypes.util
    ct = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreText"))
    cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation"))
    cf.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
    cf.CFURLCreateFromFileSystemRepresentation.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long,
                                                          ctypes.c_bool]
    ct.CTFontManagerRegisterFontsForURL.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    for f in fichiers:
        b = f.encode("utf-8")
        url = cf.CFURLCreateFromFileSystemRepresentation(None, b, len(b), False)
        ct.CTFontManagerRegisterFontsForURL(url, 1, None)   # 1 = portée « processus »


def enregistrerPolices() -> None:
    """À appeler une fois, avant tk.Tk()."""
    fichiers = _fichiers()
    if not fichiers:
        return
    try:
        if sys.platform.startswith("win"):
            _windows(fichiers)
        elif sys.platform == "darwin":
            _macos(fichiers)
        else:
            _linux(fichiers)
    except Exception:          # la police n'est qu'un confort : ne jamais empêcher le démarrage
        pass
