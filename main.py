"""Point d'entrée de l'application « Gestion des Notes d'Étudiants ».

Lancer :  python main.py   (ou clic droit > Run 'main' dans PyCharm)
"""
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
