"""Classe Ponderation : coefficients configurables d'une matière."""
from modele.exceptions import DonneeInvalideErreur
from modele.type_evaluation import TypeEvaluation


class Ponderation:
    """Coefficients des types d'évaluation pour une matière (composition Matiere ◆ Ponderation)."""

    def __init__(self, coefControle: float = 1.0, coefTP: float = 1.0, coefExamen: float = 2.0) -> None:
        self._coefControle = 0.0
        self._coefTP = 0.0
        self._coefExamen = 0.0
        self.setCoefficient(TypeEvaluation.CONTROLE, coefControle)
        self.setCoefficient(TypeEvaluation.TP, coefTP)
        self.setCoefficient(TypeEvaluation.EXAMEN, coefExamen)

    def setCoefficient(self, t: TypeEvaluation, valeur: float) -> None:
        """Fixe le coefficient d'un type d'évaluation (nombre positif ou nul)."""
        try:
            v = float(valeur)
        except (TypeError, ValueError):
            raise DonneeInvalideErreur(f"Coefficient « {valeur} » invalide.") from None
        if v < 0:
            raise DonneeInvalideErreur("Un coefficient ne peut pas être négatif.")
        if t is TypeEvaluation.CONTROLE:
            self._coefControle = v
        elif t is TypeEvaluation.TP:
            self._coefTP = v
        elif t is TypeEvaluation.EXAMEN:
            self._coefExamen = v
        else:
            raise DonneeInvalideErreur("Type d'évaluation inconnu.")

    def getCoefficient(self, t: TypeEvaluation) -> float:
        return {TypeEvaluation.CONTROLE: self._coefControle,
                TypeEvaluation.TP: self._coefTP,
                TypeEvaluation.EXAMEN: self._coefExamen}[t]

    def __str__(self) -> str:
        return f"Contrôle ×{self._coefControle:g} · TP ×{self._coefTP:g} · Examen ×{self._coefExamen:g}"
