"""Passades automàtiques: cada element per separat (MAN-92, ENC-183)."""

import logging

from django.db import transaction

logger = logging.getLogger(__name__)


def one_by_one(keys, step, what) -> list:
    """Fa `step(key)` per a cada clau, cadascuna en la seva transacció, i torna els resultats.

    Un error desfà només aquell element, queda al registre del servidor (`what` i la clau, cap dada
    personal) i no atura els altres. Al final es torna a llançar el primer: la feina de la cua queda
    fallida i es veu. L'element que ha fallat es torna a provar a la passada següent."""
    done, failed = [], None
    for key in keys:
        try:
            with transaction.atomic():
                done.append(step(key))
        except Exception as error:
            logger.exception("%s %s", what, key)
            failed = failed or error
    if failed is not None:
        raise failed
    return done
