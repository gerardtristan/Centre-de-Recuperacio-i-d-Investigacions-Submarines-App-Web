"""Verificació en tres capes (T-M00-07, CA-M00-07f; decisió 081, punt 1): proves del mecanisme.

- El mapa d'e2e és complet i no té patrons morts.
- La selecció: conjunt mínim; fitxers del mapa; compartits, desconeguts o massa llargs deixen la
  verificació completa per al CI (decisió 129).
- Els resultats van lligats al contingut exacte: un canvi no reutilitza el resultat anterior.
- Un error bloqueja una sola vegada; un temps esgotat és «no conclusiu», mai verd, i no bloqueja.
- Una sola execució alhora, sense tocar mai el procés d'un altre; quan s'acaba el temps, es mata
  només l'arbre de processos propi.

No obre cap navegador: les ordres es substitueixen per un doble, llevat de la prova de l'arbre
de processos, que fa servir processos de Python que només esperen.
"""

import importlib.util
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
from django.conf import settings

ROOT = Path(settings.BASE_DIR)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


verificacio = _load("verificacio_t", ROOT / "tools" / "verificacio.py")
e2e_map = _load("e2e_map_t", ROOT / ".claude" / "hooks" / "e2e_map.py")
hook = _load("stop_check_t", ROOT / ".claude" / "hooks" / "stop_check.py")


# --- Mapa ----------------------------------------------------------------------------------------


def test_e2e_map_covers_every_e2e_test_file():
    files = {path.name for path in (ROOT / e2e_map.E2E_DIR).glob("test_*.py")}
    assert files == set(e2e_map.MAP)
    assert e2e_map.SMOKE in files


def test_e2e_map_has_no_dead_patterns():
    tracked = verificacio.watched_files(ROOT)
    for test, patterns in e2e_map.MAP.items():
        for pattern in patterns:
            assert any(e2e_map._matches(path, [pattern]) for path in tracked), (test, pattern)


def test_settings_give_the_hook_more_time_than_its_own_limit():
    config = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    [entry] = config["hooks"]["Stop"][0]["hooks"]
    assert entry["timeout"] > hook.LIMIT_SECONDS == 90
    assert "stop_check.py" in entry["command"]


# --- Selecció ------------------------------------------------------------------------------------


def test_a_mapped_file_selects_its_tests_and_the_smoke_set():
    tests, full, _ = e2e_map.plan(["apps/members/policies.py"])
    assert tests == ["test_politiques_079.py", "test_smoke.py"]
    assert full is False


def test_a_changed_e2e_file_runs_itself():
    tests, full, _ = e2e_map.plan([f"{e2e_map.E2E_DIR}/test_rgpd.py"])
    assert tests == ["test_rgpd.py", "test_smoke.py"] and full is False


@pytest.mark.parametrize(
    "path",
    [
        "templates/base.html",
        "static/css/comptes.css",
        "apps/core/models.py",
        "config/settings/base.py",
    ],
)
def test_a_shared_file_runs_only_the_smoke_set_and_requires_the_full_verification(path):
    tests, full, reasons = e2e_map.plan([path])
    assert tests == ["test_smoke.py"] and full is True
    assert reasons == [f"compartit: {path}"]


@pytest.mark.parametrize(
    "path", ["apps/members/tests/test_cards.py", "templates/emails/baixa-efectiva.ca.txt", "x.py"]
)
def test_an_unknown_file_also_requires_the_full_verification(path):
    tests, full, _ = e2e_map.plan([path])
    assert tests == ["test_smoke.py"] and full is True


def test_a_selection_too_long_falls_back_to_the_smoke_set():
    # Una plantilla també necessita l'auditoria d'accessibilitat, que no hi cap.
    tests, full, reasons = e2e_map.plan(["templates/members/fees.html"], budget=70)
    assert tests == ["test_smoke.py"] and full is True
    assert reasons[-1].startswith("selecció massa llarga")
    # Amb els temps mesurats, la mateixa selecció pot cabre.
    durations = {name: 1 for name in e2e_map.MAP}
    tests, full, _ = e2e_map.plan(["templates/members/fees.html"], durations, budget=70)
    assert "test_quotes_079.py" in tests and full is False


# --- Empremta i resultats -------------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path):
    """Un repositori de Git petit amb fitxers vigilats."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)  # noqa: S607
    (tmp_path / "apps").mkdir()
    (tmp_path / "apps" / "a.py").write_text("A = 1\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "nota.md").write_text("res\n", encoding="utf-8")
    return tmp_path


def test_the_fingerprint_is_the_exact_content(repo):
    first = verificacio.snapshot(repo)
    assert list(first) == ["apps/a.py"]  # la documentació no és vigilada
    (repo / "apps" / "a.py").write_text("A = 2\n", encoding="utf-8")
    second = verificacio.snapshot(repo)
    assert verificacio.fingerprint(first) != verificacio.fingerprint(second)
    assert verificacio.changed_files(first, second) == ["apps/a.py"]
    (repo / "apps" / "a.py").write_text("A = 1\n", encoding="utf-8")
    assert verificacio.fingerprint(verificacio.snapshot(repo)) == verificacio.fingerprint(first)


def test_a_full_result_is_only_reused_for_the_same_content(repo):
    state = verificacio.load_state(repo)
    snap = verificacio.snapshot(repo)
    fp = verificacio.fingerprint(snap)
    verificacio.record_full(state, fp, snap, True, {"pytest": {"ok": True}})
    verificacio.save_state(state, repo)
    assert verificacio.full_ok(verificacio.load_state(repo), fp)
    (repo / "apps" / "a.py").write_text("A = 3\n", encoding="utf-8")
    new_fp = verificacio.fingerprint(verificacio.snapshot(repo))
    assert not verificacio.full_ok(verificacio.load_state(repo), new_fp)


def test_a_red_full_verification_keeps_it_pending(repo):
    state = {"full": {}, "durations": {}, "pending_full": True}
    snap = verificacio.snapshot(repo)
    verificacio.record_full(state, verificacio.fingerprint(snap), snap, False, {})
    assert state["pending_full"] is True and "reference" not in state


# --- Decisions del hook ---------------------------------------------------------------------------


def outcome(status, full=False, output="sortida"):
    return {"status": status, "full_required": full, "reasons": [], "output": output}


def test_a_failure_blocks_once_and_then_only_reports():
    first = hook.decide(False, outcome("failed"), False)
    assert first["decision"] == "block"
    second = hook.decide(True, outcome("failed"), False)
    assert "decision" not in second and "No s'ha donat per verificada" in second["systemMessage"]


def test_a_timeout_is_inconclusive_never_green_and_never_blocks():
    for active in (False, True):
        answer = hook.decide(active, outcome("inconclusive", True), True)
        assert "decision" not in answer
        assert "NO CONCLUSIVA" in answer["systemMessage"]
        assert hook.FULL_COMMAND in answer["systemMessage"]


def test_green_with_the_full_verification_pending_only_reminds():
    """Decisió 129: diu que la completa la fa el CI i que en local és opcional."""
    answer = hook.decide(False, outcome("ok"), True)
    assert list(answer) == ["systemMessage"]
    text = answer["systemMessage"]
    assert "la verificació completa la fa el CI abans de la fusió (decisió 129)" in text
    assert f"En local és opcional: {hook.FULL_COMMAND}." in text
    assert "abans del commit" not in text
    assert hook.decide(False, outcome("ok"), False) is None


class FakeRunner:
    """Doble de `verificacio.run`: respon segons l'ordre i guarda què s'ha demanat i amb quin
    entorn (`envs`, en el mateix ordre que `calls`)."""

    def __init__(self, e2e="ok", migrate="ok"):
        self.e2e, self.migrate, self.calls, self.envs = e2e, migrate, [], []

    def __call__(self, command, *, cwd, timeout=None, env=None):
        self.calls.append(command)
        self.envs.append(env)
        if "pytest" in command:
            if self.e2e == "timeout":
                return verificacio.Result(None, "", timeout or 0, timed_out=True)
            return verificacio.Result(0 if self.e2e == "ok" else 1, "1 failed", 1.0)
        if "migrate" in command:
            return verificacio.Result(0 if self.migrate == "ok" else 1, "", 0.1)
        return verificacio.Result(0, "", 0.1)


@pytest.fixture(autouse=True)
def _database_url(monkeypatch):
    """La base de sempre, inventada i sense contrasenya (T-M00-07d)."""
    monkeypatch.setenv("DATABASE_URL", "postgres://cris@localhost:5432/cris_dev")


def pytest_call(runner):
    return next(i for i, c in enumerate(runner.calls) if "pytest" in c)


def run_hook(repo, runner, active=False):
    stdin = io.BytesIO(json.dumps({"stop_hook_active": active}).encode())
    return hook.main(root=repo, runner=runner, stdin=stdin)


def test_hook_end_to_end_with_results_tied_to_the_content(repo):
    runner = FakeRunner()
    # Primera vegada: sense referència, tot és nou (desconegut) → mínim i completa pendent.
    answer = run_hook(repo, runner)
    assert "la fa el CI abans de la fusió" in answer["systemMessage"]
    assert any("test_smoke.py" in " ".join(c) for c in runner.calls)
    state = verificacio.load_state(repo)
    fp = verificacio.fingerprint(verificacio.snapshot(repo))
    assert state["hook_ok"] == fp and state["pending_full"] is True
    # El mateix contingut: no torna a passar res.
    runner.calls.clear()
    run_hook(repo, runner)
    assert runner.calls == []
    # Un canvi: es torna a comprovar.
    (repo / "apps" / "a.py").write_text("A = 9\n", encoding="utf-8")
    run_hook(repo, runner)
    assert runner.calls


def test_hook_failure_is_not_recorded_as_checked(repo):
    answer = run_hook(repo, FakeRunner(e2e="failed"))
    assert answer["decision"] == "block"
    state = verificacio.load_state(repo)
    assert "hook_ok" not in state and "reference" not in state
    again = run_hook(repo, FakeRunner(e2e="failed"), active=True)
    assert "decision" not in again


def test_hook_timeout_is_not_recorded_as_checked_and_does_not_recreate_the_db(repo):
    answer = run_hook(repo, FakeRunner(e2e="timeout"))
    assert "NO CONCLUSIVA" in answer["systemMessage"] and "decision" not in answer
    state = verificacio.load_state(repo)
    assert "hook_ok" not in state and state["dirty_db"] is True and state["pending_full"] is True
    # T-M00-07d: crear la base no cap als 70 s; la vegada següent no ho intenta i diu com fer-ho.
    runner = FakeRunner()
    answer = run_hook(repo, runner)
    assert not any("pytest" in c for c in runner.calls)
    assert "NO CONCLUSIVA" in answer["systemMessage"] and "decision" not in answer
    assert hook.PREPARE_COMMAND in answer["systemMessage"]
    assert verificacio.load_state(repo)["pending_full"] is True


# --- Base pròpia de la verificació (T-M00-07d) -------------------------------------------------


def test_the_verification_has_its_own_database(repo):
    env = verificacio.verification_env(repo)
    assert env["DATABASE_URL"] == "postgres://cris@localhost:5432/cris_dev_verificacio"
    assert verificacio.test_database_env(env)["DATABASE_URL"].endswith("/test_cris_dev_verificacio")
    # Tornar-la a calcular no hi afegeix un altre sufix.
    os.environ["DATABASE_URL"] = env["DATABASE_URL"]
    assert verificacio.verification_env(repo)["DATABASE_URL"] == env["DATABASE_URL"]


def test_without_the_variable_it_reads_the_first_line_of_the_env_file(repo, monkeypatch):
    # Com `environ.Env.read_env` (config/settings/base.py): la primera línia guanya.
    monkeypatch.delenv("DATABASE_URL")
    (repo / ".env").write_text(
        "# comentari\nDATABASE_URL=postgres://cris@localhost:5432/cris_dev\n"
        "DATABASE_URL=postgres://cris@localhost:5432/una_altra\n",
        encoding="utf-8",
    )
    url = verificacio.verification_env(repo)["DATABASE_URL"]
    assert url == "postgres://cris@localhost:5432/cris_dev_verificacio"


def test_the_hook_runs_the_e2e_on_the_verification_database_and_reuses_it(repo):
    runner = FakeRunner()
    run_hook(repo, runner)
    index = pytest_call(runner)
    assert runner.envs[index]["DATABASE_URL"].endswith("/cris_dev_verificacio")
    assert "--reuse-db" in runner.calls[index] and "--create-db" not in runner.calls[index]
    # Abans, les migracions pendents es miren a la base de proves de la verificació.
    migrate = runner.calls.index(next(c for c in runner.calls if "migrate" in c))
    assert migrate < index and "--check" in runner.calls[migrate]
    assert runner.envs[migrate]["DATABASE_URL"].endswith("/test_cris_dev_verificacio")


def test_pending_migrations_make_the_hook_inconclusive_without_e2e(repo):
    runner = FakeRunner(migrate="pending")
    answer = run_hook(repo, runner)
    assert not any("pytest" in c for c in runner.calls)
    assert "NO CONCLUSIVA" in answer["systemMessage"] and "decision" not in answer
    assert hook.PREPARE_COMMAND in answer["systemMessage"]
    assert verificacio.load_state(repo)["pending_full"] is True


def test_the_full_verification_creates_and_keeps_its_database(repo, monkeypatch):
    verifica = _load("verifica_t", ROOT / "tools" / "verifica.py")
    e2e = next(command for name, command, _ in verifica.steps("py", None) if name == "e2e")
    assert "--create-db" in e2e and "--reuse-db" in e2e
    calls = []

    def fake_run(command, *, cwd, timeout=None, env=None):
        calls.append((command, env))
        return verificacio.Result(0, "5 passed", 1.0)

    monkeypatch.setattr(verifica.verificacio, "run", fake_run)
    state = verificacio.load_state(repo)
    state["dirty_db"] = True
    verificacio.save_state(state, repo)
    assert verifica.prepare_db(repo) == 0
    ((command, env),) = calls
    assert "--create-db" in command and "--reuse-db" in command
    assert env["DATABASE_URL"].endswith("/cris_dev_verificacio")
    assert verificacio.load_state(repo)["dirty_db"] is False
    # Amb una altra verificació en marxa, no comença.
    with verificacio.Lock("altra", "fp", repo):
        assert verifica.prepare_db(repo) == 3


def test_an_interrupted_full_verification_leaves_the_database_marked_dirty(repo, monkeypatch):
    """Revisió de la #650: interrompuda a les e2e (o a `--prepara-base`), la base queda bruta i
    el hook no la reutilitza fins que es torna a crear."""
    verifica = _load("verifica_t", ROOT / "tools" / "verifica.py")
    monkeypatch.setattr(verifica, "ROOT", repo)
    # Les bases de cada procés tenen les seves proves (test_proves_en_paral_lel_127.py).
    monkeypatch.setattr(verifica, "keep_first_database", lambda env: None)
    monkeypatch.setattr(verifica, "drop_worker_databases", lambda env: None)
    seen = []

    def interrupted_e2e(command, *, cwd, timeout=None, env=None):
        if "e2e" in command:
            seen.append(verificacio.load_state(repo)["dirty_db"])
            raise KeyboardInterrupt
        return verificacio.Result(0, "ok", 1.0)

    monkeypatch.setattr(verifica.verificacio, "run", interrupted_e2e)
    with pytest.raises(KeyboardInterrupt):
        verifica.main()
    assert seen == [True]
    assert verificacio.load_state(repo)["dirty_db"] is True

    monkeypatch.setattr(verifica.verificacio, "run", lambda *a, **k: verificacio.Result(0, "ok", 1))
    assert verifica.main() == 0
    assert verificacio.load_state(repo)["dirty_db"] is False

    def interrupted(command, *, cwd, timeout=None, env=None):
        raise KeyboardInterrupt

    monkeypatch.setattr(verifica.verificacio, "run", interrupted)
    with pytest.raises(KeyboardInterrupt):
        verifica.prepare_db(repo)
    assert verificacio.load_state(repo)["dirty_db"] is True


def test_the_migrations_step_uses_the_database_the_e2e_leave_created(repo):
    """Revisió de la #650: `<base>_verificacio` no existeix (és `test_<base>_verificacio`, la que
    les e2e deixen creada), i el pas va després de les e2e."""
    verifica = _load("verifica_t", ROOT / "tools" / "verifica.py")
    db_env = verificacio.verification_env(repo)
    names = [name for name, _, _ in verifica.steps("py", db_env)]
    assert names.index("migracions") > names.index("e2e")
    envs = {name: env for name, _, env in verifica.steps("py", db_env)}
    assert envs["migracions"]["DATABASE_URL"].endswith("/test_cris_dev_verificacio")
    assert envs["e2e"]["DATABASE_URL"].endswith("/cris_dev_verificacio")
    assert envs["pytest"] is db_env


def test_hook_does_not_touch_another_running_verification(repo):
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])  # noqa: S603
    try:
        lock_file = repo / verificacio.STATE_DIR_NAME / verificacio.LOCK_NAME
        lock_file.parent.mkdir(exist_ok=True)
        lock_file.write_text(json.dumps({"pid": other.pid, "what": "altra"}), encoding="utf-8")
        runner = FakeRunner()
        answer = run_hook(repo, runner)
        assert "NO CONCLUSIVA" in answer["systemMessage"]
        assert not any("pytest" in c for c in runner.calls)  # cap e2e
        assert other.poll() is None and lock_file.exists()  # l'altre continua igual
    finally:
        other.kill()
        other.wait()


# --- Bloqueig i arbre de processos ----------------------------------------------------------------


def test_lock_is_single_and_a_stale_one_is_cleaned(repo):
    first = verificacio.Lock("a", "fp", repo).acquire()
    with pytest.raises(verificacio.Busy):
        verificacio.Lock("b", "fp", repo).acquire()
    first.release()
    lock_file = repo / verificacio.STATE_DIR_NAME / verificacio.LOCK_NAME
    lock_file.write_text(json.dumps({"pid": 2**22 + 12345}), encoding="utf-8")  # cap procés
    with verificacio.Lock("c", "fp", repo):
        assert json.loads(lock_file.read_text(encoding="utf-8"))["pid"] == os.getpid()
    assert not lock_file.exists()


def test_a_timeout_kills_only_its_own_process_tree(tmp_path):
    pid_file = tmp_path / "net.pid"
    child = (
        "import subprocess, sys, time; "
        "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
        f"open(r'{pid_file}', 'w').write(str(p.pid)); time.sleep(60)"
    )
    bystander = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])  # noqa: S603
    try:
        result = verificacio.run([sys.executable, "-c", child], cwd=tmp_path, timeout=3)
        assert result.timed_out and not result.ok and result.returncode is None
        grandchild = int(pid_file.read_text())
        for _ in range(50):
            if not verificacio.pid_alive(grandchild):
                break
            time.sleep(0.1)
        assert not verificacio.pid_alive(grandchild)
        assert bystander.poll() is None  # un procés aliè no es toca
    finally:
        bystander.kill()
        bystander.wait()


def test_durations_are_read_per_test_file(tmp_path):
    xml = tmp_path / "j.xml"
    xml.write_text(
        '<testsuites><testsuite><testcase classname="apps.core.tests.e2e.test_rgpd" time="2.5"/>'
        '<testcase classname="apps.core.tests.e2e.test_rgpd" time="1.5"/>'
        '<testcase classname="apps.core.tests.e2e.test_smoke" time="3"/></testsuite></testsuites>',
        encoding="utf-8",
    )
    assert verificacio.durations_from_junit(xml) == {"test_rgpd.py": 4.0, "test_smoke.py": 3.0}
