"""Tasques de la cua de les despeses (decisió 012). La lògica és als serveis."""

from procrastinate.contrib.django import app

from . import retention


# Cada dia, de matinada: el nom i el NIF dels proveïdors que són persones, passat el termini legal
# (ENC-052; P-1075 A). Amb l'interruptor apagat no fa res.
@app.periodic(cron="55 3 * * *")
@app.task(name="expenses.destroy_expired_identities", queue="maintenance")
def destroy_expired_identities(timestamp: int) -> None:
    retention.destroy_expired()
