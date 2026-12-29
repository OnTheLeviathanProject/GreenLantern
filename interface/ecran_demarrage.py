"""Écran de démarrage animé (splash screen) et emblème de l'application.

L'emblème est dessiné entièrement en code sur un Canvas Tkinter (aucune image externe) :
un anneau qui se trace, trois barres de notes qui montent, puis une étincelle qui s'allume
au sommet de la plus haute barre : la progression de l'étudiant qui « s'éclaire ».
"""
from __future__ import annotations

import math
import os
import time
import tkinter as tk
import tkinter.font as tkfont

RESSOURCES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ressources")

# palette « crème » (fond chaud, ni blanc pur ni gris)
CREME = "#F4F0E8"
CREME_FONCE = "#EAE2D6"
BORDURE = "#E3D7C8"
TERRE = "#B4532A"        # terre cuite
NUIT = "#1C2541"         # bleu nuit
SAUGE = "#2F855A"        # vert sauge
SAUGE_CLAIR = "#E4EFE7"
TEXTE_DOUX = "#6B6358"
LOGO_NUIT = "#074667"    # couleurs reprises du logo de l'application
LOGO_BLEU = "#0379B6"
LOGO_CLAIR = "#9FCCE3"


def chargerImage(nom: str) -> tk.PhotoImage | None:
    """Charge une image PNG du dossier ressources (None si elle manque ou ne peut pas être lue)."""
    try:
        return tk.PhotoImage(file=os.path.join(RESSOURCES, nom))
    except (tk.TclError, OSError):
        return None

DUREE = 1.9              # secondes d'animation (court : l'écran ne doit pas faire attendre)
TENUE = 0.25             # pause finale avant fondu
FONDU = 0.22


def _hex(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def melange(c1: str, c2: str, t: float) -> str:
    """Couleur intermédiaire entre c1 et c2 (t de 0 à 1)."""
    t = max(0.0, min(1.0, t))
    a, b = _hex(c1), _hex(c2)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def sortie(t: float) -> float:
    """Courbe d'accélération « ease-out cubic » (démarrage vif, arrivée douce)."""
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def rebond(t: float) -> float:
    """« ease-out back » : léger dépassement puis retour (effet ressort)."""
    t = max(0.0, min(1.0, t))
    s = 1.70158
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def phase(t: float, debut: float, fin: float) -> float:
    """Avancement (0→1) d'une étape qui se déroule entre debut et fin (en fraction de l'animation)."""
    return max(0.0, min(1.0, (t - debut) / (fin - debut)))


def dessinerEmbleme(cv: tk.Canvas, cx: float, cy: float, r: float, t: float = 1.0, fond: str = CREME,
                    tag: str = "embleme") -> None:
    """Dessine l'emblème à l'instant t (0 = rien, 1 = complet)."""
    cv.delete(tag)
    # 1. anneau qui se trace (0 → 40 %)
    a = sortie(phase(t, 0.0, 0.40))
    ep = max(2, r * 0.075)
    cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=melange(fond, CREME_FONCE, a), width=ep, tags=tag)
    if a > 0:
        cv.create_arc(cx - r, cy - r, cx + r, cy + r, start=90, extent=-359.9 * a, style="arc",
                      outline=TERRE, width=ep, tags=tag)
    # 2. trois barres qui montent (25 % → 70 %), décalées
    largeur = r * 0.26
    ecart = r * 0.12
    base = cy + r * 0.42
    hauteurs = (0.36, 0.56, 0.78)
    couleurs = (NUIT, TERRE, SAUGE)
    x0 = cx - (3 * largeur + 2 * ecart) / 2
    sommet = None
    for i, (h, c) in enumerate(zip(hauteurs, couleurs)):
        p = rebond(phase(t, 0.25 + i * 0.08, 0.55 + i * 0.08))
        hh = r * h * p
        xa = x0 + i * (largeur + ecart)
        if hh > 1:
            cv.create_rectangle(xa, base - hh, xa + largeur, base, fill=c, width=0, tags=tag)
            # coin supérieur arrondi (demi-disque)
            cv.create_oval(xa, base - hh - largeur / 2, xa + largeur, base - hh + largeur / 2, fill=c, width=0,
                           tags=tag)
        if i == 2:
            sommet = (xa + largeur / 2, base - r * h - largeur / 2)
    # 3. étincelle au sommet de la plus haute barre (65 % → 100 %) + onde lumineuse
    e = phase(t, 0.65, 1.0)
    if e > 0 and sommet:
        sx, sy = sommet[0], sommet[1] - r * 0.16
        onde = sortie(phase(t, 0.70, 1.0))
        if onde < 1:
            ro = r * (0.12 + 0.45 * onde)
            cv.create_oval(sx - ro, sy - ro, sx + ro, sy + ro, outline=melange(SAUGE, fond, onde), width=2,
                           tags=tag)
        k = rebond(e) * r * 0.16
        pts = []
        for j in range(8):                     # étoile à 4 branches
            ang = math.pi / 2 + j * math.pi / 4
            rr = k if j % 2 == 0 else k * 0.38
            pts += [sx + rr * math.cos(ang), sy - rr * math.sin(ang)]
        cv.create_polygon(pts, fill=melange(fond, "#E9A23B", e), outline="", tags=tag)


class EcranDemarrage(tk.Toplevel):
    """Splash screen sans bordure : logo révélé et entouré d'un anneau qui se trace, étincelle,
    titre lettre par lettre, barre de chargement. Un clic ou une touche le passe ; il dure ~2 s.
    """

    ETAPES = ("Chargement des étudiants…", "Calcul des moyennes…", "Préparation de l'interface…", "Prêt")

    def __init__(self, racine: tk.Tk, titre: str, sousTitre: str, famille: str = "TkDefaultFont"):
        super().__init__(racine)
        self.titre, self.sousTitre, self.famille = titre.upper(), sousTitre.upper(), famille
        self.overrideredirect(True)
        self.configure(bg=CREME)
        ech = max(1.0, tkfont.Font(family=famille, size=10).metrics("linespace") / 17)
        self.ech = ech
        self.W, self.H = int(600 * ech), int(470 * ech)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{self.W}x{self.H}+{(sw - self.W) // 2}+{(sh - self.H) // 3}")
        self.cv = tk.Canvas(self, width=self.W, height=self.H, bg=CREME, highlightthickness=1,
                            highlightbackground=BORDURE, highlightcolor=BORDURE)
        self.cv.pack(fill="both", expand=True)
        self.logo = chargerImage("icone_240.png" if ech >= 1.4 else "icone_160.png")
        self.fTitre = tkfont.Font(family=famille, size=17, weight="bold")
        self.fSous = tkfont.Font(family=famille, size=11)
        self.fPetit = tkfont.Font(family=famille, size=9, weight="bold")
        self._alpha(0.0)
        self.bind("<Button-1>", lambda _e: self.fermer())
        self.bind("<Key>", lambda _e: self.fermer())
        self.lift()
        self.attributes("-topmost", True)
        self.focus_force()
        self.debut = time.perf_counter()
        self._ferme = False
        self._image()

    def _alpha(self, a: float) -> None:
        try:                                   # transparence : dépend du gestionnaire de fenêtres
            self.attributes("-alpha", a)
        except tk.TclError:
            pass

    def _image(self) -> None:
        if self._ferme:
            return
        dt = time.perf_counter() - self.debut
        t = min(1.0, dt / DUREE)
        cv, W, H, e = self.cv, self.W, self.H, self.ech
        cv.delete("all")
        cx, cy = W / 2, H * 0.36
        cote = self.logo.width() if self.logo else 120 * e
        r = cote * 0.74                        # rayon de l'anneau autour du logo
        # halo doux
        h = sortie(phase(t, 0.0, 0.5))
        for i, c in enumerate((melange(CREME, "#EEE7DB", h), melange(CREME, "#E9E0D1", h))):
            rr = r * (1.45 - 0.22 * i)
            cv.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=c, width=0)
        # anneau qui se trace autour du logo (0 → 45 %)
        a = sortie(phase(t, 0.0, 0.45))
        if a > 0:
            cv.create_arc(cx - r, cy - r, cx + r, cy + r, start=90, extent=-359.9 * a, style="arc",
                          outline=LOGO_BLEU, width=max(2, 4 * e))
            ang = math.radians(90 - 359.9 * a)  # tête lumineuse de l'anneau
            hx, hy = cx + r * math.cos(ang), cy - r * math.sin(ang)
            k = 5 * e * (1 - phase(t, 0.42, 0.5))
            if k > 0.5:
                cv.create_oval(hx - k, hy - k, hx + k, hy + k, fill=LOGO_CLAIR, width=0)
        # logo : montée + révélation de haut en bas (15 % → 60 %)
        p = sortie(phase(t, 0.15, 0.60))
        if p > 0:
            dy = 18 * e * (1 - p)
            if self.logo:
                cv.create_image(cx, cy + dy, image=self.logo)
            else:
                dessinerEmbleme(cv, cx, cy + dy, cote / 2, 1.0, fond=CREME)
            haut = cy + dy - cote / 2 + cote * p
            if p < 1:                          # cache qui se retire
                cv.create_rectangle(cx - cote / 2 - 2, haut, cx + cote / 2 + 2, cy + dy + cote / 2 + 2,
                                    fill=melange(CREME, "#E9E0D1", h), width=0)
        # étincelle au coin du logo + onde (65 % → 100 %)
        s_ = phase(t, 0.62, 1.0)
        if s_ > 0:
            sx, sy = cx + cote * 0.46, cy - cote * 0.46
            onde = sortie(phase(t, 0.66, 1.0))
            if onde < 1:
                ro = cote * (0.06 + 0.22 * onde)
                cv.create_oval(sx - ro, sy - ro, sx + ro, sy + ro, outline=melange(LOGO_BLEU, CREME, onde),
                               width=2)
            k = rebond(s_) * cote * 0.09
            pts = []
            for j in range(8):
                ang = math.pi / 2 + j * math.pi / 4
                rr = k if j % 2 == 0 else k * 0.36
                pts += [sx + rr * math.cos(ang), sy - rr * math.sin(ang)]
            cv.create_polygon(pts, fill=melange(CREME, "#E9A23B", s_), outline="")
        # titre lettre par lettre (40 % → 85 %), comme le logo : majuscules bleu nuit
        y = cy + r + 34 * e
        total = self.fTitre.measure(self.titre)
        x = W / 2 - total / 2
        n = len(self.titre)
        for i, ch in enumerate(self.titre):
            q = sortie(phase(t, 0.40 + 0.35 * i / max(1, n), 0.55 + 0.35 * i / max(1, n)))
            cv.create_text(x, y + 8 * e * (1 - q), text=ch, anchor="w", font=self.fTitre,
                           fill=melange(CREME, LOGO_NUIT, q))
            x += self.fTitre.measure(ch)
        cv.create_text(W / 2, y + 28 * e, text=self.sousTitre, font=self.fSous,
                       fill=melange(CREME, LOGO_BLEU, phase(t, 0.6, 0.9)))
        # barre de progression + étape
        bx, by, bl = W * 0.32, H * 0.89, W * 0.36
        cv.create_line(bx, by, bx + bl, by, fill=CREME_FONCE, width=3 * e, capstyle="round")
        cv.create_line(bx, by, bx + bl * max(0.01, sortie(t)), by, fill=LOGO_BLEU, width=3 * e, capstyle="round")
        etape = self.ETAPES[min(len(self.ETAPES) - 1, int(t * len(self.ETAPES)))]
        cv.create_text(W / 2, by + 16 * e, text=etape.upper(), font=self.fPetit, fill=TEXTE_DOUX)
        # fondus
        if dt < FONDU:
            self._alpha(dt / FONDU)
        elif dt < DUREE + TENUE:
            self._alpha(1.0)
        elif dt < DUREE + TENUE + FONDU:
            self._alpha(1 - (dt - DUREE - TENUE) / FONDU)
        else:
            self.fermer()
            return
        self.after(16, self._image)            # ~60 images par seconde

    def fermer(self) -> None:
        if not self._ferme:
            self._ferme = True
            self.destroy()
