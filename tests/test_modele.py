"""Tests unitaires de la couche métier (lancer : python -m unittest discover -s tests)."""
import unittest
from datetime import date

from donnees.jeu_essai import creerJeuEssai
from modele import (Administrateur, Departement, DoublonErreur, DonneeInvalideErreur, Etablissement,
                    Etudiant, Evaluation, Groupe, IntrouvableErreur, Matiere, Niveau, NoteInvalideErreur,
                    Personne, Ponderation, TypeEvaluation)


class TestModele(unittest.TestCase):
    def setUp(self):
        self.etab = Etablissement("Test", "Ouaga")
        self.dep = Departement("INFO", "Informatique")
        self.etab.ajouterDepartement(self.dep)
        self.niv = Niveau("L2", "Licence 2")
        self.dep.ajouterNiveau(self.niv)
        self.grp = Groupe("G1", "2025-2026")
        self.niv.ajouterGroupe(self.grp)
        self.mat = Matiere("POO", "POO et Python", 4, Ponderation(1, 1, 2))
        self.niv.ajouterMatiere(self.mat)
        self.ctrl = Evaluation("C1", TypeEvaluation.CONTROLE)
        self.tp = Evaluation("TP1", TypeEvaluation.TP)
        self.exam = Evaluation("Exam", TypeEvaluation.EXAMEN)
        for ev in (self.ctrl, self.tp, self.exam):
            self.mat.ajouterEvaluation(ev)
        self.admin = Administrateur("admin", "secret", "Ouedraogo", "Ali")
        self.e = Etudiant("INF001", "Sawadogo", "Moussa", date(2003, 5, 1))
        self.etab.inscrireEtudiant(self.e)
        self.grp.ajouterEtudiant(self.e)

    def test_personne_abstraite(self):
        with self.assertRaises(TypeError):
            Personne("A", "B")

    def test_connexion(self):
        self.assertTrue(self.admin.seConnecter("admin", "secret"))
        self.assertFalse(self.admin.seConnecter("admin", "faux"))

    def test_validation_note(self):
        with self.assertRaises(NoteInvalideErreur):
            self.admin.saisirNote(self.e, self.ctrl, 25)
        with self.assertRaises(NoteInvalideErreur):
            self.admin.saisirNote(self.e, self.ctrl, "abc")
        self.admin.saisirNote(self.e, self.ctrl, "12.5")
        with self.assertRaises(DoublonErreur):
            self.admin.saisirNote(self.e, self.ctrl, 10)

    def test_moyenne_ponderee(self):
        self.admin.saisirNote(self.e, self.ctrl, 10)
        self.admin.saisirNote(self.e, self.tp, 14)
        self.admin.saisirNote(self.e, self.exam, 12)
        # (10*1 + 14*1 + 12*2) / 4 = 12
        self.assertEqual(self.mat.calculerMoyenne(self.e), 12.0)
        self.mat.ponderation.setCoefficient(TypeEvaluation.EXAMEN, 0)
        self.assertEqual(self.e.calculerMoyenneMatiere(self.mat), 12.0)  # (10+14)/2
        self.assertEqual(self.e.calculerMoyenneGenerale(), 12.0)

    def test_modifier_supprimer_note(self):
        n = self.admin.saisirNote(self.e, self.exam, 8)
        self.admin.modifierNote(n, 15)
        self.assertEqual(n.valeur, 15)
        self.admin.supprimerNote(n)
        self.assertEqual(self.e.consulterNotes(), [])

    def test_recherches(self):
        self.assertIs(self.etab.rechercherParMatricule("inf001"), self.e)
        self.assertEqual(self.etab.rechercherParNom("saw"), [self.e])
        self.assertEqual(self.etab.rechercherParNom("Sawadógo"), [self.e])      # accents ignorés
        self.assertEqual(self.etab.rechercherParNom("sawadogo mou"), [self.e])  # nom complet
        self.assertEqual(self.niv.rechercherEtudiants(), [self.e])
        with self.assertRaises(IntrouvableErreur):
            self.etab.rechercherParMatricule("XXX")

    def test_resultats_groupe_departement(self):
        self.admin.saisirNote(self.e, self.exam, 16)
        self.assertEqual(self.grp.calculerMoyenneGroupe(self.mat), 16.0)
        self.assertEqual(self.dep.getResultats(self.mat), {"INF001": 16.0})
        self.assertEqual(self.mat.getResultats(), {"INF001": 16.0})

    def test_suppression_etudiant(self):
        self.admin.saisirNote(self.e, self.exam, 16)
        self.etab.supprimerEtudiant("INF001")
        self.assertEqual(self.exam.getNotes(), [])
        self.assertEqual(self.grp.getEtudiants(), [])

    def test_donnees_invalides(self):
        with self.assertRaises(DonneeInvalideErreur):
            Etudiant("X", "A", "B", date(2003, 1, 1))           # matricule trop court
        with self.assertRaises(DonneeInvalideErreur):
            Etudiant("ABC123", "A", "B", date(2099, 1, 1))      # date future
        with self.assertRaises(DonneeInvalideErreur):
            Ponderation(-1, 1, 1)

    def test_age_plausible(self):
        aujourd_hui = date.today()
        with self.assertRaises(DonneeInvalideErreur):
            Etudiant("ABC123", "A", "B", date(aujourd_hui.year - 6, 1, 1))      # 6 ans : refusé
        with self.assertRaises(DonneeInvalideErreur):
            Etudiant("ABC124", "A", "B", date(aujourd_hui.year - 95, 1, 1))     # 95 ans : refusé
        Etudiant("ABC125", "A", "B", date(aujourd_hui.year - 20, 1, 1))         # 20 ans : accepté
        self.assertEqual(Etudiant.calculerAge(date(2004, 3, 14), date(2026, 3, 13)), 21)
        self.assertEqual(Etudiant.calculerAge(date(2004, 3, 14), date(2026, 3, 14)), 22)

    def test_jeu_essai(self):
        etab, admins = creerJeuEssai()
        self.assertEqual(len(etab.getDepartements()), 2)
        self.assertGreater(len(etab.getEtudiants()), 10)
        self.assertTrue(admins[0].seConnecter("admin", "admin123"))


if __name__ == "__main__":
    unittest.main()
