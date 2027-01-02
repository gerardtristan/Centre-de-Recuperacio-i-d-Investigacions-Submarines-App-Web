"""El rellotge de les proves, mogut. Dos usos:

- Amb la variable `RELLOTGE_DIES`, per trobar les proves que caducaran (conftest.py l'importa
  sempre): `RELLOTGE_DIES=365 python -m pytest` les passa com si fos d'aquí a un any. Sense la
  variable, o buida, el rellotge no es mou.
- `moved`, per a les proves d'un calendari escrit (fixture `january_2027`, a conftest.py).

Mou `django.utils.timezone`, `time.time`, la data dels fitxers i els codis de pyotp. No mou el
rellotge de PostgreSQL ni `date.today()`: una prova que compara amb avui fa servir
`timezone.localdate()`.
"""

import datetime
import os
import time
import wsgiref.handlers
from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

import pyotp.totp
from django.utils import timezone

real_time, real_mtime = time.time, os.path.getmtime
real_clock = SimpleNamespace(time=real_time, gmtime=time.gmtime)


class _AnyDatetime(type):
    def __instancecheck__(cls, value):
        return isinstance(value, datetime.datetime)


@contextmanager
def moved(delta: datetime.timedelta):
    seconds = delta.total_seconds()

    class Clock(datetime.datetime, metaclass=_AnyDatetime):
        @classmethod
        def now(cls, tz=None):
            return (datetime.datetime.now(datetime.UTC) + delta).astimezone(tz)

    with (
        mock.patch.object(timezone, "datetime", Clock),
        mock.patch.object(time, "time", lambda: real_time() + seconds),
        mock.patch.object(os.path, "getmtime", lambda path: real_mtime(path) + seconds),
        mock.patch.object(pyotp.totp, "datetime", SimpleNamespace(datetime=Clock)),
        # La capçalera `Date` queda amb l'hora real, com el navegador: si va per darrere de la data
        # dels fitxers, el navegador no desa cap script i els torna a demanar a cada pantalla.
        mock.patch.object(wsgiref.handlers, "time", real_clock),
    ):
        yield


if days := int(os.environ.get("RELLOTGE_DIES") or 0):
    _whole_run = moved(datetime.timedelta(days=days))
    _whole_run.__enter__()
