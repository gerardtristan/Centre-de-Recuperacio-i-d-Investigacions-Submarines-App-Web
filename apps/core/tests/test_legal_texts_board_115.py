"""Versió de la junta dels textos legals (T-M01-16b; decisió 115, punt 4). Les versions noves són
les vigents, les anteriors no canvien i els consentiments ja donats queden lligats a la versió que
es va acceptar. Només dades inventades."""

from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.core import consents
from apps.core.models import AuditEntry, Consent, LegalText, Role
from apps.members.join import OPTIONAL_TEXT_CONTENT

pytestmark = pytest.mark.django_db
R = Role.Code
JOIN_KINDS = {"privacy", "membership_terms", "guardian_authorization", "newsletter", "images"}


@pytest.fixture
def admin(make_admin):
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def first_versions(admin):
    """Les versions que hi havia abans de la junta: les de la 085 i textos de prova."""
    texts = {
        kind: f"Text anterior de prova: {kind}." for kind in JOIN_KINDS
    } | OPTIONAL_TEXT_CONTENT
    return {kind: consents.publish_text(kind, text, by=admin) for kind, text in texts.items()}


def test_there_is_a_board_text_for_each_join_kind_and_each_one_can_be_published():
    board = consents.board_texts()
    assert set(board) == JOIN_KINDS
    assert set(board) <= set(consents.KINDS)
    for content in board.values():
        consents.validate_content(content)  # sense HTML ni marques pendents (P-424)


def test_the_board_versions_become_the_current_ones(admin, first_versions):
    published = consents.publish_board_texts(by=admin)

    assert {text.kind for text in published} == JOIN_KINDS
    for kind, content in consents.board_texts().items():
        current = consents.current_text(kind)
        assert current.version == first_versions[kind].version + 1
        assert current.content == consents.normalise(content)
        assert current.note == consents.BOARD_NOTE
        assert current.published_by == admin
    entries = AuditEntry.objects.filter(action=consents.PUBLISHED, reason=consents.BOARD_NOTE)
    assert entries.count() == len(JOIN_KINDS)


def test_the_old_versions_do_not_change(admin, first_versions):
    before = {
        text.pk: (text.kind, text.version, text.content, text.published_at, text.note)
        for text in LegalText.objects.all()
    }
    consents.publish_board_texts(by=admin)
    after = {
        text.pk: (text.kind, text.version, text.content, text.published_at, text.note)
        for text in LegalText.objects.filter(pk__in=before)
    }
    assert after == before


def test_consents_already_given_stay_linked_to_the_old_version(admin, first_versions, make_person):
    person = make_person("Nerea", "Coral Inventada")
    given = consents.grant(person, "newsletter", channel=Consent.Channel.WEB)

    consents.publish_board_texts(by=admin)

    given.refresh_from_db()
    assert given.legal_text == first_versions["newsletter"]
    assert consents.has_consent(person, "newsletter")
    assert consents.granted_text(person, "newsletter") == first_versions["newsletter"]
    # Tornar-lo a donar ara és una fila nova amb la versió de la junta; l'antiga no canvia.
    again = consents.grant(person, "newsletter", channel=Consent.Channel.WEB)
    assert again.pk != given.pk
    assert again.legal_text == consents.current_text("newsletter")
    assert Consent.objects.get(pk=given.pk).legal_text == first_versions["newsletter"]


def test_publishing_again_publishes_nothing(admin, first_versions):
    consents.publish_board_texts(by=admin)
    count = LegalText.objects.count()
    assert consents.publish_board_texts(by=admin) == []
    assert LegalText.objects.count() == count


def test_on_an_empty_platform_they_are_the_first_versions(admin):
    published = consents.publish_board_texts(by=admin)
    assert {(text.kind, text.version) for text in published} == {(k, 1) for k in JOIN_KINDS}


@pytest.mark.parametrize(
    ("kind", "required"),
    [
        # RGPD 13.1.a: responsable i contacte (116: cris1954.cat).
        ("privacy", ["NIF", "cris@cris1954.cat"]),
        # 13.1.c: base legal de cada finalitat; 13.2.e: si és obligatori donar les dades.
        ("privacy", ["6.1.a", "6.1.b", "6.1.c", "6.1.f", "Si és obligatori donar les dades"]),
        # 13.1.e i 13.1.f: destinataris i encarregats, i cap transferència fora de la UE.
        ("privacy", ["Hetzner", "Scaleway", "Brevo", "proveïdor de pagaments", "fora de la Unió"]),
        # 13.2.a: terminis de la 115.
        ("privacy", ["6 anys", "1 any", "3 anys més", "3 mesos", "Mai per sempre"]),
        # 13.2.b, c i d: drets, retirar el consentiment i reclamar.
        ("privacy", ["portabilitat", "Retirar el consentiment", "www.aepd.es", "apdcat"]),
        # 14.2.f: origen de les dades que no dona l'interessat.
        ("privacy", ["art. 14", "Cluber", "D'una altra persona"]),
        # LSSI 21 i 22: comunicacions comercials, baixa i galetes.
        ("privacy", ["art. 21.2", "enllaç de baixa", "art. 22.2", "galetes tècniques"]),
        ("newsletter", ["enllaç de baixa", "gratuïtament", "cris@cris1954.cat"]),
        ("images", ["14 anys", "cris@cris1954.cat"]),
        ("guardian_authorization", ["14 anys", "obligacions econòmiques"]),
        ("membership_terms", ["política de privacitat", "estatuts"]),
    ],
)
def test_the_texts_carry_what_the_law_requires(kind, required):
    content = consents.board_texts()[kind]
    for words in required:
        assert words in content, words
    assert "cris@cris.es" not in content  # el domini antic (116)


def test_the_command_publishes_with_the_given_account(admin, first_versions):
    out = StringIO()
    call_command("publica_textos_junta", admin.login, stdout=out)
    assert consents.current_text("privacy").published_by == admin
    assert "privacy: versió 2 publicada." in out.getvalue()
    out = StringIO()
    call_command("publica_textos_junta", admin.login, stdout=out)
    assert "ja són els vigents" in out.getvalue()


def test_the_command_refuses_an_unknown_or_unauthorised_account(make_admin, first_versions):
    count = LegalText.objects.count()
    with pytest.raises(CommandError):
        call_command("publica_textos_junta", "ningu", stdout=StringIO())
    with pytest.raises(CommandError):
        call_command("publica_textos_junta", make_admin(R.SECRETARY).login, stdout=StringIO())
    assert LegalText.objects.count() == count
