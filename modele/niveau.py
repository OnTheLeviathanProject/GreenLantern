"""Classe Niveau (L1, L2, ...) d'un département."""
from __future__ import annotations

from typing import TYPE_CHECKING

from modele.exceptions import DonneeInvalideErreur, DoublonErreur

if TYPE_CHECKING:
    from modele.departement import Departement
    from modele.etudiant import Etudiant
    from modele.groupe import Groupe
    from modele.matiere import Matiere


class Niveau:
    """Niveau d'études. Compositions : Niveau ◆ Matiere (« enseigne »), Niveau ◆ Groupe (« est réparti en »)."""

    def __init__(self, code: str, libelle: str) -> None:
        code, libelle = (code or "").strip().upper(), (libelle or "").strip()
        if not code or not libelle:
            raise DonneeInvalideErreur("Le code et le libellé du niveau sont obligatoires.")
        self._code = code
        self._libelle = libelle
        self._matieres: list["Matiere"] = []
        self._groupes: list["Groupe"] = []
        self._departement: "Departement | None" = None

    @property
    def code(self) -> str:
        return self._code

    @property
    def libelle(self) -> str:
        return self._libelle

    @property
    def departement(self) -> "Departement | None":
        return self._departement

    def _rattacher(self, d: "Departement") -> None:
        self._departement = d

    def getMatieres(self) -> list["Matiere"]:
        return list(self._matieres)

    def getGroupes(self) -> list["Groupe"]:
        return list(self._groupes)

    def ajouterMatiere(self, m: "Matiere") -> None:
        if any(x.code == m.code for x in self._matieres):
            raise DoublonErreur(f"La matière {m.code} existe déjà dans ce niveau.")
        self._matieres.append(m)
        m._rattacher(self)

    def ajouterGroupe(self, g: "Groupe") -> None:
        if any(x.nom == g.nom for x in self._groupes):
            raise DoublonErreur(f"Le groupe {g.nom} existe déjà dans ce niveau.")
        self._groupes.append(g)
        g._rattacher(self)

    def rechercherEtudiants(self) -> list["Etudiant"]:
        """Tous les étudiants du niveau (réunion de ses groupes)."""
        return sorted((e for g in self._groupes for e in g.getEtudiants()), key=lambda e: e.getNomComplet())

    def classerEtudiants(self) -> list["Etudiant"]:
        """Étudiants notés, du meilleur au moins bon (moyenne générale)."""
        notes = [e for e in self.rechercherEtudiants() if e.getMatieres()]
        return sorted(notes, key=lambda e: e.calculerMoyenneGenerale(), reverse=True)

    def __str__(self) -> str:
        return f"{self._code} – {self._libelle}"
