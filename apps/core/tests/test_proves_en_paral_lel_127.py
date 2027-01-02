"""Proves en paral·lel (decisió 127): el repartiment en parts del CI i les bases de proves de cada
procés a `tools/verifica.py`."""

import importlib.util
import os
import re
from pathlib import Path

import pytest
from django.conf import settings

from conftest import WEIGHTS, in_part, may_be_in_part

ROOT = Path(settings.BASE_DIR)
_spec = importlib.util.spec_from_file_location("verifica_127", ROOT / "tools" / "verifica.py")
verifica = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verifica)


@pytest.mark.parametrize("total", [1, 2, 3, 4, 5, 9])
def test_each_test_is_in_exactly_one_part(total):
    names = [f"apps/core/tests/test_{i}.py::test_{i}[{i}-à]" for i in range(200)]
    names += [f"apps/core/tests/e2e/test_{i}.py::test_{i}[chromium]" for i in range(200)]
    names += [f"{file}::TestA::test_{i}" for file in WEIGHTS["fitxers"] for i in range(3)]
    for name in names:
        parts = [f"{n}/{total}" for n in range(1, total + 1)]
        (mine,) = [part for part in parts if in_part(name, part)]
        assert may_be_in_part(name.partition("::")[0], mine)  # el fitxer es llegeix


@pytest.mark.parametrize("total", [2, 4, 5])
def test_a_slow_file_goes_whole_to_one_part(total):
    for file in WEIGHTS["fitxers"]:
        names = [f"{file}::test_{i}[{i}-à]" for i in range(50)]
        parts = [[in_part(name, f"{n}/{total}") for n in range(1, total + 1)] for name in names]
        assert parts[0].count(True) == 1 and all(part == parts[0] for part in parts)


def _seconds(names, part):
    """Els segons d'una part, si cada prova que no és a la llista pesa igual."""
    slow = sum(s for file, s in WEIGHTS["fitxers"].items() if in_part(f"{file}::test", part))
    return slow + WEIGHTS["resta"] * sum(in_part(n, part) for n in names) / len(names)


def test_the_parts_of_the_ci_are_even_and_the_demo_year_shares_its_part_with_nothing():
    names = [f"apps/core/tests/test_{i}.py::test_{i}" for i in range(20_000)]
    year = "apps/core/tests/test_demo_year_full.py"
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    numbers = re.search(r"  proves-parts:.*?part: \[(.*?)\]", workflow, re.DOTALL)[1].split(", ")
    parts = [f"{n}/{len(numbers)}" for n in numbers]
    (alone,) = [part for part in parts if in_part(f"{year}::test", part)]
    assert _seconds(names, alone) == WEIGHTS["fitxers"][year]
    assert not may_be_in_part("apps/core/tests/test_0.py", alone)
    others = [_seconds(names, part) for part in parts if part != alone]
    assert max(others) < 1.1 * min(others)


def test_the_browser_tests_reach_every_part():
    """Van a part: el pes de l'any de dades, que no passen, no els buida cap part."""
    names = [f"apps/core/tests/e2e/test_{i}.py::test_{i}[chromium]" for i in range(600)]
    assert all(sum(in_part(name, f"{n}/3") for name in names) > 150 for n in (1, 2, 3))


def test_every_slow_file_exists():
    """Un fitxer canviat de nom es queda sense pes i la seva part s'allarga sense avisar."""
    assert [file for file in WEIGHTS["fitxers"] if not (ROOT / file).is_file()] == []


@pytest.fixture
def db_env():
    """Una base inventada al servidor de les proves. No es crea mai: només les `test_…`."""
    url = verifica.verificacio.database_url(ROOT)
    return verifica.verificacio._with_database({"DATABASE_URL": url}, f"prova127_{os.getpid()}")


def _databases(server, name):
    rows = server.execute("SELECT datname FROM pg_database WHERE starts_with(datname, %s)", [name])
    return {row[0].removeprefix(name) for row in rows.fetchall()}


def test_only_the_databases_of_this_run_are_dropped(db_env, monkeypatch):
    monkeypatch.setattr(verifica, "PROCESSES", 2)
    name = verifica._test_database(db_env)
    with verifica._server(db_env) as server:
        try:
            for suffix in ("", "_gw0", "_gw1", "_gw2"):
                server.execute(f'CREATE DATABASE "{name}{suffix}"')
            server.execute(f"COMMENT ON DATABASE \"{name}_gw0\" IS 'la de les e2e'")

            verifica.keep_first_database(db_env)
            assert _databases(server, name) == {"", "_gw1", "_gw2"}
            kept = server.execute(
                "SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname = %s",
                [name],
            )
            assert kept.fetchone() == ("la de les e2e",)

            # Sense la del primer procés (les e2e no han arribat a crear-la), la d'abans es queda.
            verifica.keep_first_database(db_env)
            verifica.drop_worker_databases(db_env)
            assert _databases(server, name) == {"", "_gw2"}
        finally:
            for suffix in _databases(server, name):
                server.execute(f'DROP DATABASE "{name}{suffix}"')


@pytest.mark.parametrize("ending", ["verd", "vermell", "interromput"])
def test_the_databases_are_dropped_however_it_ends(tmp_path, monkeypatch, ending):
    monkeypatch.setenv("DATABASE_URL", "postgres://cris@localhost:5432/cris_dev")
    monkeypatch.setattr(verifica, "ROOT", tmp_path)
    done = []
    monkeypatch.setattr(verifica, "keep_first_database", lambda env: done.append("keep"))
    monkeypatch.setattr(verifica, "drop_worker_databases", lambda env: done.append("drop"))

    def run(command, *, cwd, timeout=None, env=None):
        if ending == "interromput":
            raise KeyboardInterrupt
        return verifica.verificacio.Result(0 if ending == "verd" else 1, "", 1.0)

    monkeypatch.setattr(verifica.verificacio, "run", run)
    if ending == "interromput":
        with pytest.raises(KeyboardInterrupt):
            verifica.main()
        assert done == ["drop"]
    else:
        assert verifica.main() == (0 if ending == "verd" else 1)
        assert done == ["keep", "drop"]
    # El bloqueig també s'ha deixat anar.
    verifica.verificacio.Lock("una altra", "fp", tmp_path).acquire().release()
