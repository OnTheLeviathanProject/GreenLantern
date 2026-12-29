"""Classe Etablissement : racine du modèle, garde les données en mémoire (collections Python)."""
from __future__ import annotations

import unicodedata
from typing import TYPE_CHECKING

from modele.exceptions import DonneeInvalideErreur, DoublonErreur, IntrouvableErreur

if TYPE_CHECKING:
    from modele.departement import Departement
    from modele.etudiant import Etudiant


class Etablissement:
    """Institut ou université.

    Composition Etablissement ◆ Departement (« comprend ») et agrégation Etablissement ◇ Etudiant
    (« inscrit »). Les étudiants sont rangés dans un dict indexé par matricule (équivalent HashMap),
    ce qui rend la recherche par matricule immédiate.
    """

    def __init__(self, nom: str, ville: str = "") -> None:
        nom = (nom or "").strip()
        if not nom:
            raise DonneeInvalideErreur("Le nom de l'établissement est obligatoire.")
        self._nom = nom
        self._ville = (ville or "").strip()
        self._departements: list["Departement"] = []
        self._etudiants: dict[str, "Etudiant"] = {}

    @property
    def nom(self) -> str:
        return self._nom

    @property
    def ville(self) -> str:
        return self._ville

    # ---------------------------------------------------------------- départements
    def ajouterDepartement(self, d: "Departement") -> None:
        if any(x.code == d.code for x in self._departements):
            raise DoublonErreur(f"Le département {d.code} existe déjà.")
        self._departements.append(d)
        d._rattacher(self)

    def getDepartements(self) -> list["Departement"]:
        return list(self._departements)

    # ---------------------------------------------------------------- étudiants (CRUD)
    def inscrireEtudiant(self, e: "Etudiant") -> None:
        if e.matricule in self._etudiants:
            raise DoublonErreur(f"Le matricule {e.matricule} est déjà inscrit.")
        self._etudiants[e.matricule] = e

    def supprimerEtudiant(self, matricule: str) -> None:
        """Supprime l'étudiant, le retire de son groupe et efface ses notes."""
        e = self.rechercherParMatricule(matricule)
        for n in e.consulterNotes():
            n.evaluation.retirerNote(n)
        if e.groupe is not None:
            e.groupe.retirerEtudiant(e)
        del self._etudiants[e.matricule]

    def getEtudiants(self) -> list["Etudiant"]:
        return sorted(self._etudiants.values(), key=lambda e: e.getNomComplet())

    # ---------------------------------------------------------------- recherches
    def rechercherParMatricule(self, matricule: str) -> "Etudiant":
        e = self._etudiants.get((matricule or "").strip().upper())
        if e is None:
            raise IntrouvableErreur(f"Aucun étudiant de matricule « {matricule} ».")
        return e

    @staticmethod
    def _simplifier(texte: str) -> str:
        """Minuscules sans accents : « Traoré » et « TRAORE » deviennent tous deux « traore »."""
        decompose = unicodedata.normalize("NFD", texte or "")
        return "".join(c for c in decompose if not unicodedata.combining(c)).lower().strip()

    def rechercherParNom(self, nom: str) -> list["Etudiant"]:
        """Étudiants dont le nom ou le prénom contient le texte (sans tenir compte des majuscules ni des accents)."""
        cle = self._simplifier(nom)
        if not cle:
            return []
        return [e for e in self.getEtudiants()
                if cle in self._simplifier(e.nom) or cle in self._simplifier(e.prenom)
                or cle in self._simplifier(e.getNomComplet())]
