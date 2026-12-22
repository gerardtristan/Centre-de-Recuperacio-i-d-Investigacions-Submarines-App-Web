"""Departaments i centres de cost del conjunt «any» (docs/guies/dades-demo-any.md, 3.1)."""

from apps.core import charges, demo_year
from apps.core.models import Department

from . import structure


def plan(year):
    year.at(demo_year.START, "08:15", create_structure, year)


def create_structure(year):
    admin = year.get("admin", "admin-demo")
    general = Department.objects.get(name=Department.GENERAL)
    year.put("department", general.name, general)
    for centre in general.cost_centres.all():
        year.put("cost_centre", f"{general.name}/{centre.name}", centre)
    for row in demo_year.table("3.1"):
        name = row["Departament"]
        department = year.put("department", name, charges.create_department(name, by=admin))
        for centre in row["Centres de cost"].split("; "):
            created = structure.create_cost_centre(department, centre, by=admin)
            year.put("cost_centre", f"{name}/{centre}", created)
