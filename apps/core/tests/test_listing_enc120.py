"""ENC-120 (decisió 134): el que el servei comú de llistats garanteix a tots els llistats. Només
dades inventades."""

import pytest
from django.db.models import F, Q
from django.db.models.functions import Lower

from apps.core.listing import Listing, ListingForm, matches
from apps.core.models import AuditEntry, Person

pytestmark = pytest.mark.django_db


def test_the_text_is_kept_nowhere_whatever_the_view_does(rf):
    """La vista i la plantilla no hi han de posar res: ni la còpia de l'HTMX ni la del navegador."""
    request = rf.post("/llistat/", {"q": "garcia"})
    listing = Listing(
        request, ListingForm(request), Person.objects.all(), orders={"nom": ["pk"]}, default="nom"
    )
    response = listing.render("core/_llistat_barra.html", {})
    assert 'value="garcia"' in response.content.decode()
    assert 'hx-history="false"' in response.content.decode()
    assert "no-store" in response["Cache-Control"]


def test_rows_that_tie_are_neither_repeated_nor_lost_between_pages(rf, monkeypatch):
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 3)
    people = [
        Person.objects.create(first_name="Pau", last_name="Igual", origin="web") for _n in range(20)
    ]
    for order in ("nom", "-nom"):
        seen = []
        for number in range(1, 8):
            request = rf.get("/llistat/", {"ordre": order, "pagina": number})
            form = ListingForm(request)
            rows = Person.objects.filter(last_name="Igual")
            orders = {"nom": ["last_name"], "altre": ["pk"]}
            seen += Listing(request, form, rows, orders=orders, default="altre").page.object_list
            # Un canvi entre pàgina i pàgina mou les files dins de la base de dades.
            Person.objects.filter(pk=seen[-1].pk).update(phone="600")
        assert sorted(p.pk for p in seen) == [p.pk for p in people]


def test_a_search_without_fields_is_an_error_and_without_words_finds_nothing():
    with pytest.raises(TypeError):
        matches("garcia")  # tornar totes les files seria ensenyar-les
    Person.objects.create(first_name="Pau", last_name="Igual", origin="web")
    assert not Person.objects.filter(matches(" , ", "last_name")).exists()
    assert matches("a", "last_name") != Q()


def test_only_what_can_be_empty_is_sorted_with_nulls_last(rf):
    """«NULLS LAST» no deixa fer servir l'índex: al registre d'activitat (ENC-121) faria llegir i
    ordenar la taula sencera per ensenyar-ne cinquanta files."""

    def order_of(rows, field):
        request = rf.get("/llistat/")
        form = ListingForm(request)
        found = Listing(request, form, rows, orders={"camp": [field]}, default="-camp")
        return str(found.page.paginator.object_list.query).split(" ORDER BY ")[1]

    entries = AuditEntry.objects.all()
    table = '"core_auditentry"'
    assert order_of(entries, "created_at") == f'{table}."created_at" DESC, {table}."id" DESC'
    for field in ("ip_address", "actor_account__login", Lower("action")):
        first, tie = order_of(entries, field).rsplit(", ", 1)
        assert first.endswith("DESC NULLS LAST") and tie == f'{table}."id" DESC'
    note = entries.annotate(note=F("reason"))
    assert "DESC NULLS LAST" in order_of(note, "note")
