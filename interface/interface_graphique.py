"""Couche présentation : interface graphique Tkinter.

La classe InterfaceGraphique « pilote » l'Etablissement (association du diagramme). Elle ne fait aucun
calcul elle-même : elle lit les saisies, appelle les méthodes des classes métier et affiche les résultats.
"""
from __future__ import annotations

import csv
import tkinter as tk
import tkinter.font as tkfont
from datetime import date, datetime
from tkinter import filedialog, messagebox, ttk

from interface import arrondis
from interface.polices import POLICE_MONO, POLICE_TEXTE, POLICE_TITRE, enregistrerPolices
from interface.ecran_demarrage import (BORDURE, CREME, LOGO_BLEU, LOGO_NUIT, SAUGE, SAUGE_CLAIR, TEXTE_DOUX,
                                      EcranDemarrage, chargerImage, dessinerEmbleme)
from modele import (Administrateur, Departement, DonneeInvalideErreur, DoublonErreur, Etablissement, Etudiant,
                    Evaluation, GestionNotesErreur, IntrouvableErreur, Matiere, Niveau, NoteInvalideErreur,
                    TypeEvaluation)

TITRE = "Gestion des Notes d'Étudiants"
BLEU, BLEU_FONCE, FOND, GRIS = "#0A73B8", "#0B4A6F", "#F3F5F8", "#5B6675"   # bleus du logo, fond gris clair
VERT, ORANGE, ROUGE, BLANC, BORD = "#15803D", "#B45309", "#B42318", "#FFFFFF", "#D9E0E8"
ENTETE_TABLE = "#E7F0F8"     # fond des en-têtes de tableaux
ENCRE = "#1F2937"            # texte principal (presque noir, plus doux que le noir pur)
FAMILLE = "TkDefaultFont"     # police du texte (Inter, embarquée), choisie au démarrage
FAMILLE_TITRE = "TkDefaultFont"  # titres et onglets (Plus Jakarta Sans, embarquée)
FAMILLE_MONO = "TkFixedFont"     # matricules (JetBrains Mono, embarquée)
PIXEL = 1.0                      # pixels écran pour 1 px « de maquette » (écrans haute résolution)
TAILLE_MIN = 12                  # plus petite taille de texte, en px
ECHELLE = 1.0                 # facteur d'agrandissement de l'écran (HiDPI), calculé au démarrage


def police(px: int = 13, gras: bool = False, titre: bool = False, mono: bool = False) -> tuple:
    """Police en pixels (taille négative pour Tk), jamais en dessous de 12 px."""
    famille = FAMILLE_MONO if mono else FAMILLE_TITRE if titre else FAMILLE
    taille = -round(max(TAILLE_MIN, px) * PIXEL)
    return (famille, taille, "bold") if gras else (famille, taille)


def couleurMoyenne(moy: float) -> str:
    return VERT if moy >= 14 else BLEU if moy >= 12 else ORANGE if moy >= 10 else ROUGE


def lireDate(texte: str) -> date:
    """Convertit « JJ/MM/AAAA » en date (lève GestionNotesErreur si le format est faux)."""
    try:
        return datetime.strptime(texte.strip(), "%d/%m/%Y").date()
    except ValueError:
        raise GestionNotesErreur("Date attendue au format JJ/MM/AAAA.") from None


def appreciation(moy: float) -> str:
    if moy >= 16:
        return "Très bien"
    if moy >= 14:
        return "Bien"
    if moy >= 12:
        return "Assez bien"
    if moy >= 10:
        return "Passable"
    return "Insuffisant"


# =============================================================================== widgets utilitaires
class _ArbreDouble:
    """Deux Treeview collés qui se comportent comme un seul tableau.

    Tkinter n'autorise qu'une police par Treeview : la colonne « Matricule » est donc un Treeview à part,
    en JetBrains Mono, synchronisé avec le reste (lignes, sélection, défilement, tri).
    """

    def __init__(self, gauche: ttk.Treeview, droite: ttk.Treeview, col0: str):
        self.g, self.d, self.col0 = gauche, droite, col0
        self._sync = False
        gauche.bind("<<TreeviewSelect>>", lambda _e: self._copier(gauche, droite), add="+")
        droite.bind("<<TreeviewSelect>>", lambda _e: self._copier(droite, gauche), add="+")

    def _copier(self, src, dst):
        if self._sync:
            return
        sel = src.selection()
        if tuple(dst.selection()) != tuple(sel):
            self._sync = True
            try:
                dst.selection_set(sel)
            finally:
                self.g.after_idle(lambda: setattr(self, "_sync", False))

    def insert(self, parent, index, iid=None, values=(), tags=()):
        iid = self.d.insert(parent, index, iid=iid, values=tuple(values)[1:], tags=tags)
        self.g.insert(parent, index, iid=iid, values=tuple(values)[:1], tags=tags)
        return iid

    def delete(self, *ids):
        self.g.delete(*ids)
        self.d.delete(*ids)

    def get_children(self, item=""):
        return self.d.get_children(item)

    def selection(self):
        return self.d.selection()

    def selection_set(self, *ids):
        self.d.selection_set(*ids)
        self.g.selection_set(*ids)

    def exists(self, iid):
        return self.d.exists(iid)

    def see(self, iid):
        self.d.see(iid)
        self.g.see(iid)

    def set(self, iid, col):
        return self.g.set(iid, col) if col == self.col0 else self.d.set(iid, col)

    def move(self, iid, parent, index):
        self.g.move(iid, parent, index)
        self.d.move(iid, parent, index)

    def item(self, iid, option=None, **kw):
        if kw:
            self.g.item(iid, **kw)
            return self.d.item(iid, **kw)
        if option == "values":
            return tuple(self.g.item(iid, "values")) + tuple(self.d.item(iid, "values"))
        return self.d.item(iid, option)

    def bind(self, seq, fn, add=None):
        return self.d.bind(seq, fn, add)

    def heading(self, col, **kw):
        return (self.g if col == self.col0 else self.d).heading(col, **kw)

    def tag_configure(self, *a, **kw):
        self.g.tag_configure(*a, **kw)
        return self.d.tag_configure(*a, **kw)


A_DROITE = {"Note", "Moyenne", "Moyenne /20", "Moy. gén.", "Moy. matière", "Saisie le", "Naissance", "< 10"}
AU_CENTRE = {"Groupe", "Niveau", "Rang", "Type", "Appréciation"}


class Tableau(ttk.Frame):
    """Tableau (Treeview) : en-têtes cliquables pour trier, chiffres alignés à droite,
    matricules en police à chasse fixe, barre de défilement."""

    def __init__(self, parent, colonnes: list[tuple[str, str, int]], hauteur: int = 12):
        super().__init__(parent, style="Carte.TFrame")
        self.colonnes = colonnes
        self._sens = {}
        mono = colonnes and colonnes[0][1] == "Matricule"
        sb = ttk.Scrollbar(self, orient="vertical")
        cles = [c[0] for c in colonnes]
        if mono:
            g = ttk.Treeview(self, columns=cles[:1], show="headings", height=hauteur, style="Mono.Treeview",
                             selectmode="browse")
            d = ttk.Treeview(self, columns=cles[1:], show="headings", height=hauteur, selectmode="browse")
            arbres = (g, d)

            def defiler(*args):
                g.yview(*args)
                d.yview(*args)

            def suivre(source, autre):
                def f(premier, dernier):
                    sb.set(premier, dernier)
                    autre.yview_moveto(premier)
                return f
            g.configure(yscrollcommand=suivre(g, d))
            d.configure(yscrollcommand=suivre(d, g))
            sb.configure(command=defiler)
            g.pack(side="left", fill="y")
            d.pack(side="left", fill="both", expand=True)
            self.arbre = _ArbreDouble(g, d, cles[0])
        else:
            d = ttk.Treeview(self, columns=cles, show="headings", height=hauteur, selectmode="browse")
            arbres = (d,)
            d.configure(yscrollcommand=sb.set)
            sb.configure(command=d.yview)
            d.pack(side="left", fill="both", expand=True)
            self.arbre = d
        sb.pack(side="right", fill="y")
        for cle, titre, larg in colonnes:
            arbre = arbres[0] if (mono and cle == cles[0]) else arbres[-1]
            ancre = "e" if titre in A_DROITE else "center" if titre in AU_CENTRE else "w"
            arbre.heading(cle, text=titre, anchor=ancre, command=lambda c=cle: self.trier(c))
            arbre.column(cle, width=int(larg * ECHELLE), minwidth=40, anchor=ancre,
                         stretch=not (mono and cle == cles[0]))
        self.arbre.tag_configure("pair", background="#F7F9FB")
        self.arbre.tag_configure("echec", foreground=ROUGE)
        self.arbre.tag_configure("excellent", foreground=VERT)

    def trier(self, col):
        """Tri en cliquant sur l'en-tête (numérique si possible), un second clic inverse l'ordre."""
        def cle(iid):
            v = str(self.arbre.set(iid, col)).split("/")[0].replace(",", ".")
            try:
                return (0, float(v), "")
            except ValueError:
                return (1, 0.0, v.lower())
        inverse = self._sens.get(col, False)
        ids = sorted(self.arbre.get_children(), key=cle, reverse=inverse)
        for i, iid in enumerate(ids):
            self.arbre.move(iid, "", i)
            tags = [t for t in self.arbre.item(iid, "tags") if t != "pair"] + (["pair"] if i % 2 else [])
            self.arbre.item(iid, tags=tags)
        self._sens[col] = not inverse
        for c, titre, _ in self.colonnes:
            fleche = (" ▼" if inverse else " ▲") if c == col else ""
            self.arbre.heading(c, text=titre + fleche)

    def exporterCSV(self, parent, nomFichier: str) -> str | None:
        """Enregistre le contenu du tableau dans un fichier CSV (séparateur « ; », lisible par Excel/LibreOffice)."""
        chemin = filedialog.asksaveasfilename(parent=parent, defaultextension=".csv", initialfile=nomFichier,
                                              filetypes=[("Fichier CSV", "*.csv")])
        if not chemin:
            return None
        with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow([t for _, t, _ in self.colonnes])
            for iid in self.arbre.get_children():
                w.writerow(self.arbre.item(iid, "values"))
        return chemin

    def vider(self):
        self.arbre.delete(*self.arbre.get_children())

    def ajouter(self, valeurs, iid=None, echec=False, excellent=False):
        n = len(self.arbre.get_children())
        tags = ["pair"] if n % 2 else []
        if echec:
            tags.append("echec")
        elif excellent:
            tags.append("excellent")
        self.arbre.insert("", "end", iid=iid, values=valeurs, tags=tags)

    def selection(self):
        sel = self.arbre.selection()
        return sel[0] if sel else None


class SelecteurCursus(ttk.Frame):
    """Listes déroulantes en cascade : Département → Niveau → (Matière)."""

    def __init__(self, parent, etab: Etablissement, avecMatiere: bool = True, matiereOptionnelle: bool = False,
                 quandChange=None):
        super().__init__(parent)
        self.etab = etab
        self.avecMatiere = avecMatiere
        self.matiereOptionnelle = matiereOptionnelle
        self.quandChange = quandChange or (lambda: None)
        self.varDep, self.varNiv, self.varMat = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(self, text="Département", style="Champ.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 4))
        self.cbDep = ttk.Combobox(self, textvariable=self.varDep, state="readonly", width=24)
        self.cbDep.grid(row=0, column=1, padx=(0, 12))
        ttk.Label(self, text="Niveau", style="Champ.TLabel").grid(row=0, column=2, sticky="w", padx=(0, 4))
        self.cbNiv = ttk.Combobox(self, textvariable=self.varNiv, state="readonly", width=18)
        self.cbNiv.grid(row=0, column=3, padx=(0, 12))
        if avecMatiere:
            ttk.Label(self, text="Matière", style="Champ.TLabel").grid(row=0, column=4, sticky="w", padx=(0, 4))
            self.cbMat = ttk.Combobox(self, textvariable=self.varMat, state="readonly", width=28)
            self.cbMat.grid(row=0, column=5)
            self.cbMat.bind("<<ComboboxSelected>>", lambda _e: self.quandChange())
        self.cbDep.bind("<<ComboboxSelected>>", lambda _e: self._depChange())
        self.cbNiv.bind("<<ComboboxSelected>>", lambda _e: self._nivChange())
        self.rafraichir()

    def rafraichir(self):
        self._deps = self.etab.getDepartements()
        self.cbDep["values"] = [str(d) for d in self._deps]
        if self._deps and self.varDep.get() not in self.cbDep["values"]:
            self.cbDep.current(0)
        self._depChange(silencieux=True)

    def _depChange(self, silencieux=False):
        d = self.departement()
        self._nivs = d.getNiveaux() if d else []
        self.cbNiv["values"] = [str(n) for n in self._nivs]
        if self._nivs:
            self.cbNiv.current(0)
        else:
            self.varNiv.set("")
        self._nivChange(silencieux)

    def _nivChange(self, silencieux=False):
        if self.avecMatiere:
            n = self.niveau()
            self._mats = n.getMatieres() if n else []
            vals = [str(m) for m in self._mats]
            if self.matiereOptionnelle:
                vals = ["(toutes – moyenne générale)"] + vals
            self.cbMat["values"] = vals
            if vals:
                self.cbMat.current(0)
            else:
                self.varMat.set("")
        if not silencieux:
            self.quandChange()

    def departement(self) -> Departement | None:
        i = self.cbDep.current()
        return self._deps[i] if 0 <= i < len(self._deps) else None

    def niveau(self) -> Niveau | None:
        i = self.cbNiv.current()
        return self._nivs[i] if 0 <= i < len(self._nivs) else None

    def matiere(self) -> Matiere | None:
        if not self.avecMatiere:
            return None
        i = self.cbMat.current() - (1 if self.matiereOptionnelle else 0)
        return self._mats[i] if 0 <= i < len(self._mats) else None


# =============================================================================== fenêtre de connexion
class FenetreConnexion(tk.Toplevel):
    """Boîte de connexion : seul un administrateur authentifié accède à l'application."""

    BLEU_INFO, BORD_INFO, CHAMP = "#D6E8FA", "#B9D6F2", "#F7F9FB"

    def __init__(self, racine: tk.Tk, administrateurs: list[Administrateur]):
        super().__init__(racine)
        self.administrateurs = administrateurs
        self.admin: Administrateur | None = None
        self.title("Connexion — Institut IFOAD")
        self.configure(bg=FOND)
        e = ECHELLE
        W, H = int(980 * e), int(760 * e)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        W, H = min(W, int(sw * 0.9)), min(H, int(sh * 0.88))
        self.geometry(f"{W}x{H}+{(sw - W) // 2}+{(sh - H) // 3}")
        self.minsize(int(420 * e), int(560 * e))
        # bloc centré
        bloc = tk.Frame(self, bg=FOND)
        bloc.place(relx=0.5, rely=0.5, anchor="center")
        self.logo = chargerImage("icone_64.png" if e >= 1.4 else "icone_48.png")
        if self.logo:
            tk.Label(bloc, image=self.logo, bg=FOND).pack()
        tk.Label(bloc, text=TITRE, bg=FOND, fg=BLEU_FONCE, font=police(18, True, titre=True)).pack(
            pady=(int(10 * e), 0))
        tk.Label(bloc, text="Espace administrateur", bg=FOND, fg=ENCRE, font=police(12)).pack(
            pady=(int(2 * e), int(18 * e)))
        largeur = int(340 * e)
        # carte du formulaire
        carte = ttk.Frame(bloc, style="CarteLogin.TFrame", padding=(int(20 * e), int(18 * e)), width=largeur)
        carte.pack(fill="x")
        self.varId, self.varMdp = tk.StringVar(), tk.StringVar()
        eId = self._champ(carte, "IDENTIFIANT", self.varId)
        self.eMdp = self._champ(carte, "MOT DE PASSE", self.varMdp, secret=True)
        self.varVoir = tk.BooleanVar(value=False)
        tk.Checkbutton(carte, text="Afficher le mot de passe", variable=self.varVoir, command=self._basculer,
                       bg=BLANC, fg=ENCRE, activebackground=BLANC, selectcolor=BLANC, bd=0, highlightthickness=0,
                       font=police(12), anchor="w").pack(fill="x")
        self.msg = tk.Label(carte, text="", bg=BLANC, fg=ROUGE, font=police(12), anchor="w")
        self.msg.pack(fill="x", pady=(int(4 * e), 0))
        ttk.Button(carte, text="Se connecter  →", style="Accent.TButton", command=self._valider,
                   cursor="hand2").pack(fill="x", pady=(int(4 * e), 0))
        # encart « compte de démonstration »
        info = ttk.Frame(bloc, style="Info.TFrame", padding=(int(14 * e), int(10 * e)))
        info.pack(fill="x", pady=(int(18 * e), 0))
        tk.Label(info, text="Compte de démonstration", bg=self.BLEU_INFO, fg=BLEU_FONCE,
                 font=police(12, True)).pack(anchor="w")
        ligne = tk.Frame(info, bg=self.BLEU_INFO)
        ligne.pack(anchor="w", pady=(int(2 * e), 0))
        for texte, mono in (("Identifiant : ", False), ("admin", True), (" · Mot de passe : ", False),
                            ("admin123", True)):
            tk.Label(ligne, text=texte, bg=self.BLEU_INFO, fg=BLEU_FONCE, bd=0, padx=0,
                     font=police(12, mono, mono=mono)).pack(side="left")
        tk.Label(bloc, text="Institut IFOAD · Ouagadougou", bg=FOND, fg=ENCRE, font=police(12)).pack(
            pady=(int(22 * e), 0))
        carte.configure(width=largeur)
        self.bind("<Return>", lambda _e: self._valider())
        self.bind("<Escape>", lambda _e: self._annuler())
        self.protocol("WM_DELETE_WINDOW", self._annuler)
        # Pas de transient() : la fenêtre principale est cachée pendant la connexion et,
        # sous Linux, une fenêtre « transient » d'une fenêtre cachée reste invisible.
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(300, lambda: self.attributes("-topmost", False))
        eId.focus_force()
        self.grab_set()

    def _champ(self, parent, libelle: str, var: tk.StringVar, secret: bool = False) -> ttk.Entry:
        e = ECHELLE
        tk.Label(parent, text=libelle, bg=BLANC, fg=ENCRE, font=police(12, True), anchor="w").pack(fill="x")
        champ = ttk.Entry(parent, textvariable=var, show="•" if secret else "", width=34, font=police(13),
                          style="Doux.TEntry")
        champ.pack(fill="x", pady=(int(5 * e), int(12 * e)))
        return champ

    def _basculer(self):
        self.eMdp.config(show="" if self.varVoir.get() else "•")

    def _secouer(self, pas: int = 0):
        """Petite secousse horizontale de la fenêtre en cas d'erreur."""
        if pas == 0:
            self._x0, self._y0 = self.winfo_x(), self.winfo_y()
        decalages = (10, -10, 8, -8, 5, -5, 2, 0)
        if pas < len(decalages):
            self.geometry(f"+{self._x0 + decalages[pas]}+{self._y0}")
            self.after(30, lambda: self._secouer(pas + 1))

    def _valider(self):
        for a in self.administrateurs:
            if a.seConnecter(self.varId.get().strip(), self.varMdp.get()):
                self.admin = a
                self.destroy()
                return
        self.msg.config(text="Identifiant ou mot de passe incorrect.")
        self.varMdp.set("")
        self._secouer()

    def _annuler(self):
        self.admin = None
        self.destroy()


class DialogueErreur(tk.Toplevel):
    """Boîte d'erreur sobre : ce qui s'est passé, puis quoi faire. Entrée ou Échap pour fermer."""

    def __init__(self, parent: tk.Misc, titre: str, message: str, conseil: str | None = None):
        super().__init__(parent)
        self.withdraw()
        self.title(titre)
        self.configure(bg=BLANC)
        self.resizable(False, False)
        self.transient(parent)
        e = ECHELLE
        cadre = tk.Frame(self, bg=BLANC, highlightthickness=1, highlightbackground=BORD, highlightcolor=BORD)
        cadre.pack(fill="both", expand=True)
        tk.Frame(cadre, bg=ROUGE, width=max(4, int(4 * e))).pack(side="left", fill="y")
        corps = tk.Frame(cadre, bg=BLANC, padx=int(22 * e), pady=int(18 * e))
        corps.pack(side="left", fill="both", expand=True)
        tete = tk.Frame(corps, bg=BLANC)
        tete.pack(anchor="w")
        d = int(28 * e)
        pastille = tk.Canvas(tete, width=d, height=d, bg=BLANC, highlightthickness=0)
        pastille.create_oval(1, 1, d - 1, d - 1, fill="#FEE4E2", outline="")
        pastille.create_text(d / 2, d / 2, text="!", fill=ROUGE, font=police(15, True, titre=True))
        pastille.pack(side="left")
        tk.Label(tete, text=titre, bg=BLANC, fg=ENCRE, font=police(16, True, titre=True)).pack(
            side="left", padx=(int(10 * e), 0))
        largeur = int(400 * e)
        tk.Label(corps, text=message, bg=BLANC, fg=ENCRE, font=police(13), wraplength=largeur,
                 justify="left").pack(anchor="w", pady=(int(12 * e), 0))
        if conseil:
            aide = ttk.Frame(corps, style="Doux.TFrame", padding=(int(12 * e), int(9 * e)))
            aide.pack(fill="x", pady=(int(14 * e), 0))
            tk.Label(aide, text="Que faire ?", bg=FOND, fg=BLEU_FONCE, font=police(12, True)).pack(anchor="w")
            tk.Label(aide, text=conseil, bg=FOND, fg=ENCRE, font=police(12), wraplength=largeur - int(24 * e),
                     justify="left").pack(anchor="w", pady=(int(2 * e), 0))
        bouton = ttk.Button(corps, text="Compris", style="Accent.TButton", command=self.destroy, cursor="hand2")
        bouton.pack(anchor="e", pady=(int(18 * e), 0))
        self.bind("<Return>", lambda _e: self.destroy())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        self.geometry(f"+{px + max(0, (pw - w) // 2)}+{py + max(0, (ph - h) // 3)}")
        self.deiconify()
        self.lift()
        bouton.focus_set()
        try:
            self.grab_set()
        except tk.TclError:
            pass


EXPLICATIONS = {
    NoteInvalideErreur: ("Note non valide",
                         "Saisissez un nombre compris entre 0 et la note maximale de l'évaluation, avec une "
                         "virgule ou un point (par exemple 12,5)."),
    DoublonErreur: ("Déjà enregistré", "Sélectionnez l'élément existant pour le modifier, au lieu d'en créer un "
                                       "nouveau."),
    DonneeInvalideErreur: ("Donnée incorrecte", "Corrigez la valeur indiquée, puis recommencez."),
    IntrouvableErreur: ("Introuvable", "Vérifiez l'orthographe ou le matricule, puis relancez la recherche."),
}


# =============================================================================== fenêtre principale
class InterfaceGraphique:
    """Fenêtre principale à onglets (diagramme : InterfaceGraphique «Tkinter» —pilote→ Etablissement)."""

    def __init__(self, etablissement: Etablissement, administrateurs: list[Administrateur]) -> None:
        self._etablissement = etablissement
        self._administrateurs = administrateurs
        self._admin: Administrateur | None = None
        enregistrerPolices()            # polices embarquées, avant la création de la fenêtre Tk
        self.fenetre = tk.Tk()
        self.fenetre.title(f"{TITRE} – {etablissement.nom}")
        self._styles()
        sw, sh = self.fenetre.winfo_screenwidth(), self.fenetre.winfo_screenheight()
        w, h = min(int(sw * 0.9), 1600), min(int(sh * 0.88), 1000)
        self.fenetre.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 3}")
        self.fenetre.minsize(1000, 640)
        self._icones = [i for i in (chargerImage("icone_64.png"), chargerImage("icone_32.png")) if i]
        if self._icones:
            self.fenetre.iconphoto(True, *self._icones)    # icône dans la barre des tâches

    # ------------------------------------------------------------------ apparence
    def _styles(self):
        """Choisit la meilleure police installée et adapte la hauteur des lignes à l'écran (HiDPI compris)."""
        global FAMILLE, FAMILLE_TITRE, FAMILLE_MONO, ECHELLE, PIXEL
        dispo = set(tkfont.families(self.fenetre))
        FAMILLE = next((f for f in (POLICE_TEXTE, "Segoe UI", "Cantarell", "Noto Sans", "Ubuntu", "DejaVu Sans",
                                    "Helvetica") if f in dispo), "TkDefaultFont")
        FAMILLE_TITRE = POLICE_TITRE if POLICE_TITRE in dispo else FAMILLE
        FAMILLE_MONO = POLICE_MONO if POLICE_MONO in dispo else "TkFixedFont"
        PIXEL = max(1.0, self.fenetre.winfo_fpixels("1i") / 96)
        for nom in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            try:
                tkfont.nametofont(nom).configure(family=FAMILLE, size=-round(13 * PIXEL))
            except tk.TclError:
                pass
        ligne = tkfont.Font(font=police(13)).metrics("linespace")
        ECHELLE = max(1.0, ligne / 17)
        st = ttk.Style(self.fenetre)
        if "clam" in st.theme_names():
            st.theme_use("clam")
        self.fenetre.configure(bg=FOND)
        st.configure(".", font=police(13), background=BLANC, foreground=ENCRE, bordercolor=BORD,
                     lightcolor=BLANC, darkcolor=BORD, troughcolor=FOND, focuscolor=BLEU)
        # par défaut, les widgets sont posés sur des cartes blanches ; les pages sont gris clair
        st.configure("TFrame", background=BLANC)
        st.configure("Page.TFrame", background=FOND)
        st.configure("Carte.TFrame", background=BLANC)
        st.configure("TLabel", background=BLANC, foreground=ENCRE, font=police(13))
        st.configure("TRadiobutton", background=BLANC, foreground=ENCRE, font=police(13))
        st.map("TRadiobutton", background=[("active", BLANC)])
        st.configure("Section.TLabel", font=police(15, True, titre=True), foreground=BLEU_FONCE)
        st.configure("Titre.TLabel", font=police(18, True, titre=True), foreground=BLEU_FONCE)
        st.configure("Info.TLabel", foreground=GRIS, font=police(12))
        st.configure("Champ.TLabel", foreground=ENCRE, font=police(12, True))
        st.configure("Treeview", rowheight=int(ligne * 2.1), font=police(13), background=BLANC,
                     fieldbackground=BLANC, foreground=ENCRE, borderwidth=0, relief="flat")
        st.configure("Mono.Treeview", font=police(13, mono=True))
        st.configure("Treeview.Heading", font=police(12, True), background=ENTETE_TABLE, foreground=BLEU_FONCE,
                     padding=(10, int(ligne * 0.6)), relief="flat", borderwidth=0)
        st.map("Treeview", background=[("selected", BLEU_FONCE)], foreground=[("selected", BLANC)])
        st.map("Treeview.Heading", background=[("active", "#DCE9F5")])
        st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        st.layout("Mono.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        st.configure("TButton", padding=(14, int(ligne * 0.35)), background=BLANC, foreground=ENCRE,
                     bordercolor=BORD, relief="solid", borderwidth=1, font=police(12, True))
        st.map("TButton", background=[("active", "#F1F4F8")])
        st.configure("Accent.TButton", background=BLEU_FONCE, foreground=BLANC, bordercolor=BLEU_FONCE,
                     font=police(13, True))
        st.map("Accent.TButton", background=[("active", BLEU)])
        st.configure("TCombobox", padding=(8, 4), fieldbackground=BLANC, background=BLANC, arrowcolor=ENCRE,
                     bordercolor=BORD)
        st.map("TCombobox", fieldbackground=[("readonly", BLANC)], selectbackground=[("readonly", BLANC)],
               selectforeground=[("readonly", ENCRE)])
        st.configure("TEntry", padding=(8, 6), fieldbackground=BLANC, bordercolor=BORD)
        st.configure("Erreur.TEntry", padding=(8, 6), fieldbackground="#FEF3F2", bordercolor=ROUGE,
                     lightcolor=ROUGE, darkcolor=ROUGE)
        st.configure("Erreur.TLabel", foreground=ROUGE, font=police(12))
        st.configure("TSpinbox", padding=(8, 4), fieldbackground=BLANC, arrowcolor=ENCRE, bordercolor=BORD)
        st.configure("Vertical.TScrollbar", background=BLANC, troughcolor=BLANC, bordercolor=BLANC, arrowcolor=GRIS,
                     lightcolor=BLANC, darkcolor=BLANC)
        st.layout("Minimal.TNotebook.Tab", [])
        st.configure("Minimal.TNotebook", background=FOND, borderwidth=0, bordercolor=FOND, lightcolor=FOND,
                     darkcolor=FOND, tabmargins=0)
        # coins arrondis (cartes, champs, listes, boutons), comme sur les maquettes
        self._arrondi = arrondis.installer(st, PIXEL, {"blanc": BLANC, "page": FOND, "bandeau": BLEU_FONCE})
        st.configure("Accent.TButton", foreground=BLANC, font=police(13, True), padding=(16, int(ligne * 0.28)))
        st.configure("Bandeau.TButton", foreground=BLANC, font=police(12, True), padding=(14, int(ligne * 0.18)))
        st.configure("TButton", padding=(12, int(ligne * 0.22)))
        st.configure("Danger.TButton", foreground=BLANC, font=police(12, True), padding=(12, int(ligne * 0.22)))
        # bouton grisé tant que l'action n'est pas possible (aucune ligne sélectionnée, par exemple)
        st.map("TButton", foreground=[("disabled", "#98A2B3")])
        st.map("Danger.TButton", foreground=[("disabled", "#98A2B3")])

    # ------------------------------------------------------------------ méthodes du diagramme
    def lancer(self) -> None:
        """Écran de démarrage, puis connexion, puis fenêtre principale."""
        self.fenetre.withdraw()
        accueil = EcranDemarrage(self.fenetre, TITRE, f"{self._etablissement.nom} · Espace administrateur",
                                 FAMILLE_TITRE)
        self.fenetre.wait_window(accueil)
        connexion = FenetreConnexion(self.fenetre, self._administrateurs)
        self.fenetre.wait_window(connexion)
        if connexion.admin is None:
            self.fenetre.destroy()
            return
        self._admin = connexion.admin
        self._construire()
        self.fenetre.deiconify()
        self.fenetre.mainloop()

    def afficherSaisieNotes(self) -> None:
        self.onglets.select(self.ongSaisie)

    def afficherMoyennes(self) -> None:
        self.onglets.select(self.ongMoyennes)
        self._calculerMoyennes()

    def afficherRecherche(self) -> None:
        self.onglets.select(self.ongRecherche)

    def afficherMessage(self, texte: str, erreur: bool = False, titre: str | None = None,
                        conseil: str | None = None) -> None:
        """Affiche un message dans la barre d'état ; une erreur ouvre aussi une boîte qui dit quoi faire."""
        self.etat.config(text=texte, fg=ROUGE if erreur else VERT)
        if erreur:
            DialogueErreur(self.fenetre, titre or "Action impossible", texte, conseil)

    # ------------------------------------------------------------------ construction
    def _construire(self):
        e = ECHELLE
        marge = int(16 * e)
        # bandeau
        bandeau = tk.Frame(self.fenetre, bg=BLEU_FONCE, padx=marge, pady=int(12 * e))
        bandeau.pack(fill="x")
        self.logoBandeau = chargerImage("icone_48.png" if ECHELLE >= 1.4 else "icone_32.png")
        if self.logoBandeau:
            tk.Label(bandeau, image=self.logoBandeau, bg=BLEU_FONCE).pack(side="left")
        textes = tk.Frame(bandeau, bg=BLEU_FONCE, padx=int(12 * e))
        textes.pack(side="left")
        tk.Label(textes, text=TITRE, bg=BLEU_FONCE, fg=BLANC, font=police(18, True, titre=True)).pack(anchor="w")
        lieu = f"{self._etablissement.nom} · {self._etablissement.ville}" if self._etablissement.ville \
            else self._etablissement.nom
        tk.Label(textes, text=lieu, bg=BLEU_FONCE, fg="#BFD7EA", font=police(12)).pack(anchor="w")
        ttk.Button(bandeau, text="Déconnexion", style="Bandeau.TButton", command=self._deconnexion,
                   cursor="hand2").pack(side="right", padx=(int(16 * e), 0))
        self.lblUtilisateur = tk.Label(bandeau, bg=BLEU_FONCE, fg=BLANC, font=police(12), justify="right")
        self.lblUtilisateur.pack(side="right")
        self._majUtilisateur()
        # barre d'onglets
        barreOnglets = tk.Frame(self.fenetre, bg=BLANC, padx=marge)
        barreOnglets.pack(fill="x")
        tk.Frame(self.fenetre, bg=BORD, height=1).pack(fill="x")
        # barre d'état
        etat = tk.Frame(self.fenetre, bg=BLANC, highlightthickness=1, highlightbackground=BORD, highlightcolor=BORD)
        etat.pack(fill="x", side="bottom")
        self.etat = tk.Label(etat, text="Prêt.", bg=BLANC, fg=GRIS, font=police(12), anchor="w", padx=marge,
                             pady=int(6 * e))
        self.etat.pack(side="left", fill="x", expand=True)
        tk.Label(etat, text="Données en mémoire (non persistantes)", bg=BLANC, fg=GRIS, font=police(12),
                 padx=marge).pack(side="right")
        self.onglets = ttk.Notebook(self.fenetre, style="Minimal.TNotebook")
        self.onglets.pack(fill="both", expand=True, padx=marge, pady=marge)
        pages = []
        for nom in ("ongBord", "ongSaisie", "ongEtudiants", "ongCoef", "ongMoyennes", "ongRecherche"):
            page = ttk.Frame(self.onglets, style="Page.TFrame")
            setattr(self, nom, page)
            pages.append(page)
        self._liens = {}
        for f, t in zip(pages, ("Tableau de bord", "Saisie des notes", "Étudiants", "Coefficients", "Moyennes",
                                "Recherche")):
            self.onglets.add(f, text=t)
            item = tk.Frame(barreOnglets, bg=BLANC, cursor="hand2")
            item.pack(side="left")
            lbl = tk.Label(item, text=t, bg=BLANC, fg=ENCRE, font=police(13, titre=True), cursor="hand2",
                           padx=int(12 * e), pady=int(10 * e))
            lbl.pack()
            trait = tk.Frame(item, bg=BLANC, height=max(2, int(2 * e)))
            trait.pack(fill="x")
            for w in (item, lbl):
                w.bind("<Button-1>", lambda _e, cible=f: self.onglets.select(cible))
            self._liens[str(f)] = (lbl, trait)
        self._ongletTableauDeBord()
        self._ongletSaisie()
        self._ongletEtudiants()
        self._ongletCoefficients()
        self._ongletMoyennes()
        self._ongletRecherche()
        self.onglets.bind("<<NotebookTabChanged>>", lambda _e: (self._majNavigation(), self._ongletChange()))
        self._majNavigation()

    def _majNavigation(self):
        courant = self.onglets.select()
        for cle, (lbl, trait) in self._liens.items():
            actif = cle == courant
            lbl.config(fg=BLEU if actif else ENCRE)
            trait.config(bg=BLEU if actif else BLANC)

    def _cadre(self, parent, titre: str | None = None, interieur: bool = True, **placement) -> ttk.Frame:
        """Carte blanche bordée d'un trait fin ; renvoie le cadre intérieur où poser les widgets."""
        e = ECHELLE
        marge = int(5 * PIXEL)                    # laisse voir les coins arrondis de la carte
        carte = ttk.Frame(parent, style="Carte.TFrame", padding=marge)
        carte.pack(**placement)
        dedans = ttk.Frame(carte, padding=(int(10 * e), int(8 * e)) if interieur else 0)
        dedans.pack(fill="both", expand=True)
        if titre:
            ttk.Label(dedans, text=titre, style="Section.TLabel").pack(anchor="w", pady=(0, int(10 * e)))
        return dedans

    def _majUtilisateur(self):
        self.lblUtilisateur.config(text=f"Connecté : {self._admin.getNomComplet()}\nAdministrateur "
                                        f"({self._admin.identifiant})")

    def _deconnexion(self):
        if not messagebox.askyesno(TITRE, "Se déconnecter ?", parent=self.fenetre):
            return
        self.fenetre.withdraw()
        connexion = FenetreConnexion(self.fenetre, self._administrateurs)
        self.fenetre.wait_window(connexion)
        if connexion.admin is None:
            self.fenetre.destroy()
            return
        self._admin = connexion.admin
        self._majUtilisateur()
        self.fenetre.deiconify()
        self.afficherMessage(f"Bienvenue, {self._admin.getNomComplet()}.")

    # ================================================================== onglet 0 : tableau de bord
    def _ongletTableauDeBord(self):
        f = self.ongBord
        e = ECHELLE
        self.cartes = tk.Frame(f, bg=FOND)
        self.cartes.pack(fill="x")
        bas = ttk.Frame(f, style="Page.TFrame")
        bas.pack(fill="both", expand=True, pady=(int(16 * e), 0))
        gauche = self._cadre(bas, "Moyenne par matière", side="left", fill="both", expand=True)
        self.graphique = tk.Canvas(gauche, bg=BLANC, highlightthickness=0)
        self.graphique.pack(fill="both", expand=True)
        self.graphique.bind("<Configure>", lambda _e: self._dessinerGraphique())
        droite = ttk.Frame(bas, style="Page.TFrame")
        droite.pack(side="left", fill="both", padx=(int(16 * e), 0))
        top = self._cadre(droite, "Meilleures moyennes", fill="x")
        self.tabTop = Tableau(top, [("rang", "Rang", 50), ("nom", "Étudiant", 200), ("niv", "Niveau", 70),
                                    ("moy", "Moyenne", 80)], hauteur=5)
        self.tabTop.pack(fill="x")
        alerte = self._cadre(droite, "À suivre", fill="both", expand=True, pady=(int(16 * e), 0))
        self.tabAlerte = Tableau(alerte, [("nom", "Étudiant", 200), ("niv", "Niveau", 70), ("moy", "Moyenne", 80),
                                          ("mat", "< 10", 50)], hauteur=4)
        self.tabAlerte.pack(fill="both", expand=True)
        self._majTableauDeBord()

    def _carte(self, titre: str, valeur: str, detail: str, couleur: str = BLEU_FONCE):
        e = ECHELLE
        c = ttk.Frame(self.cartes, style="Carte.TFrame", padding=(int(20 * e), int(16 * e)))
        c.pack(side="left", fill="both", expand=True, padx=(0, int(16 * e)))
        tk.Label(c, text=titre.upper(), bg=BLANC, fg=GRIS, font=police(12, True)).pack(anchor="w")
        tk.Label(c, text=valeur, bg=BLANC, fg=couleur, font=police(28, True, titre=True)).pack(
            anchor="w", pady=(int(6 * e), int(2 * e)))
        tk.Label(c, text=detail, bg=BLANC, fg=GRIS, font=police(12)).pack(anchor="w")

    def _majTableauDeBord(self):
        if not hasattr(self, "cartes"):
            return
        for w in self.cartes.winfo_children():
            w.destroy()
        etab = self._etablissement
        deps = etab.getDepartements()
        niveaux = [n for d in deps for n in d.getNiveaux()]
        matieres = [m for n in niveaux for m in n.getMatieres()]
        nbNotes = sum(len(ev.getNotes()) for m in matieres for ev in m.getEvaluations())
        notes = [e for e in etab.getEtudiants() if e.getMatieres()]
        moyennes = {e: e.calculerMoyenneGenerale() for e in notes}
        moyEtab = sum(moyennes.values()) / len(moyennes) if moyennes else 0.0
        reussite = 100 * sum(1 for v in moyennes.values() if v >= 10) / len(moyennes) if moyennes else 0.0
        self._carte("Étudiants", str(len(etab.getEtudiants())),
                    f"{len(deps)} départements · {len(niveaux)} niveaux")
        self._carte("Moyenne générale", f"{moyEtab:.2f}", "sur 20", BLEU_FONCE if moyEtab >= 10 else ROUGE)
        self._carte("Réussite", f"{reussite:.0f} %", "moyenne générale ≥ 10", BLEU_FONCE if reussite >= 50 else ROUGE)
        self._carte("Notes saisies", str(nbNotes), f"{len(matieres)} matières")
        # meilleurs étudiants
        self.tabTop.vider()
        classement = sorted(moyennes.items(), key=lambda x: x[1], reverse=True)
        for i, (e, moy) in enumerate(classement[:5], start=1):
            niv = e.groupe.niveau if e.groupe else None
            self.tabTop.ajouter((i, e.getNomComplet(), niv.code if niv else "", f"{moy:.2f}"))
        # étudiants à suivre
        self.tabAlerte.vider()
        for e, moy in sorted(moyennes.items(), key=lambda x: x[1]):
            faibles = [m for m in e.getMatieres() if m.calculerMoyenne(e) < 10]
            if moy < 10 or faibles:
                niv = e.groupe.niveau if e.groupe else None
                self.tabAlerte.ajouter((e.getNomComplet(), niv.code if niv else "", f"{moy:.2f}", len(faibles)),
                                       echec=moy < 10)
        self._statsMatieres = []
        for m in matieres:
            res = m.getResultats()
            if res:
                self._statsMatieres.append((f"{m.code} ({m.niveau.code})" if m.niveau else m.code,
                                            sum(res.values()) / len(res)))
        self._dessinerGraphique()

    def _dessinerGraphique(self):
        """Barres horizontales sobres : une seule couleur, rouge seulement sous 10, repère discret à 10."""
        cv = self.graphique
        cv.delete("all")
        stats = getattr(self, "_statsMatieres", [])
        w, h = cv.winfo_width(), cv.winfo_height()
        if not stats or w < 50 or h < 50:
            return
        fnt = tkfont.Font(font=police(13))
        gras = tkfont.Font(font=police(13, True))
        marge_g = max(fnt.measure(nom) for nom, _ in stats) + int(20 * ECHELLE)
        marge_d = gras.measure("20.00") + int(16 * ECHELLE)
        pas = min(40 * ECHELLE, (h - 30) / len(stats))
        larg = w - marge_g - marge_d
        epais = max(6, pas * 0.32)
        x10 = marge_g + larg / 2
        bas = pas * len(stats)
        cv.create_line(x10, 0, x10, bas, fill=BORD, dash=(3, 4))
        cv.create_text(x10, bas + 12, text="10 / 20", fill=GRIS, font=police(12))
        for i, (nom, moy) in enumerate(stats):
            yc = i * pas + pas / 2
            cv.create_text(marge_g - int(14 * ECHELLE), yc, text=nom, anchor="e", fill=GRIS, font=fnt)
            cv.create_line(marge_g, yc, marge_g + larg, yc, fill="#E6ECF2", width=epais, capstyle="round")
            couleur = BLEU_FONCE if moy >= 10 else ROUGE
            cv.create_line(marge_g, yc, marge_g + larg * moy / 20, yc, fill=couleur, width=epais, capstyle="round")
            cv.create_text(marge_g + larg + int(10 * ECHELLE), yc, text=f"{moy:.2f}", anchor="w", fill=ENCRE,
                           font=gras)

    def _ongletChange(self):
        courant = self.onglets.select()
        if courant == str(self.ongBord):
            self._majTableauDeBord()
        elif courant == str(self.ongMoyennes):
            self._calculerMoyennes()
        elif courant == str(self.ongSaisie):
            self._chargerEvaluations()

    def _tenter(self, action, succes: str | None = None) -> bool:
        """Exécute une action métier et affiche l'erreur éventuelle proprement."""
        try:
            action()
        except GestionNotesErreur as err:
            titre, conseil = next((v for k, v in EXPLICATIONS.items() if isinstance(err, k)),
                                  ("Action impossible", None))
            self.afficherMessage(str(err), erreur=True, titre=titre, conseil=conseil)
            return False
        if succes:
            self.afficherMessage(succes)
        return True

    def _exporter(self, tableau: "Tableau", nom: str):
        if not tableau.arbre.get_children():
            self.afficherMessage("Rien à exporter : le tableau est vide.", erreur=True)
            return
        try:
            chemin = tableau.exporterCSV(self.fenetre, nom)
        except OSError as err:
            self.afficherMessage(f"Export impossible : {err}", erreur=True)
            return
        if chemin:
            self.afficherMessage(f"Tableau exporté : {chemin}")

    # ================================================================== onglet 1 : saisie des notes
    def _ongletSaisie(self):
        f = self.ongSaisie
        e = ECHELLE
        haut = self._cadre(f, fill="x")
        self.selSaisie = SelecteurCursus(haut, self._etablissement, quandChange=self._chargerEvaluations)
        self.selSaisie.pack(anchor="w")
        ligne = ttk.Frame(haut)
        ligne.pack(anchor="w", pady=(int(10 * e), 0))
        ttk.Label(ligne, text="Évaluation", style="Champ.TLabel").pack(side="left", padx=(0, 6))
        self.cbEval = ttk.Combobox(ligne, state="readonly", width=44)
        self.cbEval.pack(side="left")
        self.cbEval.bind("<<ComboboxSelected>>", lambda _e: self._chargerNotes())
        ttk.Button(ligne, text="+ Nouvelle évaluation", command=self._nouvelleEvaluation).pack(side="left", padx=8)
        self.lblEval = ttk.Label(ligne, text="", style="Info.TLabel")
        self.lblEval.pack(side="left", padx=8)

        corps = ttk.Frame(f, style="Page.TFrame")
        corps.pack(fill="both", expand=True, pady=(int(16 * e), 0))
        zoneTable = self._cadre(corps, interieur=False, side="left", fill="both", expand=True)
        self.tabNotes = Tableau(zoneTable, [("mat", "Matricule", 120), ("nom", "Nom et prénom", 240),
                                            ("grp", "Groupe", 80), ("note", "Note", 90), ("date", "Saisie le", 120)])
        self.tabNotes.pack(fill="both", expand=True)
        self.tabNotes.arbre.bind("<<TreeviewSelect>>", lambda _e: self._noteSelectionnee())

        form = self._cadre(corps, "Note de l'étudiant sélectionné", side="left", fill="y", padx=(int(16 * e), 0))
        self.lblEtuSaisie = ttk.Label(form, text="(choisir un étudiant)", width=30, style="Info.TLabel")
        self.lblEtuSaisie.pack(anchor="w", pady=(0, int(10 * e)))
        ttk.Label(form, text="Note", style="Champ.TLabel").pack(anchor="w")
        self.varNote = tk.StringVar()
        self.eNote = eNote = ttk.Entry(form, textvariable=self.varNote, width=12, font=police(13))
        eNote.pack(fill="x", pady=(int(4 * e), 0))
        eNote.bind("<Return>", lambda _e: self._enregistrerNote())
        self.lblErreurNote = ttk.Label(form, text="", style="Erreur.TLabel", wraplength=int(270 * e), justify="left")
        self.lblErreurNote.pack(anchor="w", fill="x", pady=(int(4 * e), int(10 * e)))
        self.varNote.trace_add("write", lambda *_a: self._effacerErreurNote())
        ttk.Button(form, text="Enregistrer", style="Accent.TButton",
                   command=self._enregistrerNote).pack(fill="x", pady=2)
        self.btnSupprNote = ttk.Button(form, text="Supprimer la note", style="Danger.TButton",
                                       command=self._supprimerNote, cursor="hand2")
        self.btnSupprNote.pack(fill="x", pady=2)
        ttk.Label(form, text="Valeurs admises : de 0 à la note maximale\n(virgule ou point).",
                  style="Info.TLabel").pack(anchor="w", pady=(int(10 * e), 0))
        self._chargerEvaluations()

    def _chargerEvaluations(self):
        m = self.selSaisie.matiere()
        self._evals = m.getEvaluations() if m else []
        self.cbEval["values"] = [str(ev) for ev in self._evals]
        if self._evals:
            i = self.cbEval.current()
            self.cbEval.current(i if 0 <= i < len(self._evals) else 0)
        else:
            self.cbEval.set("")
        self._chargerNotes()

    def _evaluation(self) -> Evaluation | None:
        i = self.cbEval.current()
        return self._evals[i] if 0 <= i < len(self._evals) else None

    def _chargerNotes(self):
        garde = self.tabNotes.selection()          # conserver l'étudiant sélectionné
        self.tabNotes.vider()
        ev, niv = self._evaluation(), self.selSaisie.niveau()
        self.lblEval.config(text=f"noté sur {ev.noteMax:g} · moyenne : {ev.calculerMoyenne():.2f}" if ev else "")
        if not niv:
            return
        for e in niv.rechercherEtudiants():
            n = ev.noteDe(e) if ev else None
            self.tabNotes.ajouter((e.matricule, e.getNomComplet(), e.groupe.nom if e.groupe else "",
                                   f"{n.valeur:g}" if n else "—", f"{n.dateSaisie:%d/%m/%Y}" if n else ""),
                                  iid=e.matricule, echec=bool(n and n.surVingt() < 10))
        self.lblEtuSaisie.config(text="(choisir un étudiant)")
        self.varNote.set("")
        if garde and self.tabNotes.arbre.exists(garde):
            self.tabNotes.arbre.selection_set(garde)
        self._majBoutonNote()

    def _majBoutonNote(self):
        """« Supprimer la note » n'est actif que si l'étudiant sélectionné a une note à cette évaluation."""
        if not hasattr(self, "btnSupprNote"):
            return
        mat, ev = self.tabNotes.selection(), self._evaluation()
        a_note = bool(mat and ev and ev.noteDe(self._etablissement.rechercherParMatricule(mat)))
        self.btnSupprNote.state(["!disabled"] if a_note else ["disabled"])

    def _noteSelectionnee(self):
        mat, ev = self.tabNotes.selection(), self._evaluation()
        self._majBoutonNote()
        if not mat:
            return
        e = self._etablissement.rechercherParMatricule(mat)
        self.lblEtuSaisie.config(text=f"{e.getNomComplet()}  ·  {e.matricule}", style="TLabel")
        n = ev.noteDe(e) if ev else None
        self.varNote.set(f"{n.valeur:g}" if n else "")
        self._effacerErreurNote()

    def _erreurNote(self, message: str):
        """Signale le problème sous le champ (bordure rouge), sans fenêtre à fermer, et garde le curseur."""
        self.eNote.configure(style="Erreur.TEntry")
        self.lblErreurNote.config(text=message)
        self.etat.config(text=message, fg=ROUGE)
        self.eNote.focus_set()
        self.eNote.select_range(0, "end")
        self.fenetre.bell()

    def _effacerErreurNote(self):
        if hasattr(self, "lblErreurNote") and self.lblErreurNote.cget("text"):
            self.eNote.configure(style="TEntry")
            self.lblErreurNote.config(text="")

    def _enregistrerNote(self):
        mat, ev = self.tabNotes.selection(), self._evaluation()
        if not ev:
            self._erreurNote("Choisissez d'abord une évaluation dans la liste du haut.")
            return
        if not mat:
            self._erreurNote("Cliquez d'abord sur un étudiant dans le tableau.")
            return
        e = self._etablissement.rechercherParMatricule(mat)
        texte = self.varNote.get().strip()
        valeur = texte.replace(",", ".")
        if not texte:
            self._erreurNote(f"Saisissez une note entre 0 et {ev.noteMax:g}.")
            return
        try:
            nombre = float(valeur)
        except ValueError:
            self._erreurNote(f"« {texte} » n'est pas une note. Saisissez un nombre entre 0 et {ev.noteMax:g}, "
                             "par exemple 12,5.")
            return
        if not 0 <= nombre <= ev.noteMax:
            self._erreurNote(f"{texte} est hors limites : la note doit être comprise entre 0 et {ev.noteMax:g}.")
            return
        n = ev.noteDe(e)
        if n:
            ok = self._tenter(lambda: self._admin.modifierNote(n, valeur), f"Note de {e.getNomComplet()} modifiée.")
        else:
            ok = self._tenter(lambda: self._admin.saisirNote(e, ev, valeur),
                              f"Note de {e.getNomComplet()} enregistrée.")
        if ok:
            self._chargerNotes()
            self._selectionSuivante(mat)

    def _selectionSuivante(self, mat):
        ids = list(self.tabNotes.arbre.get_children())
        if mat in ids and ids.index(mat) + 1 < len(ids):
            suivant = ids[ids.index(mat) + 1]
            self.tabNotes.arbre.selection_set(suivant)
            self.tabNotes.arbre.see(suivant)

    def _supprimerNote(self):
        mat, ev = self.tabNotes.selection(), self._evaluation()
        if not (mat and ev):
            return
        e = self._etablissement.rechercherParMatricule(mat)
        n = ev.noteDe(e)
        if n is None:
            self.afficherMessage("Cet étudiant n'a pas de note pour cette évaluation.", erreur=True)
            return
        if messagebox.askyesno(TITRE, f"Supprimer la note de {e.getNomComplet()} ?", parent=self.fenetre):
            self._tenter(lambda: self._admin.supprimerNote(n), "Note supprimée.")
            self._chargerNotes()

    def _nouvelleEvaluation(self):
        m = self.selSaisie.matiere()
        if not m:
            self.afficherMessage("Choisissez d'abord une matière.", erreur=True)
            return
        dlg = tk.Toplevel(self.fenetre)
        dlg.title("Nouvelle évaluation")
        dlg.configure(bg=FOND)
        dlg.transient(self.fenetre)
        c = ttk.Frame(dlg, padding=16)
        c.pack()
        ttk.Label(c, text=f"Matière : {m}").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        vLib, vType, vDate, vMax = (tk.StringVar(), tk.StringVar(value=TypeEvaluation.CONTROLE.name),
                                    tk.StringVar(value=f"{date.today():%d/%m/%Y}"), tk.StringVar(value="20"))
        for r, (lab, w) in enumerate((("Libellé", ttk.Entry(c, textvariable=vLib, width=28)),
                                      ("Type", ttk.Combobox(c, textvariable=vType, state="readonly", width=26,
                                                            values=[t.name for t in TypeEvaluation])),
                                      ("Date (JJ/MM/AAAA)", ttk.Entry(c, textvariable=vDate, width=28)),
                                      ("Noté sur", ttk.Entry(c, textvariable=vMax, width=28))), start=1):
            ttk.Label(c, text=lab).grid(row=r, column=0, sticky="w", pady=3, padx=(0, 8))
            w.grid(row=r, column=1, pady=3)

        def creer():
            def action():
                try:
                    noteMax = float(vMax.get().replace(",", "."))
                except ValueError:
                    raise GestionNotesErreur("« Noté sur » doit être un nombre.") from None
                m.ajouterEvaluation(Evaluation(vLib.get(), TypeEvaluation[vType.get()], lireDate(vDate.get()),
                                               noteMax))
            if self._tenter(action, "Évaluation créée."):
                dlg.destroy()
                self._chargerEvaluations()
                self.cbEval.current(len(self._evals) - 1)
                self._chargerNotes()

        ttk.Button(c, text="Créer", style="Accent.TButton", command=creer).grid(row=6, column=0, columnspan=2,
                                                                                sticky="ew", pady=(12, 0))
        dlg.grab_set()

    # ================================================================== onglet 2 : étudiants (CRUD)
    def _ongletEtudiants(self):
        f = self.ongEtudiants
        e = ECHELLE
        carte = self._cadre(f, fill="x")
        tete = ttk.Frame(carte)
        tete.pack(fill="x")
        ttk.Label(tete, text="Inscrire un étudiant", style="Section.TLabel").pack(side="left")
        ttk.Label(tete, text="Tous les champs sont obligatoires", style="Info.TLabel").pack(side="right")
        # étape 1 : identité (libellés au-dessus des champs, colonnes de même largeur)
        self._etape(carte, "1", "Identité")
        grille = ttk.Frame(carte)
        grille.pack(fill="x")
        self.varsEtu, self.champsEtu, self.aidesEtu, self._aidesInitiales = {}, {}, {}, {}
        specs = (("mat", "Matricule", "3 à 15 lettres ou chiffres, ex. : INL1021"),
                 ("nom", "Nom", "Écrit en majuscules automatiquement"),
                 ("prenom", "Prénom", "Un ou plusieurs prénoms"),
                 ("naiss", "Date de naissance", "JJ/MM/AAAA, ex. : 14/03/2004 (15 à 80 ans)"))
        for i, (k, lib, aide) in enumerate(specs):
            grille.columnconfigure(i, weight=1, uniform="champ")
            cellule = ttk.Frame(grille)
            cellule.grid(row=0, column=i, sticky="new", padx=(0 if i == 0 else int(16 * e), 0))
            ligneLib = ttk.Frame(cellule)
            ligneLib.pack(fill="x")
            ttk.Label(ligneLib, text=lib, style="Champ.TLabel").pack(side="left")
            if k == "mat":
                lien = tk.Label(ligneLib, text="Proposer", bg=BLANC, fg=BLEU, font=police(12, True), cursor="hand2")
                lien.pack(side="right")
                lien.bind("<Button-1>", lambda _e: self._proposerMatricule())
            var = tk.StringVar()
            champ = ttk.Entry(cellule, textvariable=var, font=police(13, mono=(k == "mat")))
            champ.pack(fill="x", pady=(int(5 * e), 0))
            champ.bind("<Return>", lambda _e: self._inscrire())
            note = ttk.Label(cellule, text=aide, style="Info.TLabel", wraplength=int(240 * e), justify="left")
            note.pack(anchor="w", pady=(int(4 * e), 0))
            var.trace_add("write", lambda *_a, cle=k: self._effacerErreurEtu(cle))
            self.varsEtu[k], self.champsEtu[k], self.aidesEtu[k], self._aidesInitiales[k] = var, champ, note, aide
        # étape 2 : affectation
        self._etape(carte, "2", "Affectation")
        aff = ttk.Frame(carte)
        aff.pack(fill="x")
        self.selEtu = SelecteurCursus(aff, self._etablissement, avecMatiere=False, quandChange=self._majGroupes)
        self.selEtu.pack(side="left")
        ttk.Label(aff, text="Groupe", style="Champ.TLabel").pack(side="left", padx=(int(4 * e), int(6 * e)))
        self.cbGrpEtu = ttk.Combobox(aff, state="readonly", width=10)
        self.cbGrpEtu.pack(side="left")
        self.cbGrpEtu.bind("<<ComboboxSelected>>", lambda _e: self._majResumeEtu())
        # actions
        tk.Frame(carte, bg=BORD, height=1).pack(fill="x", pady=(int(18 * e), int(14 * e)))
        actions = ttk.Frame(carte)
        actions.pack(fill="x")
        self.lblResumeEtu = ttk.Label(actions, text="", style="Info.TLabel")
        self.lblResumeEtu.pack(side="left")
        ttk.Button(actions, text="Inscrire l'étudiant", style="Accent.TButton", command=self._inscrire,
                   cursor="hand2").pack(side="right")
        ttk.Button(actions, text="Effacer", command=self._effacerFormEtu, cursor="hand2").pack(
            side="right", padx=(0, int(10 * e)))
        self._majGroupes()

        liste = self._cadre(f, fill="both", expand=True, pady=(int(16 * e), 0))
        barre = ttk.Frame(liste)
        barre.pack(fill="x", pady=(0, int(10 * e)))
        ttk.Label(barre, text="Étudiants inscrits", style="Section.TLabel").pack(side="left")
        self.btnSupprEtu = ttk.Button(barre, text="Supprimer l'étudiant sélectionné", style="Danger.TButton",
                                      command=self._supprimerEtudiant, cursor="hand2")
        self.btnSupprEtu.pack(side="right")
        self.btnChangerGrp = ttk.Button(barre, text="Changer de groupe", command=self._changerGroupe)
        self.btnChangerGrp.pack(side="right", padx=6)
        self.lblSelEtu = ttk.Label(barre, text="", style="Info.TLabel")
        self.lblSelEtu.pack(side="right", padx=(0, int(14 * e)))
        self.tabEtu = Tableau(liste, [("mat", "Matricule", 110), ("nom", "Nom", 150), ("prenom", "Prénom", 150),
                                      ("naiss", "Naissance", 100), ("dep", "Département", 150),
                                      ("niv", "Niveau", 140), ("grp", "Groupe", 80)], hauteur=14)
        self.tabEtu.pack(fill="both", expand=True)
        self.tabEtu.arbre.bind("<<TreeviewSelect>>", lambda _e: self._majBoutonsEtu(), add="+")
        self._chargerEtudiants()

    def _etape(self, parent, numero: str, titre: str):
        """Petit intertitre numéroté (pastille bleu nuit + titre)."""
        e = ECHELLE
        ligne = ttk.Frame(parent)
        ligne.pack(fill="x", pady=(int(16 * e), int(8 * e)))
        d = int(22 * e)
        pastille = tk.Canvas(ligne, width=d, height=d, bg=BLANC, highlightthickness=0)
        pastille.create_oval(1, 1, d - 1, d - 1, fill=BLEU_FONCE, outline="")
        pastille.create_text(d / 2, d / 2, text=numero, fill=BLANC, font=police(12, True, titre=True))
        pastille.pack(side="left")
        tk.Label(ligne, text=titre, bg=BLANC, fg=BLEU_FONCE, font=police(14, True, titre=True)).pack(
            side="left", padx=(int(8 * e), 0))

    def _majGroupes(self):
        n = self.selEtu.niveau()
        self._grpsEtu = n.getGroupes() if n else []
        self.cbGrpEtu["values"] = [g.nom for g in self._grpsEtu]
        if self._grpsEtu:
            self.cbGrpEtu.current(0)
        self._majResumeEtu()

    def _majResumeEtu(self):
        if not hasattr(self, "lblResumeEtu"):
            return
        n, d, i = self.selEtu.niveau(), self.selEtu.departement(), self.cbGrpEtu.current()
        if n and d and 0 <= i < len(self._grpsEtu):
            self.lblResumeEtu.config(text=f"Sera inscrit en {n.libelle} · {d.nom} · groupe {self._grpsEtu[i].nom}",
                                     style="Info.TLabel")

    def _proposerMatricule(self):
        """Propose le prochain matricule libre : 2 lettres du département + niveau + numéro (ex. INL1021)."""
        d, n = self.selEtu.departement(), self.selEtu.niveau()
        if not (d and n):
            return
        prefixe = f"{d.code[:2]}{n.code}"
        nums = [int(m.matricule[len(prefixe):]) for m in self._etablissement.getEtudiants()
                if m.matricule.startswith(prefixe) and m.matricule[len(prefixe):].isdigit()]
        self.varsEtu["mat"].set(f"{prefixe}{(max(nums) + 1) if nums else 1:03d}")
        self.champsEtu["nom"].focus_set()

    def _erreurEtu(self, cle: str, message: str):
        self.champsEtu[cle].configure(style="Erreur.TEntry")
        self.aidesEtu[cle].config(text=message, style="Erreur.TLabel")

    def _effacerErreurEtu(self, cle: str):
        if str(self.aidesEtu[cle].cget("style")) == "Erreur.TLabel":
            self.champsEtu[cle].configure(style="TEntry")
            self.aidesEtu[cle].config(text=self._aidesInitiales[cle], style="Info.TLabel")

    def _effacerFormEtu(self):
        for k, v in self.varsEtu.items():
            v.set("")
            self._effacerErreurEtu(k)
        self.champsEtu["mat"].focus_set()

    def _inscrire(self):
        v = {k: x.get().strip() for k, x in self.varsEtu.items()}
        erreurs = {}
        mat = v["mat"].upper()
        if not mat:
            erreurs["mat"] = "Obligatoire. Cliquez sur « Proposer » pour obtenir un matricule libre."
        elif not Etudiant.MOTIF_MATRICULE.match(mat):
            erreurs["mat"] = "3 à 15 caractères : lettres, chiffres ou tiret, sans espace."
        else:
            try:
                deja = self._etablissement.rechercherParMatricule(mat)
                erreurs["mat"] = f"Déjà utilisé par {deja.getNomComplet()}. Cliquez sur « Proposer »."
            except IntrouvableErreur:
                pass
        for k in ("nom", "prenom"):
            if not v[k]:
                erreurs[k] = "Obligatoire."
        naissance = None
        if not v["naiss"]:
            erreurs["naiss"] = "Obligatoire, au format JJ/MM/AAAA."
        else:
            try:
                naissance = lireDate(v["naiss"])
                age = Etudiant.calculerAge(naissance)
                if naissance >= date.today():
                    erreurs["naiss"] = "La date de naissance doit être dans le passé."
                elif not Etudiant.AGE_MIN <= age <= Etudiant.AGE_MAX:
                    erreurs["naiss"] = (f"L'étudiant aurait {age} an{'s' if age > 1 else ''} : l'âge doit être "
                                        f"compris entre {Etudiant.AGE_MIN} et {Etudiant.AGE_MAX} ans. "
                                        "Vérifiez l'année.")
            except GestionNotesErreur:
                erreurs["naiss"] = "Format attendu JJ/MM/AAAA, par exemple 14/03/2004."
        i = self.cbGrpEtu.current()
        if not (0 <= i < len(self._grpsEtu)):
            self.lblResumeEtu.config(text="Choisissez un département, un niveau et un groupe.", style="Erreur.TLabel")
            erreurs.setdefault("_groupe", "")
        if erreurs:
            for k, msg in erreurs.items():
                if k in self.champsEtu:
                    self._erreurEtu(k, msg)
            premier = next((k for k in ("mat", "nom", "prenom", "naiss") if k in erreurs), None)
            if premier:
                self.champsEtu[premier].focus_set()
            n = len([k for k in erreurs if k in self.champsEtu])
            self.etat.config(text=f"{n} champ{'s' if n > 1 else ''} à corriger (en rouge)." if n else
                             "Choisissez le groupe de l'étudiant.", fg=ROUGE)
            self.fenetre.bell()
            return
        groupe = self._grpsEtu[i]

        def action():
            etu = Etudiant(mat, v["nom"], v["prenom"], naissance)
            self._etablissement.inscrireEtudiant(etu)
            groupe.ajouterEtudiant(etu)

        if self._tenter(action):
            etu = self._etablissement.rechercherParMatricule(mat)
            self._effacerFormEtu()
            self._rafraichirTout()
            if self.tabEtu.arbre.exists(mat):
                self.tabEtu.arbre.selection_set(mat)
                self.tabEtu.arbre.see(mat)
            self.afficherMessage(f"{etu.getNomComplet()} ({mat}) inscrit en {groupe.niveau.libelle}, "
                                 f"groupe {groupe.nom}.")

    def _chargerEtudiants(self):
        self.tabEtu.vider()
        for e in self._etablissement.getEtudiants():
            g = e.groupe
            niv = g.niveau if g else None
            dep = niv.departement if niv else None
            self.tabEtu.ajouter((e.matricule, e.nom, e.prenom, f"{e.dateNaissance:%d/%m/%Y}",
                                 dep.nom if dep else "", niv.libelle if niv else "", g.nom if g else ""),
                                iid=e.matricule)
        self._majBoutonsEtu()

    def _majBoutonsEtu(self):
        """Boutons grisés tant qu'aucun étudiant n'est sélectionné ; rappel de la sélection à côté."""
        if not hasattr(self, "btnSupprEtu"):
            return
        mat = self.tabEtu.selection()
        etat = ["!disabled"] if mat else ["disabled"]
        self.btnSupprEtu.state(etat)
        self.btnChangerGrp.state(etat)
        if mat:
            e = self._etablissement.rechercherParMatricule(mat)
            self.lblSelEtu.config(text=f"Sélection : {e.getNomComplet()} ({e.matricule})")
        else:
            self.lblSelEtu.config(text="Cliquez sur un étudiant pour le modifier ou le supprimer")

    def _supprimerEtudiant(self):
        mat = self.tabEtu.selection()
        if not mat:
            self.afficherMessage("Sélectionnez un étudiant dans la liste.", erreur=True)
            return
        e = self._etablissement.rechercherParMatricule(mat)
        if messagebox.askyesno(TITRE, f"Supprimer {e.getNomComplet()} et toutes ses notes ?", parent=self.fenetre):
            if self._tenter(lambda: self._etablissement.supprimerEtudiant(mat), "Étudiant supprimé."):
                self._rafraichirTout()

    def _changerGroupe(self):
        mat, i = self.tabEtu.selection(), self.cbGrpEtu.current()
        if not mat or not (0 <= i < len(self._grpsEtu)):
            self.afficherMessage("Sélectionnez un étudiant et le nouveau groupe (formulaire du haut).", erreur=True)
            return
        e = self._etablissement.rechercherParMatricule(mat)
        g = self._grpsEtu[i]
        if self._tenter(lambda: g.ajouterEtudiant(e), f"{e.getNomComplet()} placé dans {g.nom} ({g.niveau.code})."):
            self._rafraichirTout()

    def _rafraichirTout(self):
        self._majTableauDeBord()
        self._chargerEtudiants()
        self._chargerNotes()
        self._calculerMoyennes()

    # ================================================================== onglet 3 : coefficients
    def _ongletCoefficients(self):
        f = self.ongCoef
        e = ECHELLE
        carte = self._cadre(f, "Coefficients des évaluations", fill="x")
        self.selCoef = SelecteurCursus(carte, self._etablissement, quandChange=self._chargerCoefficients)
        self.selCoef.pack(anchor="w")
        cadre = ttk.Frame(carte)
        cadre.pack(anchor="w", pady=(int(16 * e), int(8 * e)))
        self.varsCoef = {t: tk.StringVar() for t in TypeEvaluation}
        for r, t in enumerate(TypeEvaluation):
            ttk.Label(cadre, text=f"Coefficient {t.value}").grid(row=r, column=0, sticky="w", pady=4, padx=(0, 12))
            ttk.Spinbox(cadre, from_=0, to=10, increment=0.5, textvariable=self.varsCoef[t], width=8).grid(
                row=r, column=1, pady=4)
        ttk.Button(cadre, text="Enregistrer les coefficients", style="Accent.TButton",
                   command=self._enregistrerCoefficients).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.lblCoef = ttk.Label(carte, text="", style="Info.TLabel")
        self.lblCoef.pack(anchor="w")
        ttk.Label(carte, text="Calcul : moyenne de chaque type d'évaluation, puis moyenne pondérée par ces coefficients.\n"
                          "Un type sans note ou de coefficient 0 n'est pas pris en compte.",
                  style="Info.TLabel").pack(anchor="w", pady=(8, 0))
        self._chargerCoefficients()

    def _chargerCoefficients(self):
        m = self.selCoef.matiere()
        for t, v in self.varsCoef.items():
            v.set(f"{m.ponderation.getCoefficient(t):g}" if m else "")
        self.lblCoef.config(text=f"Actuellement : {m.ponderation}" if m else "")

    def _enregistrerCoefficients(self):
        m = self.selCoef.matiere()
        if not m:
            return

        def action():
            for t, v in self.varsCoef.items():
                m.ponderation.setCoefficient(t, v.get().replace(",", "."))

        if self._tenter(action, f"Coefficients de {m.intitule} enregistrés."):
            self._chargerCoefficients()
            self._calculerMoyennes()

    # ================================================================== onglet 4 : moyennes
    def _ongletMoyennes(self):
        f = self.ongMoyennes
        f = self._cadre(f, fill="both", expand=True)
        self.selMoy = SelecteurCursus(f, self._etablissement, matiereOptionnelle=True,
                                      quandChange=self._calculerMoyennes)
        self.selMoy.pack(anchor="w")
        ligne = ttk.Frame(f)
        ligne.pack(fill="x", pady=8)
        self.lblMoy = ttk.Label(ligne, text="", style="Info.TLabel")
        self.lblMoy.pack(side="left")
        ttk.Button(ligne, text="Exporter en CSV", command=lambda: self._exporter(self.tabMoy, "moyennes.csv")).pack(
            side="right")
        self.tabMoy = Tableau(f, [("rang", "Rang", 60), ("mat", "Matricule", 110), ("nom", "Nom et prénom", 240),
                                  ("grp", "Groupe", 70), ("moy", "Moyenne /20", 100), ("app", "Appréciation", 140)],
                              hauteur=16)
        self.tabMoy.pack(fill="both", expand=True)
        self._calculerMoyennes()

    def _calculerMoyennes(self):
        if not hasattr(self, "tabMoy"):
            return
        self.tabMoy.vider()
        niv, m = self.selMoy.niveau(), self.selMoy.matiere()
        if not niv:
            return
        if m is None:
            lignes = [(e, e.calculerMoyenneGenerale()) for e in niv.classerEtudiants()]
            titre = f"Moyennes générales – {niv} (pondérées par les crédits des matières)"
        else:
            lignes = sorted(((e, m.calculerMoyenne(e)) for e in niv.rechercherEtudiants() if m.aDesNotes(e)),
                            key=lambda x: x[1], reverse=True)
            grp = " · ".join(f"{g.nom} : {g.calculerMoyenneGroupe(m):.2f}" for g in niv.getGroupes())
            titre = f"{m} · {m.ponderation} · moyenne par groupe → {grp}"
        rang, prec = 0, None
        for i, (e, moy) in enumerate(lignes, start=1):
            if moy != prec:
                rang, prec = i, moy
            self.tabMoy.ajouter((rang, e.matricule, e.getNomComplet(), e.groupe.nom if e.groupe else "",
                                 f"{moy:.2f}", appreciation(moy)), echec=moy < 10, excellent=moy >= 14)
        admis = sum(1 for _, moy in lignes if moy >= 10)
        self.lblMoy.config(text=f"{titre}\n{len(lignes)} étudiant(s) noté(s) · {admis} avec une moyenne ≥ 10")

    # ================================================================== onglet 5 : recherche
    def _ongletRecherche(self):
        f = self.ongRecherche
        e = ECHELLE
        haut = self._cadre(f, "Notes d'un étudiant", fill="x")
        # 1. critère
        ligne = ttk.Frame(haut)
        ligne.pack(fill="x")
        ttk.Label(ligne, text="Rechercher par", style="Champ.TLabel").pack(side="left", padx=(0, int(12 * e)))
        self.varCritere = tk.StringVar(value="Nom")
        for c, lib in (("Nom", "Nom ou prénom"), ("Matricule", "Matricule"), ("Niveau", "Niveau")):
            ttk.Radiobutton(ligne, text=lib, value=c, variable=self.varCritere,
                            command=self._critereChange).pack(side="left", padx=(0, int(14 * e)))
        # 2. champ de recherche bien visible : loupe, texte d'exemple, bouton d'effacement
        ligneChamp = ttk.Frame(haut)
        ligneChamp.pack(fill="x", pady=(int(10 * e), 0))
        self.zoneChamp = ttk.Frame(ligneChamp, style="Recherche.TFrame", padding=(int(6 * PIXEL), int(4 * PIXEL)))
        self.zoneChamp.pack(side="left", fill="x", expand=True)
        d = int(20 * e)
        loupe = tk.Canvas(self.zoneChamp, width=d, height=d, bg=BLANC, highlightthickness=0)
        loupe.create_oval(d * 0.12, d * 0.12, d * 0.64, d * 0.64, outline=GRIS, width=max(2, int(2 * e)))
        loupe.create_line(d * 0.58, d * 0.58, d * 0.9, d * 0.9, fill=GRIS, width=max(2, int(2 * e)),
                          capstyle="round")
        loupe.pack(side="left", padx=(int(10 * e), int(4 * e)))
        self.varTexte = tk.StringVar()
        self.eRech = tk.Entry(self.zoneChamp, textvariable=self.varTexte, font=police(15), bg=BLANC, fg=ENCRE,
                              insertbackground=ENCRE, relief="flat", bd=0, highlightthickness=0)
        self.eRech.pack(side="left", fill="x", expand=True, ipady=int(8 * e), padx=(int(4 * e), 0))
        self.lblExemple = tk.Label(self.eRech, text="", bg=BLANC, fg="#98A2B3", font=police(15), cursor="xterm")
        self.lblExemple.bind("<Button-1>", lambda _e: self.eRech.focus_set())
        self.btnEffacer = tk.Label(self.zoneChamp, text="✕", bg=BLANC, fg=GRIS, font=police(14), cursor="hand2",
                                   padx=int(10 * e))
        self.btnEffacer.bind("<Button-1>", lambda _e: (self.varTexte.set(""), self.eRech.focus_set()))
        self.eRech.bind("<Return>", lambda _e: self._rechercherEtudiants(manuel=True))
        self.eRech.bind("<Escape>", lambda _e: self.varTexte.set(""))
        self.eRech.bind("<FocusIn>", lambda _e: self.zoneChamp.configure(style="RechercheFocus.TFrame"))
        self.eRech.bind("<FocusOut>", lambda _e: self.zoneChamp.configure(style="Recherche.TFrame"))
        self.varTexte.trace_add("write", lambda *_a: self._texteChange())
        self.selRech = SelecteurCursus(ligneChamp, self._etablissement, avecMatiere=False,
                                       quandChange=lambda: self._rechercherEtudiants(manuel=True))
        ttk.Button(ligneChamp, text="Rechercher", style="Accent.TButton",
                   command=lambda: self._rechercherEtudiants(manuel=True)).pack(side="right",
                                                                                padx=(int(12 * e), 0))
        # 3. aide qui change selon le critère (et message « aucun résultat »)
        self.lblAideRech = ttk.Label(haut, text="", style="Info.TLabel", wraplength=int(900 * e), justify="left")
        self.lblAideRech.pack(anchor="w", pady=(int(6 * e), int(4 * e)))
        self._attenteRech = None
        zone = ttk.Frame(haut)
        zone.pack(fill="both", expand=True, pady=(8, 0))
        self.tabRechEtu = Tableau(zone, [("mat", "Matricule", 100), ("nom", "Nom et prénom", 200),
                                         ("niv", "Niveau", 120), ("moy", "Moy. gén.", 80)], hauteur=6)
        self.tabRechEtu.pack(side="left", fill="both", expand=True)
        self.tabRechEtu.arbre.bind("<<TreeviewSelect>>", lambda _e: self._detailEtudiant())
        self.tabDetail = Tableau(zone, [("mat", "Matière", 150), ("ev", "Évaluation", 130), ("type", "Type", 80),
                                        ("note", "Note", 70), ("moy", "Moy. matière", 90)], hauteur=6)
        self.tabDetail.pack(side="left", fill="both", expand=True, padx=(10, 0))

        bas = self._cadre(f, "Résultats par groupe, matière ou département", fill="both", expand=True,
                          pady=(int(16 * ECHELLE), 0))
        ligne2 = ttk.Frame(bas)
        ligne2.pack(fill="x")
        self.varPortee = tk.StringVar(value="Groupe")
        for c in ("Groupe", "Matière", "Département"):
            ttk.Radiobutton(ligne2, text=c, value=c, variable=self.varPortee,
                            command=self._resultats).pack(side="left", padx=(0, 8))
        ligne2b = ttk.Frame(bas)
        ligne2b.pack(fill="x", pady=(6, 0))
        self.selRes = SelecteurCursus(ligne2b, self._etablissement, quandChange=self._majGroupesRes)
        self.selRes.pack(side="left")
        ttk.Label(ligne2b, text="Groupe", style="Champ.TLabel").pack(side="left", padx=(12, 4))
        self.cbGrpRes = ttk.Combobox(ligne2b, state="readonly", width=8)
        self.cbGrpRes.pack(side="left")
        self.cbGrpRes.bind("<<ComboboxSelected>>", lambda _e: self._resultats())
        ligne3 = ttk.Frame(bas)
        ligne3.pack(fill="x", pady=4)
        self.lblRes = ttk.Label(ligne3, text="", style="Info.TLabel")
        self.lblRes.pack(side="left")
        ttk.Button(ligne3, text="Exporter en CSV",
                   command=lambda: self._exporter(self.tabRes, "resultats.csv")).pack(side="right")
        self.tabRes = Tableau(bas, [("mat", "Matricule", 100), ("nom", "Nom et prénom", 220), ("grp", "Groupe", 70),
                                    ("niv", "Niveau", 120), ("moy", "Moyenne /20", 100),
                                    ("app", "Appréciation", 120)], hauteur=5)
        self.tabRes.pack(fill="both", expand=True)
        self._majGroupesRes()
        self._critereChange()

    AIDES_RECHERCHE = {
        "Nom": ("Exemple : Traoré, Fatimata ou seulement « tra »",
                "Tapez tout ou partie du nom ou du prénom ; les majuscules et les accents ne comptent pas. "
                "Les résultats s'affichent pendant la frappe, dès 2 lettres. Cliquez ensuite sur un étudiant "
                "pour voir le détail de ses notes."),
        "Matricule": ("Exemple : INL1002",
                      "Tapez le matricule complet (3 lettres et 4 chiffres, par exemple INL1002), puis Entrée. "
                      "Les majuscules ne sont pas obligatoires."),
        "Niveau": ("", "Choisissez un département puis un niveau : tous ses étudiants s'affichent, avec leur "
                       "moyenne générale."),
    }

    def _critereChange(self):
        crit = self.varCritere.get()
        exemple, aide = self.AIDES_RECHERCHE[crit]
        if crit == "Niveau":
            self.zoneChamp.pack_forget()
            self.selRech.pack(side="left")
            self._rechercherEtudiants(manuel=True)
        else:
            self.selRech.pack_forget()
            self.zoneChamp.pack(side="left", fill="x", expand=True)
            self.eRech.config(font=police(15, mono=(crit == "Matricule")))
            self.lblExemple.config(text=exemple)
            self.varTexte.set("")
            self.eRech.focus_set()
        self.lblAideRech.config(text=aide, style="Info.TLabel")
        self._texteChange()

    def _texteChange(self):
        """Texte d'exemple visible seulement quand le champ est vide ; recherche pendant la frappe (nom)."""
        vide = not self.varTexte.get()
        if vide:
            self.lblExemple.place(x=0, rely=0.5, anchor="w")
            self.btnEffacer.pack_forget()
        else:
            self.lblExemple.place_forget()
            if not self.btnEffacer.winfo_ismapped():
                self.btnEffacer.pack(side="right")
        if self._attenteRech:
            self.fenetre.after_cancel(self._attenteRech)
            self._attenteRech = None
        texte = self.varTexte.get().strip()
        if self.varCritere.get() == "Nom":
            if len(texte) >= 2:
                self._attenteRech = self.fenetre.after(250, lambda: self._rechercherEtudiants(manuel=False))
            elif not texte:
                self.tabRechEtu.vider()
                self.tabDetail.vider()
                self.lblAideRech.config(text=self.AIDES_RECHERCHE["Nom"][1], style="Info.TLabel")

    def _rechercherEtudiants(self, manuel: bool = True):
        self._attenteRech = None
        self.tabRechEtu.vider()
        self.tabDetail.vider()
        crit = self.varCritere.get()
        texte = self.varTexte.get().strip()
        if crit != "Niveau" and not texte:
            if manuel:
                self.lblAideRech.config(text="Tapez d'abord ce que vous cherchez dans le champ ci-dessus.",
                                        style="Erreur.TLabel")
                self.eRech.focus_set()
            return
        if crit == "Matricule":
            try:
                res = [self._etablissement.rechercherParMatricule(texte)]
            except IntrouvableErreur:
                res = []
        elif crit == "Nom":
            res = self._etablissement.rechercherParNom(texte)
        else:
            niv = self.selRech.niveau()
            res = niv.rechercherEtudiants() if niv else []
        for e in res:
            niv = e.groupe.niveau if e.groupe else None
            moy = e.calculerMoyenneGenerale() if e.getMatieres() else None
            self.tabRechEtu.ajouter((e.matricule, e.getNomComplet(), str(niv) if niv else "",
                                     f"{moy:.2f}" if moy is not None else "—"), iid=e.matricule,
                                    echec=moy is not None and moy < 10)
        if res:
            pluriel = "s" if len(res) > 1 else ""
            self.lblAideRech.config(text=f"{len(res)} étudiant{pluriel} trouvé{pluriel}. Cliquez sur une ligne pour "
                                         "voir le détail des notes.", style="Info.TLabel")
            self.etat.config(text=f"{len(res)} étudiant{pluriel} trouvé{pluriel}.", fg=VERT)
            if len(res) == 1:
                self.tabRechEtu.arbre.selection_set(res[0].matricule)
        else:
            if crit == "Matricule":
                msg = (f"Aucun étudiant n'a le matricule « {texte} ». Vérifiez-le (exemple : INL1002) ou "
                       "cherchez plutôt par nom.")
            elif crit == "Nom":
                msg = (f"Aucun étudiant ne correspond à « {texte} ». Vérifiez l'orthographe ou tapez seulement "
                       "le début du nom.")
            else:
                msg = "Aucun étudiant dans ce niveau pour le moment."
            self.lblAideRech.config(text=msg, style="Erreur.TLabel")
            self.etat.config(text=msg, fg=ROUGE)

    def _detailEtudiant(self):
        mat = self.tabRechEtu.selection()
        self.tabDetail.vider()
        if not mat:
            return
        e = self._etablissement.rechercherParMatricule(mat)
        for m in e.getMatieres():
            moy = m.calculerMoyenne(e)
            for n in e.consulterNotes(m):
                ev = n.evaluation
                self.tabDetail.ajouter((m.intitule, ev.libelle, ev.type.name, f"{n.valeur:g}/{ev.noteMax:g}",
                                        f"{moy:.2f}"), echec=n.surVingt() < 10)

    def _majGroupesRes(self):
        n = self.selRes.niveau()
        self._grpsRes = n.getGroupes() if n else []
        self.cbGrpRes["values"] = [g.nom for g in self._grpsRes]
        if self._grpsRes:
            self.cbGrpRes.current(0)
        self._resultats()

    def _resultats(self):
        if not hasattr(self, "tabRes"):
            return
        self.tabRes.vider()
        portee, m, dep = self.varPortee.get(), self.selRes.matiere(), self.selRes.departement()
        if m is None:
            return
        if portee == "Groupe":
            i = self.cbGrpRes.current()
            if not (0 <= i < len(self._grpsRes)):
                return
            g = self._grpsRes[i]
            res = {e.matricule: m.calculerMoyenne(e) for e in g.getEtudiants() if m.aDesNotes(e)}
            self.lblRes.config(text=f"Groupe {g} – {m.intitule} · moyenne du groupe : {g.calculerMoyenneGroupe(m):.2f}")
        elif portee == "Matière":
            res = m.getResultats()
            self.lblRes.config(text=f"Tous les étudiants notés en {m}")
        else:
            res = dep.getResultats()
            self.lblRes.config(text=f"Département {dep} – moyennes générales de tous ses étudiants")
        for mat, moy in sorted(res.items(), key=lambda x: x[1], reverse=True):
            e = self._etablissement.rechercherParMatricule(mat)
            niv = e.groupe.niveau if e.groupe else None
            self.tabRes.ajouter((mat, e.getNomComplet(), e.groupe.nom if e.groupe else "",
                                 str(niv) if niv else "", f"{moy:.2f}", appreciation(moy)), echec=moy < 10)
