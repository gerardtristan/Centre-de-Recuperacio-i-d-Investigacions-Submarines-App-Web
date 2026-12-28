from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "apps.accounts"
    verbose_name = "Comptes"

    def ready(self):
        from apps.core import texts

        from . import email_texts

        texts.register_emails(email_texts.EMAILS)  # ENC-140
