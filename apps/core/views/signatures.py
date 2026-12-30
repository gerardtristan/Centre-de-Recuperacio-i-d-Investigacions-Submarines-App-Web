"""Signatures de correu (ENC-168; design-system §6.53): es munten i es copien al navegador.

El que s'escriu no arriba mai al servidor ni es desa: la vista només dona el correu, el domini i
el logotip del club. Sense permís propi: no ensenya cap dada i n'hi ha prou amb una sessió
d'administració."""

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_GET


@require_GET
def signatures_view(request):
    email = settings.EMAIL_REPLY_TO
    # El logotip, amb l'adreça sencera i sense hash: el correu enviat l'ha de trobar d'aquí a anys.
    logo = f"{settings.PUBLIC_SITE_URL}{settings.STATIC_URL}img/marca/cris-correu-192.png"
    context = {"email": email, "web": email.partition("@")[2], "logo": logo}
    return render(request, "core/signatures.html", context)
