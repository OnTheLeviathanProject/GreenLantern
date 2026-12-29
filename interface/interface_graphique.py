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

from interface.polices import POLICE_TEXTE, POLICE_TITRE, enregistrerPolices
from interface.ecran_demarrage import (BORDURE, CREME, LOGO_BLEU, LOGO_NUIT, SAUGE, SAUGE_CLAIR, TEXTE_DOUX,
                                      EcranDemarrage, chargerImage, dessinerEmbleme)
from modele import (Administrateur, Departement, Etablissement, Etudiant, Evaluation, GestionNotesErreur,
                    Matiere, Niveau, TypeEvaluation)

TITRE = "Gestion des Notes d'Étudiants"
BLEU, BLEU_FONCE, FOND, GRIS = "#0379B6", "#074667", "#F7F5F0", "#6B7280"   # bleus du logo, fond crème
VERT, ORANGE, ROUGE, BLANC, BORD = "#15803D", "#B45309", "#B42318", "#FFFFFF", "#ECE7DE"
ENCRE = "#1F2937"            # texte principal (presque noir, plus doux que le noir pur)
FAMILLE = "TkDefaultFont"     # police du texte (Inter, embarquée), choisie au démarrage
FAMILLE_TITRE = "TkDefaultFont"  # police des titres et des chiffres (Montserrat, embarquée)
ECHELLE = 1.0                 # facteur d'agrandissement de l'écran (HiDPI), calculé au démarrage


def police(taille: int = 10, gras: bool = False, titre: bool = False) -> tuple:
    famille = FAMILLE_TITRE if titre else FAMILLE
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
class Tableau(ttk.Frame):
    """Treeview avec barre de défilement et en-têtes."""

    def __init__(self, parent, colonnes: list[tuple[str, str, int]], hauteur: int = 12):
        super().__init__(parent)
        self.colonnes = colonnes
        self.arbre = ttk.Treeview(self, columns=[c[0] for c in colonnes], show="headings", height=hauteur)
        self._sens = {}
        for cle, titre, larg in colonnes:
            self.arbre.heading(cle, text=titre.upper(), command=lambda c=cle: self.trier(c))
            self.arbre.column(cle, width=int(larg * ECHELLE), minwidth=50, anchor="w" if larg > 90 else "center")
        sb = ttk.Scrollbar(self, orient="vertical", command=self.arbre.yview)
        self.arbre.configure(yscrollcommand=sb.set)
        self.arbre.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.configure(style="Carte.TFrame")
        self.arbre.tag_configure("pair", background="#FBFAF7")
        self.arbre.tag_configure("echec", foreground="#B91C1C")
        self.arbre.tag_configure("excellent", foreground="#15803D")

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
            self.arbre.heading(c, text=titre.upper() + fleche)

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
        ttk.Label(self, text="Département").grid(row=0, column=0, sticky="w", padx=(0, 4))
        self.cbDep = ttk.Combobox(self, textvariable=self.varDep, state="readonly", width=24)
        self.cbDep.grid(row=0, column=1, padx=(0, 12))
        ttk.Label(self, text="Niveau").grid(row=0, column=2, sticky="w", padx=(0, 4))
        self.cbNiv = ttk.Combobox(self, textvariable=self.varNiv, state="readonly", width=18)
        self.cbNiv.grid(row=0, column=3, padx=(0, 12))
        if avecMatiere:
            ttk.Label(self, text="Matière").grid(row=0, column=4, sticky="w", padx=(0, 4))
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

    def __init__(self, racine: tk.Tk, administrateurs: list[Administrateur]):
        super().__init__(racine)
        self.administrateurs = administrateurs
        self.admin: Administrateur | None = None
        self.title("Connexion – " + TITRE)
        self.resizable(False, False)
        self.configure(bg=CREME)
        e = ECHELLE
        conteneur = tk.Frame(self, bg=CREME, padx=int(36 * e), pady=int(28 * e))
        conteneur.pack()
        # logo de l'application (emblème dessiné en secours si l'image manque)
        self.logo = chargerImage("icone_128.png" if e >= 1.4 else "icone_96.png")
        if self.logo:
            tk.Label(conteneur, image=self.logo, bg=CREME).pack()
        else:
            taille = int(96 * e)
            cv = tk.Canvas(conteneur, width=taille, height=taille, bg=CREME, highlightthickness=0)
            cv.pack()
            dessinerEmbleme(cv, taille / 2, taille / 2, taille * 0.40, 1.0, fond=CREME)
        tk.Label(conteneur, text=TITRE, bg=CREME, fg=LOGO_NUIT, font=police(17, True, titre=True)).pack(pady=(10, 0))
        tk.Label(conteneur, text="Espace administrateur", bg=CREME, fg=TEXTE_DOUX, font=police(11)).pack(
            pady=(2, int(18 * e)))
        # carte blanche
        carte = tk.Frame(conteneur, bg=BLANC, highlightthickness=1, highlightbackground=BORDURE, highlightcolor=BORDURE,
                         padx=int(24 * e), pady=int(20 * e))
        carte.pack(fill="x")
        self.varId, self.varMdp = tk.StringVar(), tk.StringVar()
        eId = self._champ(carte, "IDENTIFIANT", self.varId)
        self.eMdp = self._champ(carte, "MOT DE PASSE", self.varMdp, secret=True)
        ligne = tk.Frame(carte, bg=BLANC)
        ligne.pack(fill="x")
        self.varVoir = tk.BooleanVar(value=False)
        tk.Checkbutton(ligne, text="Afficher le mot de passe", variable=self.varVoir, command=self._basculer,
                       bg=BLANC, fg=TEXTE_DOUX, activebackground=BLANC, selectcolor=BLANC, bd=0,
                       highlightthickness=0, font=police(9)).pack(side="left")
        self.msg = tk.Label(carte, text="", bg=BLANC, fg=ROUGE, font=police(10))
        self.msg.pack(fill="x", pady=(8, 0))
        bouton = tk.Button(carte, text="Se connecter   →", command=self._valider, bg=LOGO_NUIT, fg=BLANC,
                           activebackground=LOGO_BLEU, activeforeground=BLANC, relief="flat", bd=0,
                           font=police(12, True), cursor="hand2", pady=int(10 * e))
        bouton.pack(fill="x", pady=(8, 0))
        # encart d'aide, dans l'esprit des encarts « informatifs » (fond vert sauge)
        aide = tk.Frame(conteneur, bg=SAUGE_CLAIR, padx=int(14 * e), pady=int(10 * e))
        aide.pack(fill="x", pady=(int(16 * e), 0))
        tk.Label(aide, text="Compte de démonstration", bg=SAUGE_CLAIR, fg=SAUGE, font=police(10, True)).pack(
            anchor="w")
        tk.Label(aide, text="Identifiant : admin   ·   Mot de passe : admin123", bg=SAUGE_CLAIR, fg=TEXTE_DOUX,
                 font=police(10)).pack(anchor="w")
        tk.Label(conteneur, text="Institut IFOAD · Ouagadougou", bg=CREME, fg=TEXTE_DOUX, font=police(9)).pack(
            pady=(int(14 * e), 0))
        self.bind("<Return>", lambda _e: self._valider())
        self.bind("<Escape>", lambda _e: self._annuler())
        self.protocol("WM_DELETE_WINDOW", self._annuler)
        # Pas de transient() : la fenêtre principale est cachée pendant la connexion et,
        # sous Linux, une fenêtre « transient » d'une fenêtre cachée reste invisible.
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2
        y = (self.winfo_screenheight() - self.winfo_reqheight()) // 3
        self.geometry(f"+{x}+{y}")
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(300, lambda: self.attributes("-topmost", False))
        eId.focus_force()
        self.grab_set()

    def _champ(self, parent, libelle: str, var: tk.StringVar, secret: bool = False) -> tk.Entry:
        tk.Label(parent, text=libelle, bg=BLANC, fg=TEXTE_DOUX, font=police(9, True)).pack(anchor="w")
        champ = tk.Entry(parent, textvariable=var, show="•" if secret else "", width=30, font=police(12),
                         bg=BLANC, fg=LOGO_NUIT, insertbackground=LOGO_NUIT, relief="flat", highlightthickness=1,
                         highlightbackground=BORDURE, highlightcolor=LOGO_BLEU)
        champ.pack(fill="x", ipady=int(7 * ECHELLE), pady=(4, 12))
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


# =============================================================================== fenêtre principale
class InterfaceGraphique:
    """Fenêtre principale à onglets (diagramme : InterfaceGraphique «Tkinter» —pilote→ Etablissement)."""

    def __init__(self, etablissement: Etablissement, administrateurs: list[Administrateur]) -> None:
        self._etablissement = etablissement
        self._administrateurs = administrateurs
        self._admin: Administrateur | None = None
        enregistrerPolices()            # Montserrat et Inter, avant la création de la fenêtre Tk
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
        global FAMILLE, FAMILLE_TITRE, ECHELLE
        dispo = set(tkfont.families(self.fenetre))
        FAMILLE = next((f for f in (POLICE_TEXTE, "Segoe UI", "Cantarell", "Noto Sans", "Ubuntu", "DejaVu Sans",
                                    "Helvetica") if f in dispo), "TkDefaultFont")
        FAMILLE_TITRE = POLICE_TITRE if POLICE_TITRE in dispo else FAMILLE
        for nom in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            try:
                tkfont.nametofont(nom).configure(family=FAMILLE, size=10)
            except tk.TclError:
                pass
        ligne = tkfont.Font(family=FAMILLE, size=10).metrics("linespace")
        ECHELLE = max(1.0, ligne / 17)
        st = ttk.Style(self.fenetre)
        if "clam" in st.theme_names():
            st.theme_use("clam")
        self.fenetre.configure(bg=FOND)
        st.configure(".", font=police(), background=FOND, foreground=ENCRE, bordercolor=BORD,
                     lightcolor=BLANC, darkcolor=BORD, troughcolor=FOND, focuscolor=BLEU)
        st.configure("TFrame", background=FOND)
        st.configure("Carte.TFrame", background=BLANC)
        st.configure("TLabel", background=FOND, foreground=ENCRE)
        st.configure("TRadiobutton", background=FOND, foreground=ENCRE)
        st.map("TRadiobutton", background=[("active", FOND)])
        # cadres sans bordure : seul le titre de section structure la page
        st.configure("TLabelframe", background=FOND, borderwidth=0, relief="flat")
        st.configure("TLabelframe.Label", background=FOND, foreground=BLEU_FONCE, font=police(11, True, titre=True))
        st.configure("Page.TLabel", font=police(20, True, titre=True), foreground=BLEU_FONCE)
        st.configure("Titre.TLabel", font=police(16, True, titre=True), foreground=BLEU_FONCE)
        st.configure("Section.TLabel", font=police(11, True, titre=True), foreground=BLEU_FONCE)
        st.configure("Info.TLabel", foreground=GRIS)
        st.configure("Treeview", rowheight=int(ligne * 2.0), font=police(), background=BLANC,
                     fieldbackground=BLANC, foreground=ENCRE, borderwidth=0, relief="flat")
        st.configure("Treeview.Heading", font=police(9, True), background=BLANC, foreground=GRIS,
                     padding=(8, int(ligne * 0.55)), relief="flat", borderwidth=0)
        st.map("Treeview", background=[("selected", BLEU_FONCE)], foreground=[("selected", BLANC)])
        st.map("Treeview.Heading", background=[("active", "#F3F1EC")])
        st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])     # pas de cadre autour
        st.configure("TButton", padding=(16, int(ligne * 0.45)), background=BLANC, foreground=ENCRE,
                     bordercolor=BORD, relief="flat")
        st.map("TButton", background=[("active", "#F3F1EC")])
        st.configure("Accent.TButton", background=BLEU_FONCE, foreground=BLANC, bordercolor=BLEU_FONCE,
                     font=police(10, True))
        st.map("Accent.TButton", background=[("active", BLEU)])
        st.configure("TCombobox", padding=6, fieldbackground=BLANC, background=BLANC, arrowcolor=GRIS)
        st.map("TCombobox", fieldbackground=[("readonly", BLANC)], selectbackground=[("readonly", BLANC)],
               selectforeground=[("readonly", ENCRE)])
        st.configure("TEntry", padding=6, fieldbackground=BLANC)
        st.configure("TSpinbox", padding=6, fieldbackground=BLANC, arrowcolor=GRIS)
        st.configure("Vertical.TScrollbar", background=FOND, troughcolor=FOND, bordercolor=FOND, arrowcolor=GRIS,
                     lightcolor=FOND, darkcolor=FOND)
        # onglets masqués : la navigation est une barre de liens minimaliste (voir _construire)
        st.layout("Minimal.TNotebook.Tab", [])
        st.configure("Minimal.TNotebook", background=FOND, borderwidth=0, bordercolor=FOND, lightcolor=FOND,
                     darkcolor=FOND, tabmargins=0)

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

    def afficherMessage(self, texte: str, erreur: bool = False) -> None:
        """Affiche un message dans la barre d'état (et une boîte de dialogue en cas d'erreur)."""
        self.etat.config(text=texte, fg=ROUGE if erreur else GRIS)
        if erreur:
            messagebox.showerror(TITRE, texte, parent=self.fenetre)

    # ------------------------------------------------------------------ construction
    def _construire(self):
        e = ECHELLE
        marge = int(36 * e)
        # en-tête clair : logo, titre, utilisateur et déconnexion discrète
        entete = tk.Frame(self.fenetre, bg=FOND, padx=marge, pady=int(18 * e))
        entete.pack(fill="x")
        self.logoBandeau = chargerImage("icone_48.png" if ECHELLE >= 1.4 else "icone_32.png")
        if self.logoBandeau:
            tk.Label(entete, image=self.logoBandeau, bg=FOND).pack(side="left")
        tk.Label(entete, text=TITRE, bg=FOND, fg=BLEU_FONCE, font=police(13, True, titre=True)).pack(
            side="left", padx=(int(12 * e), 0))
        tk.Label(entete, text=f"   {self._etablissement.nom}", bg=FOND, fg=GRIS, font=police(10)).pack(side="left")
        lien = tk.Label(entete, text="Déconnexion", bg=FOND, fg=BLEU, font=police(10, True), cursor="hand2")
        lien.pack(side="right")
        lien.bind("<Button-1>", lambda _e: self._deconnexion())
        lien.bind("<Enter>", lambda _e: lien.config(font=police(10, True) + ("underline",)))
        lien.bind("<Leave>", lambda _e: lien.config(font=police(10, True)))
        self.lblUtilisateur = tk.Label(entete, bg=FOND, fg=GRIS, font=police(10))
        self.lblUtilisateur.pack(side="right", padx=(0, int(20 * e)))
        self._majUtilisateur()
        # navigation : liens texte, l'onglet actif est souligné
        nav = tk.Frame(self.fenetre, bg=FOND, padx=marge)
        nav.pack(fill="x")
        tk.Frame(self.fenetre, bg=BORD, height=1).pack(fill="x")
        # barre d'état discrète
        self.etat = tk.Label(self.fenetre, text="", bg=FOND, fg=GRIS, font=police(9), anchor="w", padx=marge,
                             pady=int(8 * e))
        self.etat.pack(fill="x", side="bottom")
        self.onglets = ttk.Notebook(self.fenetre, style="Minimal.TNotebook")
        self.onglets.pack(fill="both", expand=True, padx=marge, pady=(int(26 * e), 0))
        self.ongBord = ttk.Frame(self.onglets)
        self.ongSaisie = ttk.Frame(self.onglets)
        self.ongEtudiants = ttk.Frame(self.onglets)
        self.ongCoef = ttk.Frame(self.onglets)
        self.ongMoyennes = ttk.Frame(self.onglets)
        self.ongRecherche = ttk.Frame(self.onglets)
        self._liens = {}
        for f, t in ((self.ongBord, "Vue d'ensemble"), (self.ongSaisie, "Saisie des notes"),
                     (self.ongEtudiants, "Étudiants"), (self.ongCoef, "Coefficients"),
                     (self.ongMoyennes, "Moyennes"), (self.ongRecherche, "Recherche")):
            self.onglets.add(f, text=t)
            item = tk.Frame(nav, bg=FOND, cursor="hand2")
            item.pack(side="left", padx=(0, int(30 * e)))
            lbl = tk.Label(item, text=t, bg=FOND, fg=GRIS, font=police(10), cursor="hand2", pady=int(8 * e))
            lbl.pack()
            trait = tk.Frame(item, bg=FOND, height=max(2, int(2 * e)))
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
            lbl.config(fg=BLEU_FONCE if actif else GRIS, font=police(10, actif))
            trait.config(bg=BLEU if actif else FOND)

    def _entete(self, f, titre: str, sousTitre: str | None = None):
        """Titre de page (grand, en Montserrat) + une ligne d'explication, puis de l'espace."""
        ttk.Label(f, text=titre, style="Page.TLabel").pack(anchor="w")
        if sousTitre:
            ttk.Label(f, text=sousTitre, style="Info.TLabel").pack(anchor="w", pady=(4, 0))
        ttk.Frame(f, height=int(22 * ECHELLE)).pack()

    def _majUtilisateur(self):
        self.lblUtilisateur.config(text=self._admin.getNomComplet())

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
        self._entete(f, "Vue d'ensemble", f"{self._etablissement.nom} · résultats de l'année en cours")
        self.cartes = tk.Frame(f, bg=FOND)
        self.cartes.pack(fill="x")
        bas = ttk.Frame(f)
        bas.pack(fill="both", expand=True, pady=(int(28 * e), int(10 * e)))
        gauche = ttk.Frame(bas)
        gauche.pack(side="left", fill="both", expand=True)
        ttk.Label(gauche, text="Moyenne par matière", style="Section.TLabel").pack(anchor="w")
        self.graphique = tk.Canvas(gauche, bg=FOND, highlightthickness=0)
        self.graphique.pack(fill="both", expand=True, pady=(int(10 * e), 0))
        self.graphique.bind("<Configure>", lambda _e: self._dessinerGraphique())
        droite = ttk.Frame(bas)
        droite.pack(side="left", fill="both", padx=(int(40 * e), 0))
        ttk.Label(droite, text="Meilleures moyennes", style="Section.TLabel").pack(anchor="w")
        self.tabTop = Tableau(droite, [("rang", "", 40), ("nom", "Étudiant", 210), ("niv", "Niveau", 80),
                                       ("moy", "Moyenne", 80)], hauteur=5)
        self.tabTop.pack(fill="x", pady=(int(10 * e), int(24 * e)))
        ttk.Label(droite, text="À suivre", style="Section.TLabel").pack(anchor="w")
        self.tabAlerte = Tableau(droite, [("nom", "Étudiant", 210), ("niv", "Niveau", 80),
                                          ("moy", "Moyenne", 80), ("mat", "< 10", 50)], hauteur=4)
        self.tabAlerte.pack(fill="both", expand=True, pady=(int(10 * e), 0))
        self._majTableauDeBord()

    def _carte(self, titre: str, valeur: str, detail: str, couleur: str = BLEU_FONCE):
        e = ECHELLE
        c = tk.Frame(self.cartes, bg=BLANC, padx=int(24 * e), pady=int(20 * e))
        c.pack(side="left", fill="both", expand=True, padx=(0, int(18 * e)))
        tk.Label(c, text=titre.upper(), bg=BLANC, fg=GRIS, font=police(9, True)).pack(anchor="w")
        tk.Label(c, text=valeur, bg=BLANC, fg=couleur, font=police(26, True, titre=True)).pack(
            anchor="w", pady=(int(6 * e), int(2 * e)))
        tk.Label(c, text=detail, bg=BLANC, fg=GRIS, font=police(9)).pack(anchor="w")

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
        fnt = tkfont.Font(family=FAMILLE, size=10)
        gras = tkfont.Font(family=FAMILLE, size=10, weight="bold")
        marge_g = max(fnt.measure(nom) for nom, _ in stats) + int(20 * ECHELLE)
        marge_d = gras.measure("20.00") + int(16 * ECHELLE)
        pas = min(40 * ECHELLE, (h - 30) / len(stats))
        larg = w - marge_g - marge_d
        epais = max(6, pas * 0.32)
        x10 = marge_g + larg / 2
        bas = pas * len(stats)
        cv.create_line(x10, 0, x10, bas, fill=BORD, dash=(3, 4))
        cv.create_text(x10, bas + 12, text="10 / 20", fill=GRIS, font=police(8))
        for i, (nom, moy) in enumerate(stats):
            yc = i * pas + pas / 2
            cv.create_text(marge_g - int(14 * ECHELLE), yc, text=nom, anchor="e", fill=GRIS, font=fnt)
            cv.create_line(marge_g, yc, marge_g + larg, yc, fill="#EFEBE4", width=epais, capstyle="round")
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
            self.afficherMessage(str(err), erreur=True)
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
        self._entete(f, "Saisie des notes", "Choisissez une évaluation, puis un étudiant.")
        self.selSaisie = SelecteurCursus(f, self._etablissement, quandChange=self._chargerEvaluations)
        self.selSaisie.pack(anchor="w")
        ligne = ttk.Frame(f)
        ligne.pack(anchor="w", pady=10)
        ttk.Label(ligne, text="Évaluation").pack(side="left", padx=(0, 4))
        self.cbEval = ttk.Combobox(ligne, state="readonly", width=44)
        self.cbEval.pack(side="left")
        self.cbEval.bind("<<ComboboxSelected>>", lambda _e: self._chargerNotes())
        ttk.Button(ligne, text="+ Nouvelle évaluation", command=self._nouvelleEvaluation).pack(side="left", padx=8)
        self.lblEval = ttk.Label(ligne, text="", style="Info.TLabel")
        self.lblEval.pack(side="left", padx=8)

        corps = ttk.Frame(f)
        corps.pack(fill="both", expand=True)
        self.tabNotes = Tableau(corps, [("mat", "Matricule", 110), ("nom", "Nom et prénom", 240),
                                        ("grp", "Groupe", 70), ("note", "Note", 80), ("date", "Saisie le", 100)])
        self.tabNotes.pack(side="left", fill="both", expand=True)
        self.tabNotes.arbre.bind("<<TreeviewSelect>>", lambda _e: self._noteSelectionnee())

        form = ttk.LabelFrame(corps, text="Note de l'étudiant sélectionné", padding=12)
        form.pack(side="left", fill="y", padx=(12, 0))
        self.lblEtuSaisie = ttk.Label(form, text="(choisir un étudiant)", width=30)
        self.lblEtuSaisie.pack(anchor="w", pady=(0, 8))
        ttk.Label(form, text="Note").pack(anchor="w")
        self.varNote = tk.StringVar()
        eNote = ttk.Entry(form, textvariable=self.varNote, width=12)
        eNote.pack(anchor="w", pady=(0, 10))
        eNote.bind("<Return>", lambda _e: self._enregistrerNote())
        ttk.Button(form, text="Enregistrer", style="Accent.TButton",
                   command=self._enregistrerNote).pack(fill="x", pady=2)
        ttk.Button(form, text="Supprimer la note", command=self._supprimerNote).pack(fill="x", pady=2)
        ttk.Label(form, text="Valeurs admises : de 0 à la note\nmaximale (virgule ou point).",
                  style="Info.TLabel").pack(anchor="w", pady=(12, 0))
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

    def _noteSelectionnee(self):
        mat, ev = self.tabNotes.selection(), self._evaluation()
        if not mat:
            return
        e = self._etablissement.rechercherParMatricule(mat)
        self.lblEtuSaisie.config(text=e.getNomComplet())
        n = ev.noteDe(e) if ev else None
        self.varNote.set(f"{n.valeur:g}" if n else "")

    def _enregistrerNote(self):
        mat, ev = self.tabNotes.selection(), self._evaluation()
        if not ev or not mat:
            self.afficherMessage("Choisissez une évaluation puis un étudiant.", erreur=True)
            return
        e = self._etablissement.rechercherParMatricule(mat)
        valeur = self.varNote.get().strip().replace(",", ".")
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
        self._entete(f, "Étudiants", "Inscriptions, groupes et suppressions.")
        form = ttk.LabelFrame(f, text="Inscrire un étudiant", padding=12)
        form.pack(fill="x")
        self.varsEtu = {k: tk.StringVar() for k in ("mat", "nom", "prenom", "naiss")}
        champs = (("Matricule", "mat"), ("Nom", "nom"), ("Prénom", "prenom"), ("Né(e) le (JJ/MM/AAAA)", "naiss"))
        for i, (lab, k) in enumerate(champs):
            ttk.Label(form, text=lab).grid(row=0, column=2 * i, sticky="w", padx=(0, 4))
            ttk.Entry(form, textvariable=self.varsEtu[k], width=16).grid(row=0, column=2 * i + 1, padx=(0, 12))
        self.selEtu = SelecteurCursus(form, self._etablissement, avecMatiere=False, quandChange=self._majGroupes)
        self.selEtu.grid(row=1, column=0, columnspan=6, sticky="w", pady=(10, 0))
        ttk.Label(form, text="Groupe").grid(row=1, column=6, sticky="e", pady=(10, 0), padx=(0, 4))
        self.cbGrpEtu = ttk.Combobox(form, state="readonly", width=14)
        self.cbGrpEtu.grid(row=1, column=7, sticky="w", pady=(10, 0))
        ttk.Button(form, text="Inscrire", style="Accent.TButton", command=self._inscrire).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(12, 0))
        self._majGroupes()

        barre = ttk.Frame(f)
        barre.pack(fill="x", pady=(12, 6))
        ttk.Label(barre, text="Étudiants inscrits", style="Section.TLabel").pack(side="left")
        ttk.Button(barre, text="Supprimer l'étudiant sélectionné", command=self._supprimerEtudiant).pack(side="right")
        ttk.Button(barre, text="Changer de groupe", command=self._changerGroupe).pack(side="right", padx=6)
        self.tabEtu = Tableau(f, [("mat", "Matricule", 110), ("nom", "Nom", 150), ("prenom", "Prénom", 150),
                                  ("naiss", "Naissance", 100), ("dep", "Département", 150), ("niv", "Niveau", 140),
                                  ("grp", "Groupe", 80)], hauteur=14)
        self.tabEtu.pack(fill="both", expand=True)
        self._chargerEtudiants()

    def _majGroupes(self):
        n = self.selEtu.niveau()
        self._grpsEtu = n.getGroupes() if n else []
        self.cbGrpEtu["values"] = [g.nom for g in self._grpsEtu]
        if self._grpsEtu:
            self.cbGrpEtu.current(0)

    def _chargerEtudiants(self):
        self.tabEtu.vider()
        for e in self._etablissement.getEtudiants():
            g = e.groupe
            niv = g.niveau if g else None
            dep = niv.departement if niv else None
            self.tabEtu.ajouter((e.matricule, e.nom, e.prenom, f"{e.dateNaissance:%d/%m/%Y}",
                                 dep.nom if dep else "", niv.libelle if niv else "", g.nom if g else ""),
                                iid=e.matricule)

    def _inscrire(self):
        v = {k: x.get() for k, x in self.varsEtu.items()}
        i = self.cbGrpEtu.current()
        if not (0 <= i < len(self._grpsEtu)):
            self.afficherMessage("Choisissez un groupe.", erreur=True)
            return

        def action():
            e = Etudiant(v["mat"], v["nom"], v["prenom"], lireDate(v["naiss"]))
            self._etablissement.inscrireEtudiant(e)
            self._grpsEtu[i].ajouterEtudiant(e)

        if self._tenter(action, f"Étudiant {v['mat'].upper()} inscrit."):
            for x in self.varsEtu.values():
                x.set("")
            self._rafraichirTout()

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
        self._entete(f, "Coefficients", "Poids des contrôles, TP et examens dans la moyenne de chaque matière.")
        self.selCoef = SelecteurCursus(f, self._etablissement, quandChange=self._chargerCoefficients)
        self.selCoef.pack(anchor="w")
        cadre = ttk.LabelFrame(f, text="Pondération", padding=16)
        cadre.pack(anchor="w", pady=12)
        self.varsCoef = {t: tk.StringVar() for t in TypeEvaluation}
        for r, t in enumerate(TypeEvaluation):
            ttk.Label(cadre, text=f"Coefficient {t.value}").grid(row=r, column=0, sticky="w", pady=4, padx=(0, 12))
            ttk.Spinbox(cadre, from_=0, to=10, increment=0.5, textvariable=self.varsCoef[t], width=8).grid(
                row=r, column=1, pady=4)
        ttk.Button(cadre, text="Enregistrer les coefficients", style="Accent.TButton",
                   command=self._enregistrerCoefficients).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.lblCoef = ttk.Label(f, text="", style="Info.TLabel")
        self.lblCoef.pack(anchor="w")
        ttk.Label(f, text="Calcul : moyenne de chaque type d'évaluation, puis moyenne pondérée par ces coefficients.\n"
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
        self._entete(f, "Moyennes et classements")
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
        self._entete(f, "Recherche")
        haut = ttk.LabelFrame(f, text="Notes d'un étudiant (par nom, matricule ou niveau)", padding=10)
        haut.pack(fill="x")
        ligne = ttk.Frame(haut)
        ligne.pack(fill="x")
        self.varCritere = tk.StringVar(value="Nom")
        for c in ("Nom", "Matricule", "Niveau"):
            ttk.Radiobutton(ligne, text=c, value=c, variable=self.varCritere,
                            command=self._critereChange).pack(side="left", padx=(0, 8))
        self.varTexte = tk.StringVar()
        self.eRech = ttk.Entry(ligne, textvariable=self.varTexte, width=24)
        self.eRech.pack(side="left", padx=8)
        self.eRech.bind("<Return>", lambda _e: self._rechercherEtudiants())
        self.selRech = SelecteurCursus(ligne, self._etablissement, avecMatiere=False)
        ttk.Button(ligne, text="Rechercher", style="Accent.TButton",
                   command=self._rechercherEtudiants).pack(side="right")
        zone = ttk.Frame(haut)
        zone.pack(fill="both", expand=True, pady=(8, 0))
        self.tabRechEtu = Tableau(zone, [("mat", "Matricule", 100), ("nom", "Nom et prénom", 200),
                                         ("niv", "Niveau", 120), ("moy", "Moy. gén.", 80)], hauteur=6)
        self.tabRechEtu.pack(side="left", fill="both", expand=True)
        self.tabRechEtu.arbre.bind("<<TreeviewSelect>>", lambda _e: self._detailEtudiant())
        self.tabDetail = Tableau(zone, [("mat", "Matière", 150), ("ev", "Évaluation", 130), ("type", "Type", 80),
                                        ("note", "Note", 70), ("moy", "Moy. matière", 90)], hauteur=6)
        self.tabDetail.pack(side="left", fill="both", expand=True, padx=(10, 0))

        bas = ttk.LabelFrame(f, text="Résultats par groupe, matière ou département", padding=10)
        bas.pack(fill="both", expand=True, pady=(10, 0))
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
        ttk.Label(ligne2b, text="Groupe").pack(side="left", padx=(12, 4))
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

    def _critereChange(self):
        if self.varCritere.get() == "Niveau":
            self.eRech.pack_forget()
            self.selRech.pack(side="left", padx=8)
        else:
            self.selRech.pack_forget()
            self.eRech.pack(side="left", padx=8)

    def _rechercherEtudiants(self):
        self.tabRechEtu.vider()
        self.tabDetail.vider()
        crit = self.varCritere.get()
        try:
            if crit == "Matricule":
                res = [self._etablissement.rechercherParMatricule(self.varTexte.get())]
            elif crit == "Nom":
                res = self._etablissement.rechercherParNom(self.varTexte.get())
            else:
                niv = self.selRech.niveau()
                res = niv.rechercherEtudiants() if niv else []
        except GestionNotesErreur as err:
            self.afficherMessage(str(err), erreur=True)
            return
        for e in res:
            niv = e.groupe.niveau if e.groupe else None
            moy = e.calculerMoyenneGenerale() if e.getMatieres() else None
            self.tabRechEtu.ajouter((e.matricule, e.getNomComplet(), str(niv) if niv else "",
                                     f"{moy:.2f}" if moy is not None else "—"), iid=e.matricule,
                                    echec=moy is not None and moy < 10)
        self.afficherMessage(f"{len(res)} étudiant(s) trouvé(s).")
        if len(res) == 1:
            self.tabRechEtu.arbre.selection_set(res[0].matricule)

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
