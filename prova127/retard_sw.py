"""Retarda /service-worker.js abans de llegir la sessió: força l'ordre que al CI surt de tant en tant."""
import os, time
from django.contrib.sessions.middleware import SessionMiddleware

original = SessionMiddleware.process_request
LOG = os.environ.get("RETARD_LOG")

def process_request(self, request):
    if request.path == "/service-worker.js":
        time.sleep(float(os.environ.get("RETARD_SW", "1.5")))
    return original(self, request)

SessionMiddleware.process_request = process_request
original_response = SessionMiddleware.process_response

def process_response(self, request, response):
    response = original_response(self, request, response)
    if LOG:
        c = response.cookies.get("sessionid")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.time()%1000:.3f} {request.method} {request.path} envia={request.COOKIES.get('sessionid','-')[:6]} {response.status_code} set={'-' if c is None else (c.value[:6] or 'ESBORRADA')}\n")
    return response

SessionMiddleware.process_response = process_response
