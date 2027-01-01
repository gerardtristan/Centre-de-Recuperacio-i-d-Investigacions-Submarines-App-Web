"""Motor del conjunt «any» de `seed_demo_data` (docs/guies/dades-demo-any.md i les seves parts):
la vida inventada del club des de l'1/09/2024. Mai en producció (`seed_demo_data.check_can_run`).

- **El document és la font.** Les taules es llegeixen de la guia (`table`), no es tornen a
  escriure al codi: una dada es canvia en un sol lloc.
- **Una sola llista de fets, per ordre de data i hora.** Cada app hi afegeix els seus amb
  `year.at(dia, hora, funció, …)` des del seu `demo_year.plan(year)`; `run` els executa amb el
  rellotge simulat al moment de cada fet.
- **La cua no hi intervé.** El que un servei hi posa s'executa just després del fet, amb la
  mateixa data; els correus no s'envien mai: queden com a enviats.
"""

import datetime
import heapq
import itertools
import re
from collections import deque
from contextlib import contextmanager
from copy import copy
from functools import cache, partial
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.db.models import F
from django.db.models.signals import post_delete, post_save
from django.utils import timezone
from procrastinate.tasks import Task

from . import business_settings, permissions
from .models import Notice, OutgoingEmail, RolePermission, Setting, SettingVersion
from .tasks import send_email

# La guia i les seves parts («dades-demo-any-persones.md»…): un apartat és a un sol fitxer.
DOCUMENTS = sorted((settings.BASE_DIR / "docs" / "guies").glob("dades-demo-any*.md"))
START = datetime.date(2024, 9, 1)
DEFAULT_TIME = "18:00"
NOTICES_READ_AFTER = datetime.timedelta(days=30)
WEEKDAYS = ["dl", "dt", "dc", "dj", "dv", "ds", "dg"]
# El context que la cua dona a una tasca amb `pass_context`: aquí, sempre el primer intent.
FIRST_TRY = SimpleNamespace(job=SimpleNamespace(attempts=0))


# --- El document ------------------------------------------------------------------------------


@cache
def _sections() -> dict[str, list[str]]:
    """Les línies de cada apartat, pel seu codi: «4», «5.2», «C01»."""
    sections: dict[str, list[str]] = {}
    for document in DOCUMENTS:
        lines: list[str] = []
        for line in document.read_text(encoding="utf-8").splitlines():
            if heading := re.match(r"#{2,3} (\d+(?:\.\d+)?|[A-Z]\d+)\b", line):
                if heading[1] in sections:
                    raise ValueError(f"L'apartat {heading[1]} hi és dues vegades: {document.name}.")
                lines = sections[heading[1]] = []
            else:
                lines.append(line)
    return sections


def text(section: str) -> str:
    return "\n".join(_sections()[section])


def tables(section: str) -> list[list[dict[str, str]]]:
    """Les taules d'un apartat: una fila és un diccionari per capçalera. «—» és buit."""
    found, rows = [], []
    for line in [*_sections()[section], ""]:
        if line.startswith("|"):
            cells = [cell.strip().replace("`", "") for cell in line.split("|")[1:-1]]
            rows.append(["" if cell == "—" else cell for cell in cells])
        elif rows:
            head, _rule, *body = rows
            found.append([dict(zip(head, row, strict=True)) for row in body])
            rows = []
    return found


def table(section: str) -> list[dict[str, str]]:
    return tables(section)[0]


def cents(amount: str) -> int:
    """«1.250,00 €» o «400 €», en cèntims."""
    number = re.fullmatch(r"([\d.]+)(?:,(\d\d))? €", amount)
    if number is None:
        raise ValueError(f"No és un import: «{amount}».")
    return int(number[1].replace(".", "")) * 100 + int(number[2] or 0)


# --- El rellotge ------------------------------------------------------------------------------


class _AnyDatetime(type):
    def __instancecheck__(cls, value):
        return isinstance(value, datetime.datetime)


@contextmanager
def simulated_clock(start: datetime.datetime):
    """Tot el que llegeix l'hora amb `django.utils.timezone` veu la del fet, també els valors per
    defecte dels models, que guarden la funció `timezone.now`: per això se substitueix el
    `datetime` que fa servir ella, i no la funció. Avança un mil·lisegon a cada lectura, perquè
    dues files del mateix fet conservin l'ordre."""

    class Clock(datetime.datetime, metaclass=_AnyDatetime):
        moment = start

        @classmethod
        def now(cls, tz=None):
            cls.moment += datetime.timedelta(milliseconds=1)
            return cls.moment.astimezone(tz)

    with mock.patch.object(timezone, "datetime", Clock):
        yield Clock


@contextmanager
def remembered_reads():
    """Els ajustos i els permisos d'un rol es llegeixen desenes de milers de vegades i quasi mai
    no canvien: es recorden fins que se'n desa algun. Les comprovacions dels serveis es fan totes;
    només s'estalvia repetir la consulta."""
    found: dict = {}
    read_setting, read_permissions = business_settings.get, permissions.effective_permissions

    def setting(key, at=None):
        place = key, at or timezone.localdate()
        if place not in found:
            found[place] = read_setting(*place)
        return copy(found[place])

    def granted(account):
        roles = frozenset(permissions.active_role_codes(account))  # els rols, sempre de nou
        if roles not in found:
            found[roles] = read_permissions(account)
        return dict(found[roles])

    def forget(sender, **_kwargs):
        if sender in (Setting, SettingVersion, RolePermission):
            found.clear()

    post_save.connect(forget)
    post_delete.connect(forget)
    try:
        with (
            mock.patch.object(business_settings, "get", setting),
            mock.patch.object(permissions, "effective_permissions", granted),
        ):
            yield
    finally:
        post_save.disconnect(forget)
        post_delete.disconnect(forget)


# --- L'any ------------------------------------------------------------------------------------


class Year:
    """El que comparteixen els fets: el dia de la càrrega (D), la contrasenya i les referències
    del document («115», «S01», «PV1»)."""

    def __init__(self, *, password: str, totp_secret: str, today: datetime.date | None = None):
        now = timezone.now()
        self.today = today or timezone.localdate(now)
        # Cap fet no passa després de la càrrega: el que cau avui més tard és ara mateix.
        self.end = min(now, self._moment(self.today, "23:00"))
        # Un sol càlcul per a tots els comptes: és el que més triga d'un compte.
        self.password_hash = make_password(password)
        self.totp_secret = totp_secret
        self._facts: list = []
        self._order = itertools.count()
        self._refs: dict[tuple[str, str], tuple] = {}
        self._jobs: deque = deque()

    # Referències

    def put(self, kind: str, code: str, row):
        self._refs[kind, code] = (type(row), row.pk)
        return row

    def get(self, kind: str, code: str):
        """Sempre llegida de nou: entre dos fets la fila pot haver canviat."""
        model, pk = self._refs[kind, code]
        return model._base_manager.get(pk=pk)

    # Dates

    def day(self, written: str) -> datetime.date:
        """Una data del document: «14/10/2025», «dg 21/09/2025», «D», «D−2», «D+25» o «dg +2»
        (el segon diumenge després de D)."""
        if date := re.search(r"(\d\d)/(\d\d)/(\d{4})", written):
            return datetime.date(int(date[3]), int(date[2]), int(date[1]))
        if relative := re.fullmatch(r"D(?:([−+-])(\d+))?", written.strip()):
            days = int(relative[2] or 0)
            return self.today + datetime.timedelta(days=days if relative[1] == "+" else -days)
        if weekday := re.match(rf"({'|'.join(WEEKDAYS)}) \+(\d+)", written):
            ahead = (WEEKDAYS.index(weekday[1]) - self.today.weekday() - 1) % 7 + 1
            return self.today + datetime.timedelta(days=ahead + 7 * (int(weekday[2]) - 1))
        raise ValueError(f"No és una data: «{written}».")

    def _moment(self, day: datetime.date, hour: str) -> datetime.datetime:
        return timezone.make_aware(
            datetime.datetime.combine(day, datetime.time.fromisoformat(hour))
        )

    # Fets

    def at(self, day: str | datetime.date, hour: str, fact, *args, **kwargs) -> None:
        """Afegeix un fet: `fact(*args, **kwargs)` s'executa amb el rellotge a `day` i `hour`."""
        day = self.day(day) if isinstance(day, str) else day
        if day > self.today:
            raise ValueError(f"Un fet no pot passar després de la càrrega: {day} {fact}.")
        moment = min(self._moment(day, hour), self.end)
        heapq.heappush(self._facts, (moment, next(self._order), partial(fact, *args, **kwargs)))

    def every_week(self, task) -> None:
        """Una tasca periòdica de l'app, un cop per setmana simulada i un altre al final."""
        day = START
        while day < self.today:
            self.at(day, "06:00", task, 0)
            day += datetime.timedelta(days=7)
        self.at(self.today, "23:00", task, 0)

    def run(self) -> int:
        """Executa tots els fets per ordre, dins d'una sola transacció. Torna quants n'hi ha."""
        done = 0
        first = self._moment(START, "00:00")
        with (
            simulated_clock(first) as clock,
            remembered_reads(),
            mock.patch.object(
                Task, "defer", lambda task, **kwargs: self._jobs.append((task, kwargs))
            ),
        ):
            with transaction.atomic():
                while self._facts:
                    moment, _order, fact = heapq.heappop(self._facts)
                    clock.moment = max(moment, clock.moment)
                    try:
                        fact()
                        self._work()
                    except Exception as error:
                        error.add_note(f"Fet del {moment:%d/%m/%Y %H:%M}: {fact}")
                        raise
                    done += 1
                Notice.objects.filter(
                    read_at=None, created_at__lt=self.end - NOTICES_READ_AFTER
                ).update(read_at=F("created_at"))
            self._work()  # el que els serveis posen a la cua en confirmar la transacció
        return done

    def _work(self) -> None:
        while self._jobs:
            task, kwargs = self._jobs.popleft()
            if task is send_email:
                OutgoingEmail.objects.filter(pk=kwargs["email_id"]).update(
                    status=OutgoingEmail.Status.SENT, sent_at=timezone.now(),
                    body_text="", body_html="", headers={},
                )  # fmt: skip
            else:
                task(*([FIRST_TRY] if task.pass_context else []), **kwargs)
