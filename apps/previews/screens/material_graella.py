"""ENC-150: la graella de material d'una activitat, amb dades inventades i fixes. El servidor hi
posarà els participants, el material de l'activitat i les accions que el compte pot fer."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Material de l'activitat")

TYPES = (_("Neoprè"), _("Jaquet"), _("Regulador"), _("Ordinador"), _("Llanterna"))


def _row(name, *cells, note=""):
    celles = [
        {
            "tipus": kind,
            "estat": state,
            "detall": detail,
            "url": "" if state in ("propi", "no_demanat") else "#",
            **(extra[0] if extra else {}),
        }
        for kind, (state, detail, *extra) in zip(TYPES, cells, strict=True)
    ]
    return {"nom": name, "url": "#", "nota": note, "celles": celles}


OWN = ("propi", "")
NOT_ASKED = ("no_demanat", "")
ONE = ("centre", _("1 unitat"))
DELIVER = {"accio": {"text": _("Lliura"), "url": "#"}}
TAKE_BACK = {"accio": {"text": _("Retorna"), "url": "#"}}
BLOCKED = {"alerta": True, "nota": _("en revisió")}

CONTEXT = {
    "graella": {
        "accions": [
            {"text": _("Tots els jaquets que falten, del centre"), "url": "#", "dialeg": False},
            {"text": _("Assigna peces del club per talla"), "url": "#", "dialeg": False},
            {"text": _("Llista de lloguer per al centre"), "url": "#", "icona": "file-down"},
        ],
        "tipus": [{"nom": name} for name in TYPES],
        "files": [
            _row("Teresa Roca Vidal", OWN, OWN, OWN, ("club", "ORD-02", TAKE_BACK), NOT_ASKED),
            _row(
                "Dolors Arnau Peris",
                ("club", "NEO-04 · M", DELIVER),
                ("centre", _("talla M")),
                ONE,
                OWN,
                ("club", "LLA-01", DELIVER),
            ),
            _row(
                "Emma Batalla Vives",
                ("per_assignar", _("talla S")),
                ("centre", _("talla S")),
                ONE,
                ("club", "ORD-05", BLOCKED),
                NOT_ASKED,
            ),
            _row(
                "Quim Armengol Sunyer",
                ("sense_resposta", ""),
                ("sense_resposta", ""),
                ("sense_resposta", ""),
                ("sense_resposta", ""),
                NOT_ASKED,
                note=_("inscripció: llista d'espera"),
            ),
        ],
    }
}
for number, row in enumerate(CONTEXT["graella"]["files"], 1):
    row["id"] = number
