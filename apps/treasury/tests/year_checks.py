"""Tresoreria del conjunt «any» (docs/guies/dades-demo-any.md, apartats 3.1 i 13.6)."""

from apps.core.models import Department


def check_els_departaments_i_els_centres_de_cost(year):
    assert Department.objects.count() == 7
    assert year.get("cost_centre", "Escola/Cursos").department == year.get("department", "Escola")
    assert year.get("cost_centre", "General/Llicències")
