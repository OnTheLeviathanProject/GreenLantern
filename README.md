# Gestion des Notes d'Étudiants

Application de bureau en Python (interface Tkinter) qui permet aux administrateurs d'un institut ou d'une université :

- d'**enregistrer les notes** des étudiants par département, niveau, matière et évaluation (contrôle, TP, examen), avec contrôle des saisies ;
- de **calculer les moyennes** (par matière, générale, par groupe), avec des **coefficients configurables** pour chaque matière ;
- de faire des **recherches rapides** : notes d'un étudiant par nom, matricule ou niveau ; résultats par groupe, matière ou département ;
- de suivre l'établissement sur un **tableau de bord** (indicateurs, histogramme des moyennes, meilleurs étudiants, étudiants à suivre) et d'**exporter** les résultats en CSV.

Projet de Programmation Orientée Objet et Python – IFOAD.
Proposition de solution présentée par **NANGA Bénéwindé Parfait Donald**.

---

## 1. Prérequis

| Élément | Version |
|---|---|
| Python | **3.10 ou plus récent** (testé avec 3.12) |
| Tkinter | fourni avec Python sous Windows et macOS (voir la remarque Linux ci-dessous) |
| PyCharm | Community ou Professional (facultatif) |

Aucune bibliothèque externe n'est nécessaire (`requirements.txt` est vide).

> **Linux** : si `import tkinter` échoue, installez-le : `sudo apt install python3-tk` (Debian/Ubuntu) ou `sudo dnf install python3-tkinter` (Fedora). Dans PyCharm, choisissez l'interpréteur pour lequel Tkinter est installé (par exemple `/usr/bin/python3.15` sous Fedora). Si PyCharm est installé en Flatpak, lancez plutôt l'application depuis un terminal : `python3 main.py`.

## 2. Installation et exécution dans PyCharm

1. Décompressez l'archive `GestionNotes.zip`.
2. Dans PyCharm : **File > Open…**, choisissez le dossier `GestionNotes`, puis **Trust Project**.
3. Vérifiez l'interpréteur : **File > Settings > Project > Python Interpreter** → Python 3.10 ou plus récent.
4. Ouvrez `main.py`, puis clic droit → **Run 'main'** (ou le bouton ▶ vert).
5. Connectez-vous avec un compte de démonstration :

| Identifiant | Mot de passe |
|---|---|
| `admin` | `admin123` |
| `scolarite` | `scol2026` |

## 3. Exécution en ligne de commande

```bash
cd GestionNotes
python main.py          # sous Windows : py main.py
```

## 4. Lancer les tests unitaires

```bash
cd GestionNotes
python -m unittest discover -s tests -t .
```

Dans PyCharm : clic droit sur le dossier `tests` → **Run 'Python tests in tests'**. Résultat attendu : `Ran 11 tests … OK`.

## 5. Organisation du projet

```
GestionNotes/
├── main.py                      point d'entrée
├── modele/                      couche métier (une classe par fichier, conforme au diagramme UML)
│   ├── personne.py              Personne {abstract}
│   ├── etudiant.py              Etudiant
│   ├── administrateur.py        Administrateur
│   ├── etablissement.py         Etablissement
│   ├── departement.py           Departement
│   ├── niveau.py                Niveau
│   ├── groupe.py                Groupe
│   ├── matiere.py               Matiere
│   ├── ponderation.py           Ponderation
│   ├── evaluation.py            Evaluation
│   ├── note.py                  Note
│   ├── type_evaluation.py       TypeEvaluation «enumeration»
│   └── exceptions.py            erreurs de l'application
├── interface/
│   ├── ecran_demarrage.py       écran de démarrage animé
│   ├── polices.py               polices embarquées (Plus Jakarta Sans, Inter, JetBrains Mono)
│   ├── ressources/              logo (PNG, plusieurs tailles) et polices (TTF, licence OFL)
│   └── interface_graphique.py   InterfaceGraphique (Tkinter)
├── donnees/
│   └── jeu_essai.py             données de démonstration chargées au démarrage
├── tests/
│   └── test_modele.py           tests unitaires
├── docs/
│   ├── DOCUMENTATION.md         documentation technique et guide d'utilisation
│   └── captures/                captures d'écran
├── Diagramme_de_classes.drawio   diagramme de classes UML (à ouvrir avec draw.io / diagrams.net)
├── requirements.txt
└── README.md
```

## 6. Limite connue

Comme le permet le sujet, les données sont gardées **en mémoire** dans des collections Python (`list`, `dict`). Elles sont perdues à la fermeture de l'application. Un jeu d'essai (2 départements, 3 niveaux, 8 matières, 20 étudiants, des notes) est rechargé à chaque lancement.

Le diagramme de classes UML est le fichier `Diagramme_de_classes.drawio`, à la racine du projet. Voir `docs/DOCUMENTATION.md` pour l'architecture, les règles de calcul et le guide d'utilisation.
