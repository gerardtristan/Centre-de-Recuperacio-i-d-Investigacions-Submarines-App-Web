"""ENC-119 (decisió 134): les peces comunes del llistat i de la fitxa (sistema de disseny §6.37),
amb els estats buit, carregant i error. Contingut inventat i fix; cap consulta."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Peces del llistat i de la fitxa")
MOSTRARI = True

CONTEXT = {
    "files": [
        {"nom": "Marta Puig Inventada", "alta": "03/02/2025", "import": "45,00 €"},
        {"nom": "Martí Serra Inventat", "alta": "14/05/2025", "import": "30,00 €"},
    ],
}
