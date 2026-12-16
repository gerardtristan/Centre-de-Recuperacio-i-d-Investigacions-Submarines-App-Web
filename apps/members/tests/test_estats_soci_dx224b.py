"""Estats del soci, segona part (T-DX-224b; auditoria de disseny P1-6: F9 i les
titulacions). Només dades inventades. La P-989 va a la T-DX-229.

- F9: «La meva llicència» llegeix també el registre mínim de llicència del 01, la mateixa font que
  l'inici; sense cap oferta, no hi ha la targeta buida i «Registra-la» és el botó principal.
- «Les meves titulacions»: l'etiqueta és «Titulacions», i l'estat buit porta a les activitats.
"""

import datetime

from django.urls import reverse

from apps.members.models import LicenceRecord

from .test_member_requests import marta, personal_client  # noqa: F401 (fixture)


def a_record(member, expires_on=datetime.date(2030, 12, 31)):
    return LicenceRecord.objects.create(
        member=member,
        licence_type="Llicència federativa inventada",
        issued_on=datetime.date(2026, 1, 15),
        expires_on=expires_on,
        source=LicenceRecord.Source.MANUAL,
    )


def test_my_licence_shows_the_same_record_as_the_home(marta):  # noqa: F811
    member, account = marta
    a_record(member)
    client = personal_client(account)
    home = client.get(reverse("core:home")).content.decode()
    page = client.get(reverse("licences:mine")).content.decode()
    assert "Llicència federativa inventada" in home
    assert "Llicència federativa inventada" in page and "31/12/2030" in page
    assert "Encara no tens cap llicència" not in page


def test_without_offer_there_is_no_empty_card_and_register_is_the_main_button(marta):  # noqa: F811
    page = personal_client(marta[1]).get(reverse("licences:mine")).content.decode()
    assert "Demana o renova la llicència" not in page
    assert 'class="boto boto-principal" type="submit" name="declara"' in page


def test_my_certifications_are_labelled_as_certifications(marta):  # noqa: F811
    page = personal_client(marta[1]).get(reverse("activities:my_certifications")).content.decode()
    assert '<p class="etiqueta-seccio">Titulacions</p>' in page
    assert '<p class="etiqueta-seccio">Activitats</p>' not in page
    assert reverse("activities:public_list") in page  # l'estat buit té una acció
