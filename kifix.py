#!/usr/bin/env python3
"""Startskript für den Betrieb direkt aus dem Quellordner:  python3 kifix.py [Befehl]"""

import sys

from kifix.cli import main

if __name__ == "__main__":
    sys.exit(main())
