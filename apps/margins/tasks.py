"""Tasques de la cua dels marges (decisió 012). La lògica és als serveis."""

from procrastinate import RetryStrategy
from procrastinate.contrib.django import app

from . import alerts


# MAN-89: l'avís de tancar les inscripcions que no s'ha pogut posar a la cua. Reintents espaiats
# (4, 16, 64… segons) durant unes 24 hores, com els dels esdeveniments; després, la feina queda
# fallida.
# shortcut: llavors l'avís es perd i no ho diu a ningú; cal que `queue_health` miri les fallides.
@app.task(
    name="margins.retry_closing_alert",
    queue="maintenance",
    retry=RetryStrategy(max_attempts=8, exponential_wait=4),
)
def retry_closing_alert(activity_id: int) -> None:
    alerts.retry_closing(activity_id)
