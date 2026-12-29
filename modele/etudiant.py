"""Classe Etudiant."""
from __future__ import annotations

import re
from datetime import date
from typing import TYPE_CHECKING

from modele.exceptions import DonneeInvalideErreur
from modele.personne import Personne

if TYPE_CHECKING:
    from modele.groupe import Groupe
    from modele.matiere import Matiere
    from modele.note import Note


class Etudiant(Personne):
    """Étudiant (hérite de Personne). Associations : « obtient » des notes, « regroupe » (groupe), « inscrit »."""

    MOTIF_MATRICULE = re.compile(r"^[A-Za-z0-9-]{3,15}$")
    AGE_MIN, AGE_MAX = 15, 80          # âge plausible pour un étudiant à l'inscription

    @staticmethod
    def calculerAge(naissance: date, jour: date | None = None) -> int:
        """Âge en années révolues à la date « jour » (aujourd'hui par défaut)."""
        jour = jour or date.today()
        return jour.year - naissance.year - ((jour.month, jour.day) < (naissance.month, naissance.day))

    def __init__(self, matricule: str, nom: str, prenom: str, dateNaissance: date) -> None:
        super().__init__(nom, prenom)
        matricule = (matricule or "").strip().upper()
        if not self.MOTIF_MATRICULE.match(matricule):
            raise DonneeInvalideErreur("Matricule invalide : 3 à 15 caractères (lettres, chiffres, tiret).")
        if not isinstance(dateNaissance, date) or dateNaissance >= date.today():
            raise DonneeInvalideErreur("La date de naissance doit être une date passée.")
        age = self.calculerAge(dateNaissance)
        if not self.AGE_MIN <= age <= self.AGE_MAX:
            raise DonneeInvalideErreur(f"Âge peu plausible ({age} ans) : un étudiant doit avoir entre "
                                       f"{self.AGE_MIN} et {self.AGE_MAX} ans.")
        self._matricule = matricule
        self._dateNaissance = dateNaissance
        self._notes: list["Note"] = []        # réalisation de l'association « obtient »
        self._groupe: "Groupe | None" = None  # réalisation de l'agrégation « regroupe »

    @property
    def matricule(self) -> str:
        return self._matricule

    @property
    def dateNaissance(self) -> date:
        return self._dateNaissance

    @property
    def groupe(self) -> "Groupe | None":
        return self._groupe

    # liens gérés par Evaluation / Groupe
    def _ajouterNote(self, n: "Note") -> None:
        self._notes.append(n)

    def _retirerNote(self, n: "Note") -> None:
        if n in self._notes:
            self._notes.remove(n)

    def consulterNotes(self, m: "Matiere | None" = None) -> list["Note"]:
        """Notes de l'étudiant, dans une matière ou toutes."""
        return [n for n in self._notes if m is None or n.evaluation.matiere is m]

    def getMatieres(self) -> list["Matiere"]:
        """Matières dans lesquelles l'étudiant a au moins une note."""
        vues = []
        for n in self._notes:
            m = n.evaluation.matiere
            if m is not None and m not in vues:
                vues.append(m)
        return vues

    def calculerMoyenneMatiere(self, m: "Matiere") -> float:
        return m.calculerMoyenne(self)

    def calculerMoyenneGenerale(self) -> float:
        """Moyenne générale sur 20 : moyennes des matières pondérées par leurs crédits (0.0 sans note)."""
        matieres = self.getMatieres()
        credits = sum(m.credits for m in matieres)
        if not credits:
            return 0.0
        return round(sum(m.calculerMoyenne(self) * m.credits for m in matieres) / credits, 2)

    def __str__(self) -> str:
        return f"{self._matricule} – {self.getNomComplet()}"
