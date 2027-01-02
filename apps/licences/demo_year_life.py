"""Les llicències de cada soci al conjunt «any» (docs/guies/dades-demo-any.md, apartat 8.2). Les
incloses als cursos les dona l'app en tancar-los (`activities.demo_year`): aquí s'activen."""

import datetime
import re

from apps.core import demo_year
from apps.members.demo_year import LAST_IMPORTED
from apps.payments.demo_year import pay

from . import demo_year_cases, filing, services, tasks
from .demo_year import INCLUDED
from .models import Licence

DAY = datetime.timedelta(days=1)


def plan(year):
    for task in (tasks.lapse_overdue, tasks.expire_due, tasks.send_reminders):
        year.every_week(task)
    rows = demo_year.table("8.2")
    plan_first_year(year, rows)
    for row in rows:
        plan_licence(year, row)
    for row in demo_year.table("9"):
        last = year.day(row["Dates"].split(" - ")[1])
        if row["Catàleg"] == "B1E" and last < year.today:
            year.at(last + DAY, "10:00", activate_included, year, row["Codi"])
    demo_year_cases.plan(year)


def plan_first_year(year, rows):
    """Les del 2024 dels socis d'abans amb nivell: declarades, del mateix tipus que la del 2025."""
    kinds = {row["Núm."]: row["Tipus"] for row in reversed(rows)}
    for code in sorted({row["Núm."] for row in demo_year.table("8.1")}):
        if int(code) <= LAST_IMPORTED:
            year.at(demo_year.START, "09:00", declare, year, code, kinds.get(code, INCLUDED),
                    datetime.date(2024, 12, 31), None)  # fmt: skip


def plan_licence(year, row):
    code, note, asked = row["Núm."], row["Estat o nota"], year.day(row["Demanada"])
    until = year.day(row["Fins al"])
    next_year = datetime.date(until.year, 1, 1)
    starts_on = next_year if next_year > asked and until.month == 12 else None
    if note.startswith("Inclosa"):
        return
    if note.startswith("DECLARADA"):
        year.at(asked, "12:00", declare, year, code, row["Tipus"], until, starts_on)
        return
    year.at(asked, "12:00", request, year, code, row["Tipus"], starts_on)
    if "anul·lada" in note:
        year.at(asked + DAY, "10:00", cancel, year, code, re.search("«(.+)»", note)[1])
    elif "pendent de pagar" not in note:
        year.at(asked, "12:30", pay_licence, year, code)
        if "per tramitar" not in note:
            # La de 365 dies compta des que es tramita: el mateix dia, perquè caduqui quan diu.
            year.at(asked + DAY if starts_on else asked, "17:00", file, year, code)
        if note.startswith("Activa"):
            year.at(asked + 3 * DAY, "10:00", activate, year, code)


def declare(year, code, kind, until, starts_on):
    licence = services.declare_existing(
        year.get("person", code), year.get("licence_type", kind), federation_number=number(code),
        expires_on=until, starts_on=starts_on, actor=year.get("account", code),
    )  # fmt: skip
    year.put("licence", code, licence)


def number(code):
    return f"PROVA-FED-{code}"


def request(year, code, kind, starts_on):
    licence = services.request(
        year.get("person", code), year.get("licence_type", kind), starts_on,
        actor=year.get("account", code),
    )  # fmt: skip
    year.put("licence", code, licence)


def pay_licence(year, code):
    pay(year, year.get("licence", code).charge, "targeta")


def file(year, code):
    filing.mark_filed(year.get("licence", code), actor=year.get("admin", "secretaria-demo"))


def activate(year, code):
    actor = year.get("admin", "secretaria-demo")
    filing.mark_active(year.get("licence", code), number(code), actor=actor)


def cancel(year, code, reason):
    actor = year.get("admin", "secretaria-demo")
    services.cancel(year.get("licence", code), reason, actor=actor)


def activate_included(year, course):
    """Les dels cursos, sense preu, que l'app deixa pagades en tancar-los."""
    students = [row["Alumne"].split()[0] for row in demo_year.table(course)]
    people = {year.get("person", code).pk: code for code in students}
    for licence in Licence.objects.filter(
        status=Licence.Status.PAID, price_cents=0, person__in=people
    ):
        code = people[licence.person_id]
        year.put("licence", code, licence)
        file(year, code)
        activate(year, code)
