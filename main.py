"""Point d'entrée de l'application. Lancement : python main.py"""
import sys

from donnees.jeu_essai import creerJeuEssai
from interface import InterfaceGraphique


def main() -> None:
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 ou plus récent est requis.")
    etablissement, administrateurs = creerJeuEssai()
    InterfaceGraphique(etablissement, administrateurs).lancer()


if __name__ == "__main__":
    main()
