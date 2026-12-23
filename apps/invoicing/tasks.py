"""Tasques de la cua de la facturació (T-M09-19, L-M09-06). La lògica és als serveis."""

from procrastinate.contrib.django import app

from . import retention, services


# Cada dia, de matinada: torna a demanar les factures fallides. Sense cap factura emesa, les dades
# d'una persona no es poden esborrar (P-1046, decisió 128). Amb la facturació apagada no fa res.
@app.periodic(cron="20 5 * * *")
@app.task(name="invoicing.retry_failed", queue="maintenance")
def retry_failed(timestamp: int) -> None:
    services.retry_failed()


# Cada dia, de matinada: el nom i el NIF dels clients de factures fetes a mà que són persones, i el
# PDF, passat el termini legal (ENC-052; P-1075 A; P-1211 A). Amb l'interruptor apagat no fa res.
@app.periodic(cron="55 3 * * *")
@app.task(name="invoicing.destroy_expired_identities", queue="maintenance")
def destroy_expired_identities(timestamp: int) -> None:
    retention.destroy_expired()
    retention.destroy_pdfs()
