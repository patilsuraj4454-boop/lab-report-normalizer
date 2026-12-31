"""Allow ``python3 -m lab_normalizer ...``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
