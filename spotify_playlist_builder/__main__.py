import sys

from .check import verificar
from .main import main

if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        sys.exit(0 if verificar() else 1)
    main()
