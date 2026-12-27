"""ENC-124 (decisió 134): a l'escriptori, les altes pendents en una taula que s'ordena; aprovar i
rebutjar fan el mateix que les targetes, i el nom obre la fitxa de l'alta."""

import re

import pytest
from django.urls import reverse

from .test_admissions import LIST, a_person, a_request, admin_client, make_admin, secretary  # noqa: F401

pytestmark = pytest.mark.django_db


def table(client, query=""):
    html = client.get(reverse(LIST) + query).content.decode()
    return html.split('<div class="altes-taula">')[1].split('<div class="altes-targetes">')[0]


def names(html):
    return re.findall(r'<th scope="row" class="cel-nom"><a href="[^"]*">([^<]*)</a>', html)


def test_the_table_links_the_name_and_sorts_by_column(secretary):  # noqa: F811
    first = a_request(a_person("Pol", "Rius", email="pol@example.org"))
    a_request(a_person("Àlex", "Mas", email="alex@example.org"))
    client = admin_client(secretary)

    default = table(client)
    assert [name.split()[0] for name in names(default)] == ["Pol", "Àlex"]  # la més antiga primer
    assert reverse("administration:join_request_detail", args=[first.pk]) in default
    assert reverse("administration:join_approve", args=[first.pk]) in default
    assert reverse("administration:join_reject", args=[first.pk]) in default
    assert re.search(r'name="motiu" rows="3" required', default)

    by_name = table(client, "?ordre=persona")
    assert [name.split()[0] for name in names(by_name)] == ["Àlex", "Pol"]  # l'accent no compta
    link = '<a class="ordena" href="?ordre=persona&amp;sentit=desc"'
    assert 'aria-sort="ascending">' + link in by_name
    assert names(table(client, "?ordre=persona&sentit=desc")) == names(default)
    assert names(table(client, "?ordre=cognom")) == names(default)  # fora de la llista, res
