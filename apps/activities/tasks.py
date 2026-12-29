"""Tasques de la cua del 02 (decisió 012). La lògica és als serveis; aquí només hi ha la crida."""

from django.core.management import call_command
from procrastinate.contrib.django import app

from . import cancellation, card_photos, deadlines, notifications, sessions, states


# Cada 10 minuts: tanca les inscripcions que han arribat a la data límit i posa «en curs» els
# cursos que han començat (RN-M02-02). Idempotent: només actua sobre el que toca.
@app.periodic(cron="*/10 * * * *")
@app.task(name="activities.advance_by_clock", queue="maintenance")
def advance_by_clock(timestamp: int) -> None:
    states.advance_by_clock()


# Cada 10 minuts: fa caducar les inscripcions sense pagar i les ofertes sense acceptar, i ofereix
# les places lliures (RN-M02-08 i 09). Idempotent.
@app.periodic(cron="*/10 * * * *")
@app.task(name="activities.run_deadlines", queue="maintenance")
def run_deadlines(timestamp: int) -> None:
    deadlines.run_deadlines()


# Cada 10 minuts: anul·la el càrrec de les inscripcions cancel·lades amb un pagament en curs quan
# l'intent acaba (RN-M02-37). Idempotent.
@app.periodic(cron="*/10 * * * *")
@app.task(name="activities.retry_pending_voids", queue="maintenance")
def retry_pending_voids(timestamp: int) -> None:
    cancellation.retry_pending_voids()


# Cada 10 minuts: treu de les sessions futures qui ja no pot fer classe (L-M02-05, decisió 101).
# Retirar el rol ja ho fa a l'acte; això cobreix el compte desactivat i la persona anonimitzada.
@app.periodic(cron="5-59/10 * * * *")
@app.task(name="activities.release_former_instructors", queue="maintenance")
def release_former_instructors(timestamp: int) -> None:
    sessions.release_former_instructors()


# Cada dia, al matí: el recordatori als inscrits confirmats (RN-M02-19, VC-23; T-M02-21).
@app.periodic(cron="0 8 * * *")
@app.task(name="activities.send_reminders", queue="maintenance")
def send_reminders(timestamp: int) -> None:
    notifications.send_reminders()


# Cada dia, de matinada: esborra les fotos dels carnets vençudes (VC-57, RN-M02-54; T-M02-47).
@app.periodic(cron="30 3 * * *")
@app.task(name="activities.purge_card_photos", queue="maintenance")
def purge_card_photos(timestamp: int) -> None:
    card_photos.purge_expired()


# Cada hora: esborra les sessions caducades. Una inscripció presencial a mig fer (ENC-144) hi guarda
# el que s'ha escrit d'una persona que potser no s'arriba a inscriure.
@app.periodic(cron="25 * * * *")
@app.task(name="activities.forget_expired_sessions", queue="maintenance")
def forget_expired_sessions(timestamp: int) -> None:
    call_command("clearsessions")
