"""Point d'entrée de l'exécutable natif, avec essai de recette intégré."""
import sys
from pathlib import Path


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        from desktop.recette import recette
        return recette(Path(sys.argv[2]))
    if len(sys.argv) != 1:
        return 2
    from desktop.__main__ import main as lancer
    return lancer()


if __name__ == "__main__":
    sys.exit(main())
