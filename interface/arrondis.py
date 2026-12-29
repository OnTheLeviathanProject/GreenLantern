"""Coins arrondis pour les widgets ttk.

Tkinter dessine des angles droits. ttk permet cependant de remplacer le fond d'un widget par une image
découpée en 9 morceaux (les 4 coins restent intacts, les bords et le centre s'étirent) : c'est ce qui
donne des cartes, des champs, des listes et des boutons arrondis, à toutes les tailles.
Les images (PNG) sont dans ressources/ui, en taille normale et en @2x pour les écrans haute résolution.

Performance : Tk remplit le centre et les bords en RÉPÉTANT les pixels de l'image. Avec un centre de
quelques pixels, une grande carte demandait des milliers de copies à chaque affichage (jusqu'à 2 s par
changement d'onglet). Les images ont donc un grand centre (160 à 512 px), et l'élément déclare une
petite taille minimale (width/height) pour que ce grand centre n'agrandisse pas les widgets.
"""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ressources", "ui")
RAYONS = {"carte": 10, "champ_recherche": 10}   # rayon en px de maquette ; 8 par défaut
_images: dict[str, tk.PhotoImage] = {}           # garder une référence, sinon Tk efface les images


def _img(nom: str, double: bool) -> tk.PhotoImage:
    cle = f"{nom}{'@2x' if double else ''}"
    if cle not in _images:
        _images[cle] = tk.PhotoImage(file=os.path.join(DOSSIER, cle + ".png"))
    return _images[cle]


def installer(style: ttk.Style, echelle: float, couleurs: dict[str, str]) -> bool:
    """Crée les éléments arrondis et les applique aux styles. Renvoie False si les images manquent."""
    double = echelle >= 1.5
    k = 2 if double else 1

    def bord(nom: str) -> int:
        return (RAYONS.get(nom, 8) + 2) * k

    try:
        def element(nom_elem: str, base: str, *etats: tuple[str, str]):
            specs = [_img(base, double)]
            for etat, img in etats:
                specs.append((etat, _img(img, double)))
            # width/height : taille demandée minimale (sinon le widget prendrait la taille de l'image,
            # dont le grand centre ne sert qu'à accélérer l'étirement)
            mini = 2 * bord(base) + 2
            style.element_create(nom_elem, "image", *specs, border=bord(base), sticky="nsew", width=mini,
                                 height=mini)

        element("Arrondi.carte", "carte")
        element("Arrondi.info", "info")
        element("Arrondi.doux", "doux")
        element("Arrondi.recherche", "champ_recherche")
        element("Arrondi.rechercheFocus", "champ_focus")
        element("Arrondi.champ", "champ", ("invalid", "champ_erreur"), ("focus", "champ_focus"))
        element("Arrondi.champErreur", "champ_erreur")
        element("Arrondi.champDoux", "champ_doux", ("focus", "champ_focus"))
        element("Arrondi.liste", "champ", ("focus", "champ_focus"), ("active", "champ_focus"))
        element("Arrondi.bouton", "bouton", ("disabled", "bouton_desactive"), ("pressed", "bouton_presse"),
                ("active", "bouton_actif"))
        element("Arrondi.accent", "accent", ("pressed", "accent_presse"), ("active", "accent_actif"))
        element("Arrondi.bandeau", "bandeau", ("active", "bandeau_actif"))
        element("Arrondi.danger", "danger", ("disabled", "danger_desactive"), ("pressed", "danger_presse"),
                ("active", "danger_actif"))
        style.element_create("Arrondi.chevron", "image", _img("chevron", double), sticky="")
    except (tk.TclError, OSError):
        return False

    fond, page, bandeau = couleurs["blanc"], couleurs["page"], couleurs["bandeau"]
    # cartes et encarts
    for nom, elem, bg in (("Carte.TFrame", "Arrondi.carte", page), ("Info.TFrame", "Arrondi.info", page),
                          ("Doux.TFrame", "Arrondi.doux", fond), ("Recherche.TFrame", "Arrondi.recherche", fond),
                          ("RechercheFocus.TFrame", "Arrondi.rechercheFocus", fond),
                          ("CarteLogin.TFrame", "Arrondi.carte", page)):
        style.layout(nom, [(elem, {"sticky": "nsew"})])
        style.configure(nom, background=bg)
    # champs de saisie
    zone = [("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]})]
    for nom, elem in (("TEntry", "Arrondi.champ"), ("Erreur.TEntry", "Arrondi.champErreur"),
                      ("Doux.TEntry", "Arrondi.champDoux")):
        style.layout(nom, [(elem, {"sticky": "nsew", "children": zone})])
        style.configure(nom, padding=(9 * k, 4 * k), borderwidth=0)
    style.configure("Doux.TEntry", background=fond)
    # listes déroulantes
    style.layout("TCombobox", [("Arrondi.liste", {"sticky": "nsew", "children": [
        ("Arrondi.chevron", {"side": "right", "sticky": ""}),
        ("Combobox.padding", {"sticky": "nsew", "children": [("Combobox.textarea", {"sticky": "nsew"})]})]})])
    style.configure("TCombobox", padding=(9 * k, 3 * k, 6 * k, 3 * k), borderwidth=0)
    style.layout("TSpinbox", [("Arrondi.champ", {"sticky": "nsew", "children": [
        ("Spinbox.uparrow", {"side": "top", "sticky": "e"}),
        ("Spinbox.downarrow", {"side": "bottom", "sticky": "e"}),
        ("Spinbox.padding", {"sticky": "nsew", "children": [("Spinbox.textarea", {"sticky": "nsew"})]})]})])
    style.configure("TSpinbox", padding=(9 * k, 3 * k), borderwidth=0)
    # boutons
    contenu = [("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]
    for nom, elem, bg in (("TButton", "Arrondi.bouton", fond), ("Accent.TButton", "Arrondi.accent", fond),
                          ("Bandeau.TButton", "Arrondi.bandeau", bandeau), ("Danger.TButton", "Arrondi.danger", fond)):
        style.layout(nom, [(elem, {"sticky": "nsew", "children": contenu})])
        style.configure(nom, background=bg, borderwidth=0, relief="flat")
    style.map("TButton", background=[("active", fond)])
    style.map("Accent.TButton", background=[("active", fond)])
    style.map("Bandeau.TButton", background=[("active", bandeau)])
    style.map("Danger.TButton", background=[("active", fond)])
    return True
