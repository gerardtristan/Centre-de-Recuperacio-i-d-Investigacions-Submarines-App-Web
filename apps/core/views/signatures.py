"""Signatures de correu (ENC-168; design-system §6.53): es munten i es copien al navegador.

El que s'escriu no arriba mai al servidor ni es desa: la vista només dona el correu, el domini, el
logotip i l'adreça postal del club (un ajust, buit d'inici: P-1398 B, decisió 142). Sense permís
propi: no ensenya cap dada personal i n'hi ha prou amb una sessió d'administració."""

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .. import business_settings

ADDRESS = "core.club_postal_address"  # VC-98


@require_GET
def signatures_view(request):
    email = settings.EMAIL_REPLY_TO
    # El logotip, amb l'adreça sencera i sense hash: el correu enviat l'ha de trobar d'aquí a anys.
    logo = f"{settings.PUBLIC_SITE_URL}{settings.STATIC_URL}img/marca/cris-correu-192.png"
    address = " ".join(business_settings.get(ADDRESS).split())  # el camp és d'una sola línia
    context = {"email": email, "web": email.partition("@")[2], "logo": logo, "address": address}
    return render(request, "core/signatures.html", context)
