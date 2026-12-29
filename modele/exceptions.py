"""Exceptions propres à l'application de gestion des notes."""


class GestionNotesErreur(Exception):
    """Classe de base de toutes les erreurs de l'application."""


class NoteInvalideErreur(GestionNotesErreur):
    """La valeur saisie n'est pas une note admissible (format ou intervalle)."""


class DonneeInvalideErreur(GestionNotesErreur):
    """Une donnée saisie (matricule, date, coefficient, ...) est incorrecte."""


class DoublonErreur(GestionNotesErreur):
    """L'objet existe déjà (matricule déjà inscrit, note déjà saisie, ...)."""


class IntrouvableErreur(GestionNotesErreur):
    """L'objet recherché n'existe pas."""
