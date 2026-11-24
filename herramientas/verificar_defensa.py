"""Verifica que ninguna configuraci?n reactive la defensa autom?tica."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def main():
    suite=unittest.defaultTestLoader.loadTestsFromName('test.test_defensor')
    resultado=unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if resultado.wasSuccessful() else 1


if __name__=='__main__':sys.exit(main())
