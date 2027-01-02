"""Totes les proves del 03 veuen el mateix avui: el material és el de les activitats de
`apps/activities/tests/helpers.py`, del juny del 2027 (`january_2027`)."""

import pytest


@pytest.fixture(autouse=True)
def _today(january_2027):
    pass
