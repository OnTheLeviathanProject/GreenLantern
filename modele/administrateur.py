"""Classe Administrateur."""
from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

from modele.exceptions import DonneeInvalideErreur
from modele.personne import Personne

if TYPE_CHECKING:
    from modele.etudiant import Etudiant
    from modele.evaluation import Evaluation
    from modele.note import Note


class Administrateur(Personne):
    """Administrateur de l'institut : se connecte puis saisit, modifie et supprime des notes."""

    def __init__(self, identifiant: str, motDePasse: str, nom: str, prenom: str) -> None:
        super().__init__(nom, prenom)
        identifiant = (identifiant or "").strip()
        if not identifiant or len(motDePasse or "") < 4:
            raise DonneeInvalideErreur("Identifiant obligatoire et mot de passe d'au moins 4 caractères.")
        self._identifiant = identifiant
        self._motDePasse = self._hacher(motDePasse)   # le mot de passe n'est jamais stocké en clair

    @staticmethod
    def _hacher(mdp: str) -> str:
        return hashlib.sha256(mdp.encode("utf-8")).hexdigest()

    @property
    def identifiant(self) -> str:
        return self._identifiant

    def seConnecter(self, identifiant: str, motDePasse: str) -> bool:
        return identifiant == self._identifiant and self._hacher(motDePasse or "") == self._motDePasse

    def saisirNote(self, e: "Etudiant", ev: "Evaluation", valeur: float) -> "Note":
        """Enregistre une note (validation faite par Note)."""
        return ev.ajouterNote(e, valeur, self)

    def modifierNote(self, n: "Note", valeur: float) -> None:
        n.modifier(valeur)

    def supprimerNote(self, n: "Note") -> None:
        n.evaluation.retirerNote(n)
