"""Classe Groupe : groupe d'étudiants d'un niveau."""
from __future__ import annotations

from typing import TYPE_CHECKING

from modele.exceptions import DonneeInvalideErreur, IntrouvableErreur

if TYPE_CHECKING:
    from modele.etudiant import Etudiant
    from modele.matiere import Matiere
    from modele.niveau import Niveau


class Groupe:
    """Groupe d'étudiants (agrégation Groupe ◇ Etudiant : l'étudiant existe sans le groupe)."""

    def __init__(self, nom: str, anneeAcademique: str) -> None:
        nom = (nom or "").strip()
        if not nom:
            raise DonneeInvalideErreur("Le nom du groupe est obligatoire.")
        self._nom = nom
        self._anneeAcademique = (anneeAcademique or "").strip()
        self._etudiants: list["Etudiant"] = []
        self._niveau: "Niveau | None" = None

    @property
    def nom(self) -> str:
        return self._nom

    @property
    def anneeAcademique(self) -> str:
        return self._anneeAcademique

    @property
    def niveau(self) -> "Niveau | None":
        return self._niveau

    def _rattacher(self, niveau: "Niveau") -> None:
        self._niveau = niveau

    def getEtudiants(self) -> list["Etudiant"]:
        return sorted(self._etudiants, key=lambda e: e.getNomComplet())

    def ajouterEtudiant(self, e: "Etudiant") -> None:
        """Place l'étudiant dans ce groupe (il quitte son ancien groupe : un seul groupe par étudiant)."""
        if e.groupe is self:
            return
        if e.groupe is not None:
            e.groupe.retirerEtudiant(e)
        self._etudiants.append(e)
        e._groupe = self

    def retirerEtudiant(self, e: "Etudiant") -> None:
        if e not in self._etudiants:
            raise IntrouvableErreur(f"{e.getNomComplet()} n'est pas dans le groupe {self._nom}.")
        self._etudiants.remove(e)
        e._groupe = None

    def calculerMoyenneGroupe(self, m: "Matiere") -> float:
        """Moyenne du groupe dans la matière (étudiants notés uniquement)."""
        moy = [m.calculerMoyenne(e) for e in self._etudiants if m.aDesNotes(e)]
        return round(sum(moy) / len(moy), 2) if moy else 0.0

    def __str__(self) -> str:
        return f"{self._nom} ({self._anneeAcademique})" if self._anneeAcademique else self._nom
