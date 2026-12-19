"""Marca de versió del peu (T-DX-316; design-system §6.35): «abc1234 · 18/12/2026».

Només amb SHOW_VERSION_STAMP encès (la demo i el servidor de proves; producció, no) i amb un commit
conegut. El commit i la data venen de l'entorn de qui desplega: aquí només es validen, perquè un
valor estrany no acabi al peu de totes les pàgines.
"""

import re

from django.conf import settings

COMMIT = re.compile(r"[0-9a-f]{4,40}")
DATE = re.compile(r"[0-9/: -]{1,20}")


def version_stamp(request) -> dict:
    commit = (settings.APP_COMMIT or "").strip().lower()
    if not settings.SHOW_VERSION_STAMP or not COMMIT.fullmatch(commit):
        return {}
    built_at = (settings.APP_BUILT_AT or "").strip()
    return {
        "version_stamp": {"commit": commit, "date": built_at if DATE.fullmatch(built_at) else ""}
    }
