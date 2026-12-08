"""T-M02-61 (P-880 B, decisió 112): el selector de l'autor d'una foto de la sortida. Només POST amb
CSRF (T-M02-62, P-895, decisió 113), amb AC14 per escriure sobre la sortida (sense, 403; sense
sessió, la redirecció a l'entrada de sempre); a la pujada, l'id triat es torna a comprovar al
servidor. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.activities.models import EnvironmentalPhoto
from apps.activities.tests.helpers import an_outing
from apps.core.models import AuditEntry, Person, Setting
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.members.settings import PEOPLE_SEARCH_PER_HOUR
from apps.members.tests.test_people_search_112 import person

from .test_environment import manager  # noqa: F401 (fixture)
from .test_environment_photo_views import post_photo
from .test_environment_photos import outing, switch_on, upload  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
FETCH = {"X-Requested-With": "fetch"}


def search(client, outing, q):  # noqa: F811
    url = reverse("administration:activity_environment_photo_author_search", args=[outing.pk])
    return client.post(url, {"q": q}, headers=FETCH)


def test_the_fragment_has_only_name_and_number(outing, manager, switch_on):  # noqa: F811
    anna = person("Anna", contact_email="anna.cercable@example.org", phone="600111222")
    response = search(admin_client(manager), outing, "anna")
    assert response.status_code == 200
    assert response.context["estat"] == "ok" and response.context["q"] == "anna"
    assert response.context["resultats"] == [{"id": anna.pk, "nom": "Anna Cercable", "numero": ""}]
    html = response.content.decode()
    assert "Anna Cercable" in html
    assert "anna.cercable@example.org" not in html and "600111222" not in html


def test_short_query_and_the_eleventh_name(outing, manager, switch_on):  # noqa: F811
    client = admin_client(manager)
    assert search(client, outing, "an").context["estat"] == "curt"
    for n in range(11):
        person("Repetida", f"Cognom{n:02}")
    response = search(client, outing, "repetida")
    assert len(response.context["resultats"]) == 10 and response.context["mes"] is True
    assert "Repetida Cognom10" not in response.content.decode()


def test_without_ac14_write_403(outing, switch_on, make_admin):  # noqa: F811
    for role in ("board", "treasurer"):  # «Cons.» de l'AC14, i sense AC14
        assert search(admin_client(make_admin(role)), outing, "anna").status_code == 403


def test_without_session_the_usual_redirect_to_login(client, outing):  # noqa: F811
    """El JS del selector (`fetch` amb `redirect: "manual"`) ho llegeix com a sessió caducada."""
    response = search(client, outing, "anna")
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("administration:login") + "?next=")


def test_post_only_so_the_text_is_never_in_an_address(outing, manager, switch_on):  # noqa: F811
    """T-M02-62 (P-895): el text no queda als registres d'accés del servidor intermediari."""
    client = admin_client(manager)
    url = reverse("administration:activity_environment_photo_author_search", args=[outing.pk])
    assert client.get(url, {"q": "anna"}).status_code == 405
    assert not AuditEntry.objects.filter(action__startswith="members.people_").exists()


def test_without_csrf_refused_and_nothing_searched(outing, manager, switch_on):  # noqa: F811
    client = admin_client(manager)
    client.handler.enforce_csrf_checks = True
    assert search(client, outing, "anna").status_code == 403
    assert not AuditEntry.objects.filter(action__startswith="members.people_").exists()
    page(client, outing)  # la pàgina posa la galeta del testimoni, com al navegador
    token = client.cookies["csrftoken"].value
    url = reverse("administration:activity_environment_photo_author_search", args=[outing.pk])
    response = client.post(url, {"q": "anna"}, headers={**FETCH, "X-CSRFToken": token})
    assert response.status_code == 200


def test_over_the_limit_the_neutral_message_and_no_names(outing, manager, switch_on):  # noqa: F811
    Setting.objects.filter(key=PEOPLE_SEARCH_PER_HOUR).update(initial_value=1)
    person("Anna")
    client = admin_client(manager)
    assert search(client, outing, "anna").context["estat"] == "ok"
    response = search(client, outing, "anna")
    assert response.status_code == 200 and response.context["estat"] == "massa"
    html = response.content.decode()
    assert "Has fet massa cerques; torna-ho a provar més tard" in html
    assert "Anna Cercable" not in html


def test_switched_off_not_found(outing, manager):  # noqa: F811
    assert search(admin_client(manager), outing, "anna").status_code == 404


# --- La pujada amb la persona triada ----------------------------------------------------------


def test_the_chosen_person_is_linked_and_logged_by_id(outing, manager, switch_on):  # noqa: F811
    anna = person("Anna")
    post_photo(admin_client(manager), outing, author="", author_person=str(anna.pk))
    photo = EnvironmentalPhoto.objects.get()
    assert (photo.author_person, photo.author) == (anna, "Anna Cercable")


@pytest.mark.parametrize("which", ["anonymised", "technical", "missing", "garbage"])
def test_a_person_who_cannot_be_chosen_is_refused(outing, manager, switch_on, which):  # noqa: F811
    hidden = person("Amagada", origin=Person.Origin.TECHNICAL if which == "technical" else "web")
    Person.objects.filter(pk=hidden.pk, origin="web").update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-9999"
    )
    pk = {"missing": "999999999", "garbage": "x"}.get(which, str(hidden.pk))
    post_photo(admin_client(manager), outing, author="", author_person=pk)
    assert not EnvironmentalPhoto.objects.exists()


def page(client, outing):  # noqa: F811
    url = reverse("administration:activity_environment", args=[outing.pk])
    return client.get(url).content.decode()


def test_the_form_has_the_selector_and_no_list(outing, manager, switch_on):  # noqa: F811
    person("Anna")
    html = page(admin_client(manager), outing)
    search_url = reverse(
        "administration:activity_environment_photo_author_search", args=[outing.pk]
    )
    assert f'data-url="{search_url}"' in html and "js/selector-persones.js" in html
    assert html.count('name="author_person"') == 1 and 'type="hidden" name="author_person"' in html
    assert "Anna Cercable" not in html and "is_author" not in html
    # Revisió de DISSENY (#686): no es llegeix com un segon camp d'autor
    assert "O tria la persona a la plataforma (opcional)" in html


def test_i_am_the_author_is_the_uploaders_own_id(outing, manager, switch_on):  # noqa: F811
    html = page(admin_client(manager), outing)
    assert f'data-sp-jo data-id="{manager.person.pk}"' in html
    assert "Soc jo l" in html


def test_a_technical_person_gets_no_shortcut(outing, switch_on, make_admin):  # noqa: F811
    account = make_admin("courses_manager")
    Person.objects.filter(pk=account.person_id).update(origin=Person.Origin.TECHNICAL)
    assert "data-sp-jo" not in page(admin_client(account), outing)


# --- Revisió --------------------------------------------------------------------------------


def test_a_non_environmental_activity_is_not_found(manager, switch_on):  # noqa: F811
    other = an_outing(manager)
    assert search(admin_client(manager), other, "anna").status_code == 404


def test_the_service_refuses_a_technical_person(outing, manager, switch_on):  # noqa: F811
    technical = person("Tecnica", origin=Person.Origin.TECHNICAL)
    with pytest.raises(ValidationError):
        upload(outing, manager, author="", author_person=technical)
    assert not EnvironmentalPhoto.objects.exists()


def test_ac14_is_marked_as_touching_personal_data():
    """Amb AC14 es busquen persones: l'editor de la matriu ho ha d'avisar (RN-RP-07 i 11)."""
    assert CATALOG["activities.environment.manage"].touches_personal_data
