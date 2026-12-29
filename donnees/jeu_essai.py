"""Jeu d'essai chargé au démarrage (les données ne sont pas persistantes, comme le prévoit le sujet)."""
import random
from datetime import date

from modele import (Administrateur, Departement, Etablissement, Etudiant, Evaluation, Groupe, Matiere,
                    Niveau, Ponderation, TypeEvaluation)

ANNEE = "2025-2026"


def creerJeuEssai() -> tuple[Etablissement, list[Administrateur]]:
    """Construit un établissement complet et renvoie (établissement, administrateurs)."""
    rnd = random.Random(2026)          # graine fixe : mêmes notes à chaque lancement
    admins = [Administrateur("admin", "admin123", "Ouedraogo", "Aminata"),
              Administrateur("scolarite", "scol2026", "Kabore", "Issouf")]
    etab = Etablissement("Institut IFOAD", "Ouagadougou")

    info = Departement("INFO", "Informatique")
    gest = Departement("GEST", "Gestion")
    etab.ajouterDepartement(info)
    etab.ajouterDepartement(gest)

    plan = {
        info: [("L1", "Licence 1", [("ALGO", "Algorithmique", 3, (1, 1, 2)),
                                    ("MATH", "Mathématiques", 2, (1, 0, 2)),
                                    ("WEB", "Technologies Web", 2, (1, 2, 1))]),
               ("L2", "Licence 2", [("POO", "POO et Python", 4, (1, 1, 2)),
                                    ("BDD", "Bases de données", 3, (1, 1, 2)),
                                    ("RES", "Réseaux", 2, (1, 1, 1))])],
        gest: [("L1", "Licence 1", [("COMPTA", "Comptabilité générale", 3, (1, 0, 2)),
                                    ("ECO", "Économie", 2, (1, 0, 1))])],
    }
    noms = [("Sawadogo", "Moussa"), ("Traore", "Fatimata"), ("Zongo", "Ibrahim"), ("Compaore", "Awa"),
            ("Ilboudo", "Salif"), ("Nikiema", "Rasmata"), ("Kone", "Adama"), ("Yameogo", "Clarisse"),
            ("Ouattara", "Boureima"), ("Tapsoba", "Mariam"), ("Sanou", "Ousmane"), ("Kiendrebeogo", "Pauline"),
            ("Bationo", "Arouna"), ("Some", "Edwige"), ("Diallo", "Hamidou"), ("Bambara", "Nafissatou"),
            ("Guiro", "Seydou"), ("Kafando", "Estelle"), ("Belem", "Abdoulaye"), ("Dabire", "Josiane")]
    k = 0
    for dep, niveaux in plan.items():
        for code, lib, matieres in niveaux:
            niv = Niveau(code, lib)
            dep.ajouterNiveau(niv)
            groupes = [Groupe("G1", ANNEE), Groupe("G2", ANNEE)] if dep is info else [Groupe("G1", ANNEE)]
            for g in groupes:
                niv.ajouterGroupe(g)
            # étudiants
            nb = 8 if dep is info else 4
            etuds = []
            for i in range(nb):
                nom, prenom = noms[k % len(noms)]
                k += 1
                e = Etudiant(f"{dep.code[:2]}{code}{k:03d}", nom, prenom,
                             date(2000 + rnd.randint(0, 5), rnd.randint(1, 12), rnd.randint(1, 28)))
                etab.inscrireEtudiant(e)
                groupes[i % len(groupes)].ajouterEtudiant(e)
                etuds.append(e)
            # matières, évaluations, notes
            for mc, mi, cr, (cc, ct, ce) in matieres:
                m = Matiere(mc, mi, cr, Ponderation(cc, ct, ce))
                niv.ajouterMatiere(m)
                evals = [Evaluation("Contrôle 1", TypeEvaluation.CONTROLE, date(2025, 11, 14)),
                         Evaluation("Examen session 1", TypeEvaluation.EXAMEN, date(2026, 1, 20))]
                if ct:
                    evals.insert(1, Evaluation("TP noté", TypeEvaluation.TP, date(2025, 12, 5)))
                for ev in evals:
                    m.ajouterEvaluation(ev)
                    for e in etuds:
                        admins[0].saisirNote(e, ev, round(min(20, max(0, rnd.gauss(12, 3.5))) * 4) / 4)
    return etab, admins
