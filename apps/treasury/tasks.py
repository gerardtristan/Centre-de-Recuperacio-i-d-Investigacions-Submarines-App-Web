"""Tasques de la cua de la tresoreria (decisió 012). La lògica és als serveis."""

from procrastinate.contrib.django import app

from . import retention


# Cada dia, de matinada: el concepte de les línies de l'extracte, passat el termini legal (ENC-101;
# P-1235 A). Amb l'interruptor apagat no fa res.
@app.periodic(cron="10 4 * * *")
@app.task(name="treasury.destroy_expired_concepts", queue="maintenance")
def destroy_expired_concepts(timestamp: int) -> None:
    retention.destroy_expired_concepts()
