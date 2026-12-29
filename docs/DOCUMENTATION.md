# Documentation – Application de Gestion des Notes d'Étudiants

Projet de Programmation Orientée Objet et Python – IFOAD
Proposition de solution présentée par **NANGA Bénéwindé Parfait Donald**

---

## 1. Objectif

L'application permet aux administrateurs d'un institut ou d'une université de stocker et de traiter les notes des étudiants : saisie des notes par matière, département et niveau, calcul des moyennes avec des coefficients configurables, et recherche rapide des résultats.

## 2. Architecture

Le code suit le diagramme de classes validé (`Diagramme_de_classes.drawio`, à la racine du projet). Il est organisé en deux couches :

| Couche | Paquet | Rôle |
|---|---|---|
| Présentation | `interface/` | Fenêtres Tkinter. Elle lit les saisies, appelle les classes métier et affiche les résultats. Elle ne fait aucun calcul. |
| Métier | `modele/` | Les classes du domaine. **Chaque classe porte ses propres responsabilités** : pas de classe « gestionnaire » unique. |

Le paquet `donnees/` construit un jeu d'essai, et `tests/` vérifie la couche métier.

### 2.1 Correspondance diagramme ↔ code

| Classe UML | Fichier | Responsabilités principales |
|---|---|---|
| Personne {abstract} | `modele/personne.py` | nom, prénom ; `getNomComplet()`. Ne peut pas être instanciée. |
| Etudiant | `modele/etudiant.py` | `consulterNotes()`, `calculerMoyenneMatiere()`, `calculerMoyenneGenerale()` |
| Administrateur | `modele/administrateur.py` | `seConnecter()` (mot de passe haché SHA-256), `saisirNote()`, `modifierNote()`, `supprimerNote()` |
| Etablissement | `modele/etablissement.py` | CRUD des étudiants, `rechercherParMatricule()`, `rechercherParNom()` |
| Departement | `modele/departement.py` | `ajouterNiveau()`, `getResultats()` |
| Niveau | `modele/niveau.py` | `ajouterMatiere()`, `ajouterGroupe()`, `rechercherEtudiants()`, `classerEtudiants()` |
| Groupe | `modele/groupe.py` | `ajouterEtudiant()`, `retirerEtudiant()`, `calculerMoyenneGroupe()` |
| Matiere | `modele/matiere.py` | `ajouterEvaluation()`, `calculerMoyenne()`, `getResultats()` |
| Ponderation | `modele/ponderation.py` | `setCoefficient()`, `getCoefficient()` (contrôle, TP, examen) |
| Evaluation | `modele/evaluation.py` | `ajouterNote()` (une note par étudiant), `calculerMoyenne()` |
| Note | `modele/note.py` | `estValide()`, `modifier()` (validation de la valeur) |
| TypeEvaluation «enumeration» | `modele/type_evaluation.py` | CONTROLE, TP, EXAMEN |
| (présentation) EcranDemarrage | `interface/ecran_demarrage.py` | écran de démarrage animé et emblème de l'application |
| InterfaceGraphique «Tkinter» | `interface/interface_graphique.py` | `lancer()`, `afficherSaisieNotes()`, `afficherMoyennes()`, `afficherRecherche()`, `afficherMessage()` |

### 2.2 Comment les associations deviennent du code

Dans le diagramme, les associations sont portées par les liens et ne sont pas répétées en attribut. Dans le code, chaque lien devient une **collection Python** ou une **référence privée** du côté qui en a besoin :

| Lien UML | Réalisation Python |
|---|---|
| Etablissement ◆ Departement (comprend) | `Etablissement._departements : list` |
| Etablissement ◇ Etudiant (inscrit) | `Etablissement._etudiants : dict` indexé par matricule (équivalent d'une HashMap : recherche immédiate) |
| Departement ◆ Niveau (propose) | `Departement._niveaux : list` |
| Niveau ◆ Matiere (enseigne) / Niveau ◆ Groupe (est réparti en) | `Niveau._matieres`, `Niveau._groupes` |
| Groupe ◇ Etudiant (regroupe) | `Groupe._etudiants` et, dans l'autre sens, `Etudiant._groupe` |
| Matiere ◆ Ponderation / Matiere ◆ Evaluation | `Matiere._ponderation`, `Matiere._evaluations` |
| Evaluation ◆ Note (contient) | `Evaluation._notes` ; la note garde `_evaluation` |
| Etudiant — Note (obtient) | `Etudiant._notes` ; la note garde `_etudiant` |
| Administrateur — Note (saisit) | `Note._administrateur` |
| Personne ◁ Etudiant, Administrateur | héritage Python (`class Etudiant(Personne)`) |

Les compositions se voient aussi dans le comportement : supprimer un étudiant efface ses notes, et une note ne peut être créée que par `Evaluation.ajouterNote()`.

### 2.3 Principes de programmation orientée objet appliqués

- **Encapsulation** : tous les attributs sont privés (préfixe `_`). Ils sont lus par des propriétés et modifiés seulement par des méthodes qui les contrôlent.
- **Héritage et abstraction** : `Personne` est une classe abstraite (`ABC`) dont héritent `Etudiant` et `Administrateur`.
- **Répartition des responsabilités** : chaque calcul est fait par la classe qui possède les données (la matière calcule sa moyenne, le groupe la sienne, etc.).
- **Exceptions métier** : `NoteInvalideErreur`, `DonneeInvalideErreur`, `DoublonErreur`, `IntrouvableErreur`, toutes dérivées de `GestionNotesErreur`. L'interface les attrape et affiche un message clair.

## 3. Règles de gestion

### 3.1 Validation des saisies

| Donnée | Règle |
|---|---|
| Note | Nombre (virgule ou point accepté) compris entre 0 et la note maximale de l'évaluation (20 par défaut). Une seule note par étudiant et par évaluation. |
| Matricule | 3 à 15 caractères (lettres, chiffres, tiret), unique dans l'établissement |
| Nom, prénom | obligatoires (le nom est mis en majuscules) |
| Date | format `JJ/MM/AAAA` ; une date de naissance doit être passée et donner un âge de 15 à 80 ans |
| Coefficient | nombre positif ou nul |
| Mot de passe | au moins 4 caractères, stocké haché (SHA-256) |

### 3.2 Calcul des moyennes

**Moyenne d'un étudiant dans une matière** (`Matiere.calculerMoyenne`) :

1. pour chaque type d'évaluation (contrôle, TP, examen), on fait la moyenne des notes de ce type, ramenées sur 20 ;
2. on fait la moyenne de ces trois moyennes, pondérée par les coefficients de la matière.

> Exemple : contrôle 10, TP 14, examen 12, coefficients 1 / 1 / 2 → (10×1 + 14×1 + 12×2) / 4 = **12,00**

Un type sans note, ou de coefficient 0, n'entre pas dans le calcul.

**Moyenne générale** (`Etudiant.calculerMoyenneGenerale`) : moyenne des moyennes de matières, pondérée par les crédits de chaque matière.

**Moyenne d'un groupe** (`Groupe.calculerMoyenneGroupe`) : moyenne des moyennes des étudiants notés du groupe dans la matière.

**Appréciation affichée** : Très bien (≥ 16), Bien (≥ 14), Assez bien (≥ 12), Passable (≥ 10), Insuffisant (< 10, affiché en rouge).

## 4. Guide d'utilisation

### 4.1 Écran de démarrage et connexion

Au lancement, un écran de démarrage animé (environ 2 secondes, un clic ou une touche le passe) présente le logo de l'application (`interface/ecran_demarrage.py`) : un anneau bleu se trace autour du logo, le logo monte et se révèle, une étincelle s'allume à son coin, puis le titre apparaît lettre par lettre au-dessus d'une barre de chargement. L'animation tourne à environ 60 images par seconde avec des courbes d'accélération (ease-out, effet ressort) et un fondu d'entrée et de sortie.

Le logo, dans sa version minimaliste (carré arrondi bleu nuit, petite toque, « GN »), est rangé dans `interface/ressources/` en PNG à fond transparent, en plusieurs tailles (Tkinter ne redimensionne pas les images en douceur ; la bonne taille est choisie selon l'écran). Si une image manque, un emblème dessiné en code la remplace. Le logo sert aussi d'icône de fenêtre et apparaît dans le bandeau.

La fenêtre de connexion suit la maquette : fond gris clair, logo, titre en Plus Jakarta Sans, carte blanche avec les champs (libellés en petites capitales), bouton bleu nuit « Se connecter → », encart bleu pâle rappelant le compte de démonstration (identifiants en JetBrains Mono).

![Connexion](captures/06_connexion.png) En cas d'erreur, un message s'affiche et la fenêtre fait une petite secousse. Une case permet d'afficher le mot de passe. Compte de démonstration : `admin` / `admin123`.

### 4.2 Onglet « Tableau de bord »

![Tableau de bord](captures/00_tableau_de_bord.png)

Vue d'ensemble recalculée à chaque ouverture de l'onglet :
- quatre indicateurs : étudiants, moyenne générale, taux de réussite, notes saisies ;
- la moyenne de chaque matière en barres horizontales (bleu nuit, rouge sous 10, repère discret à 10/20) ;
- les 5 meilleures moyennes et la liste des étudiants à suivre (moyenne générale < 10, ou au moins une matière sous 10).

Le lien **Déconnexion**, en haut à droite, ramène à la fenêtre de connexion.

### 4.3 Onglet « Saisie des notes »

![Saisie des notes](captures/01_saisie_notes.png)

1. Choisissez le département, le niveau, la matière, puis l'évaluation. Le bouton **+ Nouvelle évaluation** crée un contrôle, un TP ou un examen (libellé, date, note maximale).
2. Cliquez sur un étudiant, tapez la note, puis **Enregistrer** (ou la touche Entrée). La sélection passe à l'étudiant suivant pour enchaîner les saisies.
3. Si l'étudiant a déjà une note, **Enregistrer** la modifie. **Supprimer la note** l'efface après confirmation ; ce bouton reste grisé tant que l'étudiant sélectionné n'a pas de note.
4. **Saisie incorrecte** : le champ passe en rouge et un message, juste en dessous, explique le problème et la valeur attendue (par exemple « « Cd » n'est pas une note. Saisissez un nombre entre 0 et 20, par exemple 12,5. »). Aucune fenêtre à fermer : le texte erroné est sélectionné pour être corrigé directement, et le message disparaît dès que l'on tape.

Les autres erreurs (matricule déjà inscrit, donnée incorrecte, étudiant introuvable…) s'affichent dans une boîte au style de l'application, qui dit **ce qui s'est passé** puis **que faire** ; Entrée ou Échap la ferme.

### 4.4 Onglet « Étudiants » (CRUD)

![Étudiants](captures/02_etudiants.png)

Le formulaire d'inscription est organisé en deux étapes numérotées :
1. **Identité** : matricule, nom, prénom, date de naissance, sur quatre colonnes de même largeur, chaque libellé au-dessus de son champ et une aide en dessous (format attendu, exemple). Le lien **Proposer** remplit le prochain matricule libre du niveau choisi (par exemple INL1009).
2. **Affectation** : département, niveau et groupe ; une phrase résume l'inscription (« Sera inscrit en Licence 1 · Informatique · groupe G1 »).

Boutons **Effacer** et **Inscrire l'étudiant** (ou Entrée). Avant l'inscription, chaque champ est vérifié : un champ incorrect passe en rouge et son aide est remplacée par la correction attendue (matricule déjà utilisé et par qui, date impossible comme le 31/02, champ vide…). Une fois l'étudiant inscrit, le formulaire se vide et sa ligne est sélectionnée dans la liste. L'âge à l'inscription doit être compris entre 15 et 80 ans. La liste permet aussi de changer un étudiant de groupe ou de le supprimer avec ses notes (bouton rouge, après confirmation). Ces deux boutons restent grisés tant qu'aucun étudiant n'est sélectionné.

### 4.5 Onglet « Coefficients »

![Coefficients](captures/03_coefficients.png)

Pour chaque matière, réglez les coefficients du contrôle, du TP et de l'examen. Les moyennes sont recalculées immédiatement.

### 4.6 Onglet « Moyennes »

![Moyennes](captures/04_moyennes.png)

Choisissez un niveau. Avec « (toutes – moyenne générale) », vous obtenez le classement général du niveau. Avec une matière, vous obtenez le classement dans cette matière et la moyenne de chaque groupe. Le bouton **Exporter en CSV** enregistre le tableau (ouvrable dans Excel ou LibreOffice).

**Astuce valable pour tous les tableaux** : cliquez sur un en-tête de colonne pour trier (un second clic inverse l'ordre).

### 4.7 Onglet « Recherche »

![Recherche](captures/05_recherche.png)

- **Partie haute** : choisissez « Nom ou prénom », « Matricule » ou « Niveau », puis utilisez le grand champ de recherche (loupe, texte d'exemple, croix pour effacer). Une ligne d'aide, sous le champ, explique quoi taper selon le critère choisi.
  - par nom : tout ou partie du nom ou du prénom, **sans tenir compte des majuscules ni des accents** (« Traoré », « traore » et « tra » trouvent TRAORE Fatimata) ; les résultats s'affichent pendant la frappe, dès 2 lettres ;
  - par matricule : le matricule complet, affiché en JetBrains Mono, puis Entrée ;
  - par niveau : un département et un niveau, la liste s'affiche aussitôt.
  Si rien ne correspond, un message sous le champ dit pourquoi et quoi essayer (sans fenêtre à fermer). Cliquez sur un étudiant pour voir le détail de ses notes et ses moyennes par matière.
- **Partie basse** : résultats d'un groupe dans une matière, de tous les étudiants d'une matière, ou moyennes générales de tout un département, avec export CSV.

### 4.8 Ergonomie

**Direction visuelle** : bandeau bleu nuit, barre d'onglets blanche (onglet actif souligné), fond gris clair et contenu posé sur des cartes blanches bordées d'un trait fin ; en-têtes de tableaux bleu pâle, chiffres alignés à droite, rouge réservé aux notes et moyennes inférieures à 10.

**Typographie (polices embarquées, licence SIL OFL, dans `interface/ressources/polices/`)** :
- **Plus Jakarta Sans** pour les titres et les onglets ;
- **Inter à chiffres tabulaires** pour les tableaux et les formulaires : tous les chiffres ont la même largeur, les colonnes de notes restent alignées. Tkinter ne sait pas activer la fonction OpenType « tnum » : les chiffres tabulaires ont donc été figés dans le fichier de police (famille « Inter Tabulaire ») ;
- **JetBrains Mono** pour les matricules. Un tableau Tkinter n'accepte qu'une police : la colonne « Matricule » est un second tableau collé au premier et synchronisé avec lui (lignes, sélection, défilement, tri) ;
- tailles exprimées en pixels et adaptées aux écrans haute résolution, **jamais en dessous de 12 px**.

**Coins arrondis** : Tkinter dessine des angles droits. Les cartes, champs, listes déroulantes, boutons et encarts utilisent donc des images ttk découpées en 9 morceaux (coins intacts, bords et centre étirés), dans `interface/ressources/ui/` en taille normale et @2x ; voir `interface/arrondis.py`.

`interface/polices.py` rend ces polices visibles avant la création de la fenêtre (police privée au programme sous Windows, configuration fontconfig temporaire sous Linux, CoreText sous macOS), sans rien installer ; en cas d'échec, l'application garde les polices du système.

L'interface s'adapte à l'écran : hauteur des lignes et largeur des colonnes ajustées aux écrans haute résolution, fenêtre dimensionnée selon l'écran. Les moyennes inférieures à 10 sont en rouge, celles d'au moins 14 en vert. La barre d'état, en bas, confirme chaque action (✔) ou explique l'erreur (✖).

## 5. Tests

`tests/test_modele.py` contient 11 tests unitaires : classe abstraite, connexion, validation des notes, doublons, calcul pondéré, modification et suppression, recherches (sans accents), résultats par groupe et par département, suppression en cascade, données invalides, âge plausible, jeu d'essai.

```bash
python -m unittest discover -s tests -t .
```

## 6. Limites et améliorations possibles

- Les données ne sont pas persistantes : elles sont gardées en mémoire, comme le permet le sujet. Une sauvegarde en JSON ou en base SQLite pourrait être ajoutée sans modifier les classes métier.
- Pas d'impression de relevés de notes individuels en PDF (l'export CSV existe).
- Gestion des comptes administrateurs limitée aux comptes du jeu d'essai.
