"""Tasques de la cua dels ajuts (decisió 012). La lògica és als mòduls; aquí només la crida."""

from procrastinate.contrib.django import app

from . import reminders, retention


# Cada dia al matí: els avisos de tancament, resposta i justificació (RN-M09A-04 i 05).
@app.periodic(cron="0 8 * * *")
@app.task(name="grants.send_reminders", queue="maintenance")
def send_reminders(timestamp: int) -> None:
    reminders.send_due()


# Cada dia, de matinada, després dels proveïdors (`expenses`): els paquets de justificació amb el
# termini legal vençut (P-1211 A) i les resolucions sense cap ingrés (MAN-84). Amb
# l'interruptor apagat no fa res.
@app.periodic(cron="5 4 * * *")
@app.task(name="grants.destroy_expired_packages", queue="maintenance")
def destroy_expired_packages(timestamp: int) -> None:
    retention.destroy_expired_packages()
    retention.destroy_expired_resolutions()
