"""L'avís de l'RGPD, art. 14, a l'enllaç de pagament de la llicència de convidat (T-DX-265;
P-944, opció B; decisió 120): al primer correu, sí; a l'enllaç reenviat, no. Només dades
inventades."""

from django.conf import settings

from apps.core import audit, guest_links
from apps.core.models import GuestLink, OutgoingEmail
from apps.licences import guests
from apps.licences.tests.test_guests import (  # noqa: F401 (fixtures)
    TODAY,
    data,
    options,
    priced,
    privacy,
)
from conftest import send_new_invitations

POLICY_URL = settings.PUBLIC_SITE_URL + "/politica-de-privacitat/"
OPENING = "Protecció de dades: el responsable de les teves dades és el C.R.I.S."


def test_the_first_guest_link_has_the_notice_and_a_resent_one_not(options, privacy, priced):  # noqa: F811
    licence = guests.request_as_guest(priced, data(), today=TODAY)
    first = OutgoingEmail.objects.get(template="enllac-convidat")
    assert OPENING in first.body_text and first.body_text.endswith(f"{POLICY_URL}\n")
    send_new_invitations()  # ENC-140: el segon correu, la invitació per crear el compte
    # Un enllaç nou del mateix càrrec, també marcat: ja no és el primer correu de la persona.
    guest_links.create(licence.person, licence.charge, by=audit.system("prova"), third_party=True)
    assert GuestLink.objects.filter(charge=licence.charge).count() == 2
    invitation, second = OutgoingEmail.objects.exclude(pk=first.pk).order_by("pk")
    assert invitation.template == "invitacio-no-soci"
    assert second.template == first.template
    for later in (invitation, second):
        assert OPENING not in later.body_text and POLICY_URL not in later.body_text
