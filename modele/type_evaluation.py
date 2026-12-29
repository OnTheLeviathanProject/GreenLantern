"""Énumération des types d'évaluation."""
from enum import Enum


class TypeEvaluation(Enum):
    """Types d'évaluation prévus par le sujet : contrôle, travaux pratiques, examen."""
    CONTROLE = "Contrôle"
    TP = "Travaux pratiques"
    EXAMEN = "Examen"

    def __str__(self) -> str:
        return self.value
