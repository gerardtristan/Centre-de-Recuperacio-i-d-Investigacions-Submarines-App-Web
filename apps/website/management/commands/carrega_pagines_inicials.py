"""Carrega les pàgines inicials de la web en esborrany i el menú de cris1954.cat (T-M07-37).

Una sola vegada, amb el compte d'administració de qui edita la web (WP1 i WP9), que queda al
registre d'activitat. No publica res i no toca cap pàgina ni cap enllaç que ja existeixi. Les fotos
s'hi posen després des de l'editor (en local, `seed_demo_data` ja les hi posa).

    python manage.py carrega_pagines_inicials --compte <identificador d'entrada>
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.http import Http404

from apps.website import initial_pages


class Command(BaseCommand):
    help = "Crea en esborrany les pàgines inicials de la web i el mateix menú de cris1954.cat."

    def add_arguments(self, parser):
        parser.add_argument("--compte", required=True, help="Compte d'administració que les crea.")

    def handle(self, *args, compte, **options):
        actor = get_user_model().objects.filter(login=compte).first()
        if actor is None:
            raise CommandError("No hi ha cap compte amb aquest identificador.")
        try:
            made = initial_pages.load(actor)
        except Http404:
            raise CommandError("Aquest compte no té permís per editar la web i el menú.") from None
        self.stdout.write(f"Pàgines noves: {made['pages']}. Enllaços nous: {made['links']}.")
