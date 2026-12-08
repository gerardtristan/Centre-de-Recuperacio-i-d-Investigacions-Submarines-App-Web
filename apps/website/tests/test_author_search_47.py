"""T-M07-47 (P-880 B, decisió 112): el selector de l'autor d'una foto de la web. Només GET i amb
WP3 (sense, 403; sense sessió, la redirecció a l'entrada de sempre). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.members.tests.test_people_search_112 import person, selector_template  # noqa: F401

pytestmark = pytest.mark.django_db
URL = "administration:website_author_search"
FETCH = {"X-Requested-With": "fetch"}


def search(client, q):
    return client.get(reverse(URL), {"q": q}, headers=FETCH)


def test_wp3_gets_name_and_number_and_never_the_eleventh(make_admin, selector_template):  # noqa: F811
    client = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    for n in range(11):
        person("Repetida", f"Cognom{n:02}", contact_email=f"r{n}@example.org")
    response = search(client, "repetida")
    assert response.status_code == 200 and response.context["estat"] == "ok"
    assert len(response.context["resultats"]) == 10 and response.context["mes"] is True
    assert {tuple(r) for r in response.context["resultats"]} == {("id", "nom", "numero")}
    html = response.content.decode()
    assert "Repetida Cognom10" not in html and "@example.org" not in html
    assert search(client, "re").context["estat"] == "curt"


def test_without_wp3_403(make_admin):  # noqa: F811
    assert search(admin_client(make_admin("courses_manager")), "anna").status_code == 403


def test_without_session_the_usual_redirect_to_login(client):
    """El JS del selector (`fetch` amb `redirect: "manual"`) ho llegeix com a sessió caducada."""
    response = search(client, "anna")
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("administration:login") + "?next=")


def test_get_only(make_admin):  # noqa: F811
    client = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    assert client.post(reverse(URL), {"q": "anna"}).status_code == 405
