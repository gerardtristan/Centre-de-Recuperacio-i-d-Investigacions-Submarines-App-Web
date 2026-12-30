"""ENC-157 (decisió 134): els recursos adaptats, amb el seu gest. Cap no es dona per fet fins que el
propietari l'ha vist aquí i ha dit que sí. Cap captura dels originals (el propietari, 27/12/2026).
Contingut inventat."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Recursos amb el seu gest")


def _recurs(codi, nom, gest):
    return {"codi": codi, "nom": nom, "gest": gest}


CONTEXT = {
    "recursos": [
        _recurs("solapas", "Solapas", _("La pestanya creix en obrir-se i les altres li fan lloc.")),
        _recurs("tramite", "Trámite", _("La línia s'omple fins al pas nou.")),
        _recurs("teletipo", "Teletipo", _("La fila activa llisca amb les fletxes del teclat.")),
        _recurs("retorno", "Retorno", _("Al mòbil, cada botó de la barra recorda on eres.")),
        _recurs("recoveco", "Recoveco", _("La secció s'obre amb el contingut que baixa.")),
        _recurs("hojaldre", "Hojaldre", _("En obrir una altra finestra, la de sota s'enfonsa.")),
        _recurs("archivo", "Archivo", _("La carpeta baixa el davant i la fletxa cau a la safata.")),
        _recurs("antefirma", "Antefirma", _("La línia nova s'escriu i en copiar surt la rúbrica.")),
    ],
}
