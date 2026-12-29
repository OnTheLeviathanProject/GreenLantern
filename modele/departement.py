"""Classe Departement."""
from __future__ import annotations

from typing import TYPE_CHECKING

from modele.exceptions import DonneeInvalideErreur, DoublonErreur

if TYPE_CHECKING:
    from modele.etablissement import Etablissement
    from modele.matiere import Matiere
    from modele.niveau import Niveau


class Departement:
    """Département de l'établissement. Composition Departement ◆ Niveau (« propose »)."""

    def __init__(self, code: str, nom: str) -> None:
        code, nom = (code or "").strip().upper(), (nom or "").strip()
        if not code or not nom:
            raise DonneeInvalideErreur("Le code et le nom du département sont obligatoires.")
        self._code = code
        self._nom = nom
        self._niveaux: list["Niveau"] = []
        self._etablissement: "Etablissement | None" = None

    @property
    def code(self) -> str:
        return self._code

    @property
    def nom(self) -> str:
        return self._nom

    def _rattacher(self, e: "Etablissement") -> None:
        self._etablissement = e

    def getNiveaux(self) -> list["Niveau"]:
        return list(self._niveaux)

    def ajouterNiveau(self, n: "Niveau") -> None:
        if any(x.code == n.code for x in self._niveaux):
            raise DoublonErreur(f"Le niveau {n.code} existe déjà dans ce département.")
        self._niveaux.append(n)
        n._rattacher(self)

    def getMatieres(self) -> list["Matiere"]:
        return [m for n in self._niveaux for m in n.getMatieres()]

    def getResultats(self, m: "Matiere | None" = None) -> dict[str, float]:
        """{matricule: moyenne} des étudiants notés du département.

        Avec une matière : moyenne dans cette matière ; sans matière : moyenne générale.
        """
        res = {}
        for n in self._niveaux:
            for e in n.rechercherEtudiants():
                if m is None:
                    if e.getMatieres():
                        res[e.matricule] = e.calculerMoyenneGenerale()
                elif m.aDesNotes(e):
                    res[e.matricule] = m.calculerMoyenne(e)
        return res

    def __str__(self) -> str:
        return f"{self._code} – {self._nom}"
