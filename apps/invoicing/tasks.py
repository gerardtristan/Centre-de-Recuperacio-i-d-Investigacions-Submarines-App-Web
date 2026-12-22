"""Tasques de la cua de la facturació (T-M09-19, L-M09-06). La lògica és als serveis."""

from procrastinate.contrib.django import app

from . import services


# Cada dia, de matinada: torna a demanar les factures fallides. Sense cap factura emesa, les dades
# d'una persona no es poden esborrar (P-1046, decisió 128). Amb la facturació apagada no fa res.
@app.periodic(cron="20 5 * * *")
@app.task(name="invoicing.retry_failed", queue="maintenance")
def retry_failed(timestamp: int) -> None:
    services.retry_failed()
