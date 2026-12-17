import sys

from .check import verificar
from .main import main, playlists_desde_ultimo_csv

if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        sys.exit(0 if verificar() else 1)
    if "--playlists" in sys.argv[1:]:
        playlists_desde_ultimo_csv()
    else:
        main()
