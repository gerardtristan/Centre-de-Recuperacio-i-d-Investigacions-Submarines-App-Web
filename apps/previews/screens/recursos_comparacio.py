"""ENC-157 (decisió 134): l'original de Moxen al costat de l'adaptació, amb el seu gest. Cap recurs
es dona per fet fins que el propietari l'ha vist aquí i ha dit que sí. Contingut inventat."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Comparació de recursos")


def _recurs(codi, nom, gest):
    return {"codi": codi, "nom": nom, "gest": gest, "original": f"img/moxen/{codi}.png"}


CONTEXT = {
    "recursos": [
        _recurs("solapas", "Solapas", _("La pestanya creix en obrir-se i les altres li fan lloc.")),
        _recurs("tramite", "Trámite", _("La línia s'omple fins al pas nou.")),
        _recurs("teletipo", "Teletipo", _("La fila activa llisca amb les fletxes del teclat.")),
    ],
}
