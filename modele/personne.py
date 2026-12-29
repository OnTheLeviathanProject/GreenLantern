"""Classe abstraite Personne."""
from abc import ABC

from modele.exceptions import DonneeInvalideErreur


class Personne(ABC):
    """Personne connue de l'application (classe abstraite, non instanciable directement).

    Attributs privés : nom, prenom.
    """

    def __init__(self, nom: str, prenom: str) -> None:
        if type(self) is Personne:
            raise TypeError("Personne est une classe abstraite.")
        nom, prenom = (nom or "").strip(), (prenom or "").strip()
        if not nom or not prenom:
            raise DonneeInvalideErreur("Le nom et le prénom sont obligatoires.")
        self._nom = nom.upper()
        self._prenom = prenom.title()

    # accesseurs
    @property
    def nom(self) -> str:
        return self._nom

    @property
    def prenom(self) -> str:
        return self._prenom

    def getNomComplet(self) -> str:
        """Renvoie « NOM Prénom »."""
        return f"{self._nom} {self._prenom}"
