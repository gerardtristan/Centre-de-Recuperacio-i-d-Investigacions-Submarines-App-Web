"""Traça de peticions per trobar la inestabilitat (branca de prova, no es fusiona)."""

import logging
import time

log = logging.getLogger("cris.security")


class Trace:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.time()
        sent = request.COOKIES.get("sessionid", "-")[:6]
        response = self.get_response(request)
        cookie = response.cookies.get("sessionid")
        back = "-" if cookie is None else (cookie.value[:6] or "ESBORRADA")
        log.info(
            "REQ %.3f-%.3f %s %s dest=%s sessio=%s previa=%s -> %s %s set=%s",
            start % 1000, time.time() % 1000, request.method, request.get_full_path(),
            request.headers.get("Sec-Fetch-Dest"), sent, request.COOKIES.get("cris_sessio_previa"),
            response.status_code, response.headers.get("Location"), back,
        )
        return response
