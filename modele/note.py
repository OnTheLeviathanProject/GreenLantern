"""Classe Note : une note obtenue par un étudiant à une évaluation."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from modele.exceptions import NoteInvalideErreur

if TYPE_CHECKING:
    from modele.etudiant import Etudiant
    from modele.evaluation import Evaluation
    from modele.administrateur import Administrateur


class Note:
    """Note d'un étudiant à une évaluation.

    Attributs privés : valeur (float), dateSaisie (date).
    Liens (associations du diagramme) : l'évaluation qui la contient (composition),
    l'étudiant qui l'obtient, l'administrateur qui la saisit.
    """

    def __init__(self, valeur: float, evaluation: "Evaluation", etudiant: "Etudiant",
                 administrateur: "Administrateur | None" = None) -> None:
        self._evaluation = evaluation
        self._etudiant = etudiant
        self._administrateur = administrateur
        self._dateSaisie = date.today()
        self._valeur = 0.0
        self.modifier(valeur)

    @property
    def valeur(self) -> float:
        return self._valeur

    @property
    def dateSaisie(self) -> date:
        return self._dateSaisie

    @property
    def evaluation(self) -> "Evaluation":
        return self._evaluation

    @property
    def etudiant(self) -> "Etudiant":
        return self._etudiant

    @property
    def administrateur(self) -> "Administrateur | None":
        return self._administrateur

    def estValide(self, noteMax: float) -> bool:
        """Vrai si la valeur est comprise entre 0 et noteMax."""
        return 0 <= self._valeur <= noteMax

    def modifier(self, valeur: float) -> None:
        """Change la valeur après contrôle (nombre compris entre 0 et la note maximale)."""
        try:
            v = float(valeur)
        except (TypeError, ValueError):
            raise NoteInvalideErreur(f"« {valeur} » n'est pas un nombre.") from None
        noteMax = self._evaluation.noteMax
        if not 0 <= v <= noteMax:
            raise NoteInvalideErreur(f"La note doit être comprise entre 0 et {noteMax:g}.")
        self._valeur = round(v, 2)
        self._dateSaisie = date.today()

    def surVingt(self) -> float:
        """Valeur ramenée sur 20 (utile si l'évaluation n'est pas notée sur 20)."""
        return self._valeur * 20 / self._evaluation.noteMax

    def __repr__(self) -> str:
        return f"Note({self._valeur:g}/{self._evaluation.noteMax:g}, {self._etudiant.getNomComplet()})"
