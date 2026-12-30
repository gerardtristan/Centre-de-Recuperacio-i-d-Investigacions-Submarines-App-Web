"""ENC-157 (decisió 134): els recursos adaptats, amb el seu gest. Cap no es dona per fet fins que el
propietari l'ha vist aquí i ha dit que sí. Cap captura dels originals (el propietari, 27/12/2026).
Contingut inventat."""

from django.utils.translation import gettext_lazy as _

from apps.previews.screens.blocs_web import ANEMONA, BARCA, NETEJA, NUDIBRANQUI
from apps.website.editor_forms import GROUPS, KINDS, SYNONYMS, icon

TITLE = _("Recursos amb el seu gest")


def _recurs(codi, nom, gest):
    return {"codi": codi, "nom": nom, "gest": gest}


def _projecte(titol, text, foto):
    return {"title": titol, "body": text, "media": foto, "target": "", "camp": {}}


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
        _recurs("vistazo", "Vistazo", _("A l'ordinador, la foto del projecte segueix el cursor.")),
        _recurs("montaje", "Montaje", _("El bloc nou cau al lloc on s'ha clicat «+».")),
        _recurs(
            "arrossega",
            "Montaje · arrossegar",
            _("Per la nansa, un bloc s'arrossega i una línia diu on caurà."),
        ),
        _recurs(
            "retalla",
            "Montaje · fotos",
            _("Estira per retallar i clica per posar el centre de la foto."),
        ),
        _recurs("reflujo", "Reflujo", _("En estrènyer, les peces es recol·loquen.")),
        _recurs("probador", "Probador", _("La miniatura de la plantilla s'obre en gran.")),
        _recurs("cartola", "Cartola", _("Les barres de cada tram es dibuixen un sol cop.")),
        _recurs("gastos", "Gastos", _("L'anell dels costos es dibuixa un sol cop.")),
        _recurs("lapso", "Lapso", _("En obrir una etapa, les barres creixen un sol cop.")),
    ],
    "lapso": [
        (_("Fins a 7 dies"), "4", 80),
        (_("De 8 a 30 dies"), "2", 40),
        (_("Més de 30 dies"), "1", 20),
    ],
    "anell": [(_("Barca"), 42000), (_("Material"), 18000), (_("Assegurances"), 9000)],
    "trams": [(_("Fins a 30 dies"), 60), (_("Més de 60 dies"), 25)],
    "miniatura": NUDIBRANQUI,
    "projectes": {
        "columns": 3,
        "items": [
            _projecte(_("Posidònia"), _("Recollim els fragments arrencats."), NETEJA),
            _projecte(_("Mostreig d'aigua"), _("Mesurem la costa cada mes."), BARCA),
            _projecte(_("Fauna del fons"), _("Apuntem el que veiem."), ANEMONA),
        ],
    },
    # El tauler de debò de l'editor, amb tot el catàleg i sense desar res
    "tauler_grups": [
        (label, [(k, KINDS[k], icon(k), SYNONYMS[k]) for k in kinds]) for label, kinds in GROUPS
    ],
}
