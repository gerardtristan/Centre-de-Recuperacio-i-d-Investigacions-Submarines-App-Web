"""ENC-119 (decisió 134): les peces comunes del llistat i de la fitxa (sistema de disseny §6.37),
amb els estats buit, carregant i error. Contingut inventat i fix; cap consulta."""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.core.money import EuroField


class _Imports(forms.Form):  # ENC-163: el camp d'import, buit, ple i amb error
    buit = EuroField(label=_("Import"), required=False)
    ple = EuroField(label=_("Quota anual"), required=False)
    erroni = EuroField(label=_("Preu"))


TITLE = _("Peces del llistat i de la fitxa")
MOSTRARI = True

CONTEXT = {
    "imports": _Imports({"ple": "1.234,50", "erroni": "quaranta"}, auto_id="pl-%s"),
    "files": [
        {"nom": "Marta Puig Inventada", "alta": "03/02/2025", "import": "45,00 €"},
        {"nom": "Martí Serra Inventat", "alta": "14/05/2025", "import": "30,00 €"},
    ],
}
