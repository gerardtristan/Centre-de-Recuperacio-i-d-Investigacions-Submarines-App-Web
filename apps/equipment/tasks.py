"""Tasques de la cua del 03 (decisió 012). La lògica és als mòduls; aquí només hi ha la crida."""

from procrastinate.contrib.django import app

from . import rental_charges, reviews


# Cada dia, al matí: avís al responsable de material de les revisions que vencen (CA-M03-11).
@app.periodic(cron="0 7 * * *")
@app.task(name="equipment.review_notices", queue="maintenance")
def review_notices(timestamp: int) -> None:
    reviews.send_due_notices()


# Cada 10 minuts: el càrrec d'un lloguer cancel·lat mentre es pagava, quan l'intent acaba
# (RN-M03-20), com `activities.retry_pending_voids`. Idempotent.
@app.periodic(cron="*/10 * * * *")
@app.task(name="equipment.retry_rental_voids", queue="maintenance")
def retry_rental_voids(timestamp: int) -> None:
    rental_charges.retry_voids()
