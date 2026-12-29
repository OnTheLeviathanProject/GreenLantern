"""Classe Evaluation : contrôle, TP ou examen d'une matière."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from modele.exceptions import DoublonErreur, DonneeInvalideErreur, IntrouvableErreur
from modele.note import Note
from modele.type_evaluation import TypeEvaluation

if TYPE_CHECKING:
    from modele.etudiant import Etudiant
    from modele.matiere import Matiere
    from modele.administrateur import Administrateur


class Evaluation:
    """Évaluation d'une matière. Elle contient ses notes (composition Evaluation ◆ Note)."""

    def __init__(self, libelle: str, type: TypeEvaluation, date_: date | None = None,
                 noteMax: float = 20.0) -> None:
        libelle = (libelle or "").strip()
        if not libelle:
            raise DonneeInvalideErreur("Le libellé de l'évaluation est obligatoire.")
        if not isinstance(type, TypeEvaluation):
            raise DonneeInvalideErreur("Type d'évaluation inconnu.")
        if noteMax <= 0:
            raise DonneeInvalideErreur("La note maximale doit être positive.")
        self._libelle = libelle
        self._type = type
        self._date = date_ or date.today()
        self._noteMax = float(noteMax)
        self._notes: list[Note] = []          # réalisation de la composition « contient »
        self._matiere: "Matiere | None" = None

    @property
    def libelle(self) -> str:
        return self._libelle

    @property
    def type(self) -> TypeEvaluation:
        return self._type

    @property
    def date(self) -> date:
        return self._date

    @property
    def noteMax(self) -> float:
        return self._noteMax

    @property
    def matiere(self) -> "Matiere | None":
        return self._matiere

    def _rattacher(self, matiere: "Matiere") -> None:
        self._matiere = matiere

    def getNotes(self) -> list[Note]:
        return list(self._notes)

    def noteDe(self, e: "Etudiant") -> Note | None:
        """Note de l'étudiant à cette évaluation, ou None."""
        return next((n for n in self._notes if n.etudiant is e), None)

    def ajouterNote(self, e: "Etudiant", valeur: float,
                    administrateur: "Administrateur | None" = None) -> Note:
        """Crée et enregistre la note de l'étudiant (une seule note par étudiant et par évaluation)."""
        if self.noteDe(e) is not None:
            raise DoublonErreur(f"{e.getNomComplet()} a déjà une note pour « {self._libelle} ». "
                                "Utilisez la modification.")
        n = Note(valeur, self, e, administrateur)   # lève NoteInvalideErreur si besoin
        self._notes.append(n)
        e._ajouterNote(n)
        return n

    def retirerNote(self, n: Note) -> None:
        if n not in self._notes:
            raise IntrouvableErreur("Cette note n'appartient pas à l'évaluation.")
        self._notes.remove(n)
        n.etudiant._retirerNote(n)

    def calculerMoyenne(self) -> float:
        """Moyenne de la classe à cette évaluation, sur 20 (0 si aucune note)."""
        if not self._notes:
            return 0.0
        return round(sum(n.surVingt() for n in self._notes) / len(self._notes), 2)

    def __str__(self) -> str:
        return f"{self._libelle} ({self._type.name}, {self._date:%d/%m/%Y})"
