"""Força l'ordre: /service-worker.js, si porta una sessió, s'atén quan aquella sessió ja no hi és."""
import os
import time

from django.contrib.sessions.middleware import SessionMiddleware

original = SessionMiddleware.process_request
original_response = SessionMiddleware.process_response
LOG = os.environ.get("RETARD_LOG")
ESPERA = float(os.environ.get("RETARD_SW", "0"))
CODI = float(os.environ.get("RETARD_CODI", "0"))


def process_request(self, request):
    key = request.COOKIES.get("sessionid")
    if ESPERA and key and request.path == "/service-worker.js":
        from django.contrib.sessions.models import Session

        end = time.time() + ESPERA
        while time.time() < end and Session.objects.filter(pk=key).exists():
            time.sleep(0.02)
        time.sleep(float(os.environ.get("RETARD_COLA", "0.2")))  # la resposta de l'entrada, amb la galeta nova, arriba abans que aquesta
    if CODI and request.method == "POST" and request.path.endswith("/entrar/codi/"):
        time.sleep(CODI)
    return original(self, request)


def process_response(self, request, response):
    response = original_response(self, request, response)
    if LOG:
        c = response.cookies.get("sessionid")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(
                f"{os.environ.get('PYTEST_XDIST_WORKER', '-')} {time.time() % 1000:.3f} {request.method}"
                f" {request.path} envia={(request.COOKIES.get('sessionid') or '-')[:6]}"
                f" {response.status_code} set={'-' if c is None else (c.value[:6] or 'ESBORRADA')}\n"
            )
    return response


SessionMiddleware.process_request = process_request
SessionMiddleware.process_response = process_response
