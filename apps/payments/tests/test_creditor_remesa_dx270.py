"""T-DX-270 (revisió de la T-DX-268, P-1000 A): un mandat signat amb un altre identificador de
creditor no entra a la remesa, i el canvi d'espais o de majúscules no és un altre identificador.
Només dades inventades."""

import pytest

from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments import remittances, sepa_xml
from apps.payments.models import DirectDebitRemittance
from apps.payments.tests.test_remittances import (  # noqa: F401 (fixtures)
    collection_date,
    new_member,
    signer,
    text,
    treasurer,
)
from apps.payments.tests.test_sepa_xml import club, remittance  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
SIGNED = "ES00ZZZ00000000"  # el dels mandats de new_member, inventat
OTHER = "ES10ZZZG00000000"  # inventat, amb els dígits bons


def test_un_mandat_amb_un_altre_creditor_queda_fora_de_la_remesa(signer, text, settings):  # noqa: F811
    settings.SEPA_CREDITOR_IDENTIFIER = OTHER
    new_member(1, signer=signer, text=text)

    selection = remittances.preview(collection_date())

    assert selection.included == []
    assert [str(reason) for _fee, reason in selection.excluded] == [
        str(remittances.CREDITOR_CHANGED)
    ]


def test_sense_mandats_amb_el_creditor_vigent_no_es_crea_cap_remesa_ni_cap_avis(
    signer,  # noqa: F811
    text,  # noqa: F811
    treasurer,  # noqa: F811
    settings,
):
    settings.SEPA_CREDITOR_IDENTIFIER = OTHER
    new_member(1, signer=signer, text=text)

    with pytest.raises(remittances.EmptyRemittance):
        remittances.build_remittance("2026", collection_date(), treasurer)
    assert not DirectDebitRemittance.objects.exists()


def test_el_mateix_creditor_amb_espais_i_minuscules_entra(signer, text, settings):  # noqa: F811
    settings.SEPA_CREDITOR_IDENTIFIER = " es00 zzz 00000000 "
    new_member(1, signer=signer, text=text)

    assert len(remittances.preview(collection_date()).included) == 1


def test_el_fitxer_accepta_el_mateix_creditor_escrit_d_una_altra_manera(
    remittance,  # noqa: F811
    treasurer,  # noqa: F811
    settings,
):
    current = settings.SEPA_CREDITOR_IDENTIFIER
    settings.SEPA_CREDITOR_IDENTIFIER = " " + current.lower() + " "

    assert sepa_xml.remittance_file(remittance, treasurer)
