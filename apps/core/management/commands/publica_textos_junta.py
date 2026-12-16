"""Publica la versió de la junta dels textos legals (decisió 115, punt 4; T-M01-16b) amb el compte
d'administració indicat, que ha de tenir M12 amb edició. Cada text que encara no és el vigent passa
a ser-ho com a versió nova, amb la nota de la junta; tornar-ho a fer no publica res. Les versions
anteriors i els consentiments que s'hi van donar no canvien.
"""

from django.core.management.base import BaseCommand, CommandError
from django.http import Http404

from apps.accounts.models import Account, normalize_login
from apps.core import consents


class Command(BaseCommand):
    help = "Publica la versió de la junta dels textos legals (decisió 115)."

    def add_arguments(self, parser):
        parser.add_argument("username", help="Nom d'usuari del compte d'administració que publica.")

    def handle(self, *args, username, **options):
        account = Account.objects.filter(
            kind=Account.Kind.ADMIN, login=normalize_login(username)
        ).first()
        if account is None:
            raise CommandError(f"No hi ha cap compte d'administració «{username}».")
        try:
            published = consents.publish_board_texts(by=account)
        except Http404:
            raise CommandError(
                "El compte no pot publicar textos legals (M12 amb edició)."
            ) from None
        for text in published:
            self.stdout.write(f"{text.kind}: versió {text.version} publicada.")
        if not published:
            self.stdout.write("Tots els textos de la junta ja són els vigents.")
