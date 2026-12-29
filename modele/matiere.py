"""Classe Matiere."""
from __future__ import annotations

from typing import TYPE_CHECKING

from modele.evaluation import Evaluation
from modele.exceptions import DonneeInvalideErreur, DoublonErreur
from modele.ponderation import Ponderation
from modele.type_evaluation import TypeEvaluation

if TYPE_CHECKING:
    from modele.etudiant import Etudiant
    from modele.niveau import Niveau


class Matiere:
    """Matière d'un niveau, avec sa pondération et ses évaluations."""

    def __init__(self, code: str, intitule: str, credits: int = 1, ponderation: Ponderation | None = None) -> None:
        code, intitule = (code or "").strip().upper(), (intitule or "").strip()
        if not code or not intitule:
            raise DonneeInvalideErreur("Le code et l'intitulé de la matière sont obligatoires.")
        if int(credits) <= 0:
            raise DonneeInvalideErreur("Le nombre de crédits doit être positif.")
        self._code = code
        self._intitule = intitule
        self._credits = int(credits)
        self._ponderation = ponderation or Ponderation()
        self._evaluations: list[Evaluation] = []
        self._niveau: "Niveau | None" = None

    @property
    def code(self) -> str:
        return self._code

    @property
    def intitule(self) -> str:
        return self._intitule

    @property
    def credits(self) -> int:
        return self._credits

    @property
    def ponderation(self) -> Ponderation:
        return self._ponderation

    @property
    def niveau(self) -> "Niveau | None":
        return self._niveau

    def _rattacher(self, niveau: "Niveau") -> None:
        self._niveau = niveau

    def ajouterEvaluation(self, ev: Evaluation) -> None:
        if ev in self._evaluations:
            raise DoublonErreur("Évaluation déjà rattachée à la matière.")
        self._evaluations.append(ev)
        ev._rattacher(self)

    def getEvaluations(self, t: TypeEvaluation | None = None) -> list[Evaluation]:
        """Évaluations de la matière, éventuellement filtrées par type."""
        return [ev for ev in self._evaluations if t is None or ev.type is t]

    def aDesNotes(self, e: "Etudiant") -> bool:
        return any(ev.noteDe(e) is not None for ev in self._evaluations)

    def calculerMoyenne(self, e: "Etudiant") -> float:
        """Moyenne sur 20 : moyenne par type d'évaluation, puis moyenne pondérée par les coefficients.

        Les types sans note ou de coefficient nul sont ignorés. Renvoie 0.0 si l'étudiant n'a pas de note.
        """
        total, somme_coef = 0.0, 0.0
        for t in TypeEvaluation:
            notes = [n for ev in self.getEvaluations(t) if (n := ev.noteDe(e)) is not None]
            coef = self._ponderation.getCoefficient(t)
            if notes and coef > 0:
                total += coef * sum(n.surVingt() for n in notes) / len(notes)
                somme_coef += coef
        return round(total / somme_coef, 2) if somme_coef else 0.0

    def getResultats(self) -> dict[str, float]:
        """{matricule: moyenne} des étudiants ayant au moins une note dans la matière."""
        etudiants = {n.etudiant for ev in self._evaluations for n in ev.getNotes()}
        return {e.matricule: self.calculerMoyenne(e) for e in sorted(etudiants, key=lambda x: x.matricule)}

    def __str__(self) -> str:
        return f"{self._code} – {self._intitule}"
