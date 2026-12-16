"""Opció buida dels desplegables (auditoria de disseny, CF3d): l'opció «---------» de Django diu
«Tria…» si el camp és obligatori i «Cap» si no ho és, en un sol lloc
(`templates/django/forms/widgets/select_option.html`). Només dades inventades."""

import pytest
from django import forms
from django.db import models
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Department, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment.models import DiveCentre

pytestmark = pytest.mark.django_db


class _Form(forms.Form):
    obligatori = forms.ModelChoiceField(Department.objects.all())
    opcional = forms.ModelChoiceField(Department.objects.all(), required=False)
    amb_text = forms.ModelChoiceField(Department.objects.all(), empty_label="Tria un departament")
    tipus = models.CharField(verbose_name="Tipus", choices=[("a", "A")], blank=True).formfield()


def test_l_opcio_buida_diu_tria_o_cap_i_mai_els_guionets():
    form = _Form()
    html = str(form)

    assert "---------" not in html
    assert '<option value="" selected>Tria…</option>' in str(form["obligatori"])
    assert '<option value="" selected>Cap</option>' in str(form["opcional"])
    assert "Tria un departament" in str(form["amb_text"])
    # Un camp de text amb opcions i `blank=True` passa per la mateixa plantilla.
    assert '<option value="" selected>Cap</option>' in str(form["tipus"])


def test_una_opcio_que_no_es_la_buida_no_canvia():
    department = Department.objects.first() or Department.objects.create(name="Inventat")
    assert f">{department}</option>" in str(_Form()["obligatori"])


def test_la_pantalla_d_un_lloc_nou_diu_cap_al_centre_habitual(make_admin, login_as):  # noqa: F811
    DiveCentre.objects.create(name="Centre inventat")
    client = login_as(make_admin(Role.Code.COURSES_MANAGER), AREA_ADMIN)

    html = main_of(client.get(reverse("administration:place_add")).content.decode())

    assert "---------" not in html
    assert '<option value="" selected>Cap</option>' in html
