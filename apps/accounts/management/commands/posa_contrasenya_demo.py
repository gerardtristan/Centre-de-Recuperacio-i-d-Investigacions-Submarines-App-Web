"""Servidor de proves (decisió 099; docs/guies/servidor-de-proves-al-portatil.md): posa la
contrasenya curta (`DEMO_PASSWORD`, la que demana arrenca.ps1) als comptes inventats d'una base
que ja tenia dades.

`seed_demo_data` només carrega dades amb una base buida: si el portàtil ja tenia la base d'abans,
els comptes inventats es quedaven amb la contrasenya antiga i la nova no hi entrava. Només a
l'entorn de proves, amb la base del docker-compose, i només als comptes inventats: els
d'administració «…-demo» i els personals amb un correu de example.org (RFC 2606). No mostra cap
contrasenya."""

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.models import Q

from apps.accounts.models import Account
from apps.core.management.commands.seed_demo_data import is_staging

DEMO_ACCOUNTS = Q(kind=Account.Kind.ADMIN, login__endswith="-demo") | Q(
    kind=Account.Kind.PERSONAL, login__iendswith="@example.org"
)


class Command(BaseCommand):
    help = "Servidor de proves: posa DEMO_PASSWORD als comptes inventats."

    def handle(self, *args, **options):
        if not is_staging():
            raise CommandError("Només a l'entorn de proves. Mai en producció.")
        if connection.settings_dict["HOST"] not in settings.DEMO_DATA_DB_HOSTS:
            raise CommandError("Només amb la base de dades del servidor de proves.")
        if not settings.DEMO_PASSWORD:
            self.stdout.write("Sense DEMO_PASSWORD: els comptes inventats no canvien.")
            return
        changed = Account.objects.filter(DEMO_ACCOUNTS).update(
            password=make_password(settings.DEMO_PASSWORD)
        )
        self.stdout.write(f"Comptes inventats amb la contrasenya curta: {changed}.")
