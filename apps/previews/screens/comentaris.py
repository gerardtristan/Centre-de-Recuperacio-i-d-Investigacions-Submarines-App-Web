"""ENC-146: el fil de comentaris amb fitxers d'una activitat, amb dades inventades i fixes."""

from datetime import date

from django.utils.translation import gettext_lazy as _

TITLE = _("Comentaris i fitxers d'una activitat")


def _file(name, image=False):
    return {"nom": name, "url": "#", "imatge": image}


def _comment(number, author, day, text, files, **extra):
    base = {"id": number, "autor": author, "data": date(2026, 12, day), "text": text}
    return base | {"fitxers": files} | extra


CONTEXT = {
    "fil": {
        "comentaris": [
            _comment(
                1,
                _("Cursos"),
                20,
                _("Plànol del transsecte i fitxa per apuntar les espècies."),
                [_file("transsecte.pdf"), _file("fitxa-especies.docx")],
            ),
            _comment(
                2,
                _("Biologia"),
                22,
                _("La presentació per al briefing."),
                [_file("briefing-minka.pptx")],
            ),
            _comment(
                3,
                _("Biologia"),
                23,
                _("Fotos del punt d'entrada."),
                [_file("entrada-1.jpg", True), _file("entrada-2.jpg", True)],
                pot_retirar=True,
                retira_url="",
            ),
        ],
        "pot_publicar": True,
        "publicar_url": "",
        "accept": ".jpg,.jpeg,.png,.webp,.heic,.pdf,.docx,.pptx,.xlsx,.odt,.odp,.ods,.txt,.csv",
        "ajuda_fitxers": _("Imatges, PDF, Word, PowerPoint, Excel i més. Fins a 10 fitxers."),
    }
}
