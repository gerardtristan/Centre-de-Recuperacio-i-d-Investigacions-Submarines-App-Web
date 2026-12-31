"""Formulari del bloc triat a l'editor (T-M07-06a), fet de l'esquema del catàleg. Només comprova
els tipus: qui decideix si el bloc és vàlid és `blocks.validate`, en desar (RN-M07-15)."""

import re
import unicodedata

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _

from apps.activities import public as activities
from apps.activities.models import Activity

from . import blocks as catalog
from . import media, render
from .models import FaqTopic, MediaAsset

KINDS = {
    "heading": _("Títol"), "text": _("Text"), "quote": _("Cita"), "list": _("Llista"),
    "disclosure": _("Pregunta desplegable"), "callout": _("Avís destacat"),
    "image": _("Imatge"), "gallery": _("Galeria"), "image_text": _("Imatge amb text"),
    "carousel": _("Carrusel d'imatges"), "map": _("Mapa"),
    "video": _("Vídeo"), "file": _("Fitxer"), "section": _("Secció"),
    "divider": _("Separador"), "spacer": _("Espai"), "button": _("Botó"),
    "join_cta": _("Crida «Fes-te soci»"), "newsletter": _("Subscripció al butlletí"),
    "contact_form": _("Formulari de contacte"), "upcoming_activities": _("Properes activitats"),
    "featured_activities": _("Activitats destacades"), "past_activities": _("Activitats fetes"),
    "recent_news": _("Notícies recents"), "faq_topic": _("Preguntes d'un tema"),
    "key_figures": _("Xifres destacades"), "project_cards": _("Targetes de projectes"),
    "featured_trip": _("Sortida destacada"), "shared": _("Bloc compartit"),
}  # fmt: skip
GROUPS = (  # els grups del tauler per afegir blocs (ENC-160)
    (_("Text"), ("heading", "text", "quote", "list", "disclosure", "callout")),
    (_("Fotos"), ("image", "gallery", "carousel", "map", "video")),
    (_("Columnes"), ("section", "image_text", "divider", "spacer")),
    (_("Botons"), ("button", "join_cta", "file", "newsletter", "contact_form")),
    (_("Coses del club"), ("upcoming_activities", "featured_activities", "past_activities",
     "recent_news", "faq_topic", "key_figures", "project_cards", "featured_trip")),
)  # fmt: skip
# Altres paraules amb què es pot buscar cada bloc (ENC-160, criteri 2); el nom ja hi compta.
SYNONYMS = {
    "heading": _("títol capçalera encapçalament"), "text": _("paràgraf escriure"),
    "quote": _("cita frase"), "list": _("punts vinyetes passos"),
    "disclosure": _("pregunta resposta plegar"), "callout": _("avís destacat nota"),
    "image": _("foto imatge fotografia"), "gallery": _("fotos imatges mosaic àlbum"),
    "carousel": _("fotos imatges passades diapositives"), "map": _("mapa lloc ubicació on som"),
    "video": _("vídeo pel·lícula YouTube"), "image_text": _("foto imatge columnes"),
    "section": _("secció dues tres columnes costat"),
    "divider": _("línia ratlla separador"), "spacer": _("marge buit separació"),
    "button": _("enllaç clic"), "join_cta": _("soci alta apuntar-se"),
    "file": _("PDF document descàrrega"), "newsletter": _("butlletí correu subscripció"),
    "contact_form": _("contacte formulari missatge"),
    "upcoming_activities": _("sortides cursos calendari properes"),
    "featured_activities": _("sortides cursos destacades"),
    "past_activities": _("sortides cursos fetes"), "recent_news": _("notícies novetats"),
    "faq_topic": _("preguntes freqüents ajuda"), "key_figures": _("xifres números"),
    "project_cards": _("projectes Minka targetes"), "featured_trip": _("sortida viatge"),
}  # fmt: skip
LABELS = {
    "text": _("Text"), "level": _("Nivell"), "title": _("Títol"), "body": _("Text"),
    "width": _("Amplada"), "attribution": _("Autoria"), "background": _("Fons"),
    "items": _("Elements"), "style": _("Estil"), "question": _("Pregunta"),
    "answer": _("Resposta"), "tone": _("To"), "media": _("Foto"), "caption": _("Peu de foto"),
    "columns": _("Columnes"), "image_side": _("Costat de la foto"), "source": _("Origen"),
    "youtube_id": _("Identificador del vídeo de YouTube"), "video": _("Vídeo propi"),
    "thumbnail": _("Miniatura"), "file": _("Fitxer (PDF)"), "label": _("Text"),
    "size": _("Mida"), "target": _("Destinació"), "count": _("Quantes"),
    "layout": _("Disposició"), "topic": _("Tema"), "activity": _("Activitat (número)"),
    "value": _("Xifra"), "type": _("Tipus"), "department": _("Departament"),
    "anchor": _("Àncora (opcional)"), "url": _("Pàgina del mapa"),
}  # fmt: skip
CHOICES = {
    "none": _("Cap"), "soft": _("Suau"), "marine": _("Marí"), "accent": _("Accent"),
    "normal": _("Normal"), "wide": _("Ampla"), "full": _("Completa"), "bullets": _("Punts"),
    "numbers": _("Números"), "checks": _("Comprovació"), "info": _("Informació"),
    "warning": _("Avís"), "left": _("Esquerra"), "right": _("Dreta"), "small": _("Petit"),
    "medium": _("Mitjà"), "large": _("Gran"), "secondary": _("Secundari"),
    "primary": _("Principal"), "list": _("Llista"), "cards": _("Targetes"),
    "youtube": _("YouTube"), "own": _("Vídeo propi"),
}  # fmt: skip
HELP = {
    "md": _("Negreta, cursiva, enllaços, llistes i títols. Res d'HTML."),
    "target": _("Una pàgina de la web («/qui-som/») o una adreça que comenci per «https://»."),
    "url": _(
        "L'adreça d'una pàgina de mapes pública, que comenci per «https://». S'hi enllaça des de "
        "la foto; el mapa no s'incrusta."
    ),
    "lines": _("Un element per línia."),
    "anchor": _(
        "Perquè el menú porti a aquest títol: «qui-som» és «/#qui-som» a la portada. "
        "Lletres minúscules, xifres i guions; no es pot repetir a la pàgina."
    ),
}
# T-M07-40 (P-41, decisió 110): què demana una foto per sortir aquí i quin crèdit porta a la web.
PHOTO_HELP = _(
    "Només hi surten les fotos amb l'autor i el permís d'ús registrats (i el consentiment, si s'hi "
    "veuen persones). A la web, cada foto porta el crèdit «Foto: autor»; si l'autor no se sap, "
    "és «%(unknown)s» i el crèdit, «Foto: %(unknown)s»."
)
# La variant que pinta la plantilla si el bloc encara no n'ha triat cap, quan no és la primera de la
# llista: el formulari ensenya la que es veu (ENC-159; abans, desar sense tocar res la canviava).
DEFAULTS = {
    ("join_cta", "background"): "marine", ("featured_trip", "background"): "soft",
    ("section", "width"): "wide", ("spacer", "size"): "medium",
    ("gallery", "columns"): 3, ("project_cards", "columns"): 3,
}  # fmt: skip
YES_NO = [("si", _("Sí")), ("no", _("No"))]
ACTIVITY_CROP = _(
    "Una foto d'una activitat no es pot retallar. Sí que se'n pot triar el punt central."
)
MINORS = _("Una foto on surten menors d'edat no es pot publicar des d'aquí.")
NAME_MAX = 40  # ENC-158: llargada del nom curt d'un bloc (format de la llista)
# La icona de cada tipus (ENC-160; §6.20 i §6.54).
ICONS = {
    "heading": "heading", "text": "type", "quote": "quote", "list": "list",
    "disclosure": "circle-help", "callout": "triangle-alert", "image": "image",
    "gallery": "images", "carousel": "gallery-horizontal", "map": "map", "video": "video",
    "image_text": "layout-panel-left", "divider": "minus", "spacer": "move-vertical",
    "section": "columns-2", "button": "rectangle-horizontal", "join_cta": "users",
    "file": "paperclip", "newsletter": "mail", "contact_form": "file-signature",
    "upcoming_activities": "calendar-days", "featured_activities": "star",
    "past_activities": "clock", "recent_news": "scroll", "faq_topic": "circle-help",
    "key_figures": "layout-dashboard", "project_cards": "leaf", "featured_trip": "map-pin",
    "shared": "repeat",
}  # fmt: skip
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")  # «[text](adreça)» → «text»
_MARKS = str.maketrans("", "", "*_`#>[]~")
_DROPPED = {"So", "Sk", "Cs", "Cf", "Co", "Cn", "Mn", "Me"}  # emojis i els seus modificadors
RESERVED_ERROR = _("«%(value)s» ja la fa servir la pàgina: tria'n una altra.")
ANCHOR_ERROR = _("L'àncora només pot tenir lletres minúscules (sense accents), xifres i guions.")


def _is_yes(value: str) -> bool:
    return value == "si"


def groups() -> list:
    """`GROUPS` amb els blocs que ara es poden afegir (ENC-030): cap que no sortiria a la web."""
    return [(label, [k for k in kinds if render.addable(k)]) for label, kinds in GROUPS]


def _kept(char: str) -> bool:
    """Fora els emojis i els seus modificadors; «°» i «©», d'abans dels emojis, es queden."""
    category = unicodedata.category(char)
    return category not in _DROPPED or (category[0] == "S" and char < "\u2000")


def summary(block: dict, text: str = "") -> str:
    """El nom curt del bloc a la llista (ENC-158): el tipus i el primer text que porti (o `text`),
    sense Markdown ni emojis i de `NAME_MAX` caràcters com a màxim."""
    text = text or next(
        (block[k] for k in ("title", "text", "label", "question") if block.get(k)), ""
    )
    text = unicodedata.normalize("NFC", _LINK.sub(r"\1", text)).translate(_MARKS)
    text = " ".join("".join(c for c in text if _kept(c)).split())
    name = f"{KINDS[block['kind']]} · {text}" if text else str(KINDS[block["kind"]])
    return name if len(name) <= NAME_MAX else name[: NAME_MAX - 1].rstrip() + "…"


def icon(kind: str) -> str:
    """La icona del bloc a la llista (ENC-158) i al tauler (ENC-160)."""
    return ICONS.get(kind, "layout-dashboard")


def _photo_tabs():
    """Les dues pestanyes del selector de fotos (T-M07-30, RN-M07-22): les publicables de la
    biblioteca i, a «Fotos d'activitats», només les que el 02 dona com a publicables amb
    consentiment (CA-M07-31; mai un carnet, un avatar ni un document)."""
    active = MediaAsset.objects.filter(
        status=MediaAsset.Status.ACTIVE, content_type__startswith="image/"
    )
    library = [(str(a.key), a.alt_text) for a in active if a.publishable]
    done = [(f"activitat-{p.pk}", p.alt_text) for a in activities.public_past_list()
            for p in activities.publishable_photos(a.pk)]  # fmt: skip
    return [
        {"label": _("Biblioteca de la web"), "photos": library,
         "empty": _("Encara no hi ha cap foto publicable a la biblioteca.")},
        {"label": _("Fotos d'activitats"), "photos": done,
         "empty": _("Cap activitat feta no té fotos publicables amb consentiment.")},
    ]  # fmt: skip


def _photo_field(cls, label, tabs, **kwargs):
    field = cls(label=label, required=False, choices=[c for t in tabs for c in t["photos"]],
                help_text=PHOTO_HELP % {"unknown": media.unknown_author()}, **kwargs)  # fmt: skip
    field.photo_tabs = tabs  # la plantilla `website/admin/_selector_fotos.html` el pinta
    return field


def _offer_current(field, shown) -> None:
    """El que el bloc ja té i el selector no ofereix, perquè ara no es pot publicar (una foto, un
    PDF) o ja no hi és (un tema), també hi surt, triat: si no es toca es conserva, i es pot treure.
    Mai a «Fotos d'activitats» (CA-M07-31)."""
    known = {str(value) for value, _label in field.choices}
    now = shown if isinstance(shown, list) else [shown]
    gone = [k for k in dict.fromkeys(now) if k not in catalog.EMPTY and str(k) not in known]
    if not gone:
        return
    found = MediaAsset.objects.filter(
        status=MediaAsset.Status.ACTIVE, key__in={render._key(k) for k in gone} - {None}
    )
    names = {str(a.key): a.alt_text for a in found}
    extra = [(k, _("%(name)s (ara no es pot publicar)") % {"name": names.get(k) or field.label})
             for k in gone]  # fmt: skip
    field.choices = [*field.choices, *extra]
    if hasattr(field, "photo_tabs"):
        library, *others = field.photo_tabs
        field.photo_tabs = [{**library, "photos": [*library["photos"], *extra]}, *others]


def _not_reserved(value):
    if value in catalog.RESERVED_ANCHORS:
        raise ValidationError(RESERVED_ERROR, params={"value": value})


def _field(name: str, spec: catalog.Field, tabs: list):
    label, t = LABELS.get(name, name), spec.type
    if t in ("text", "md"):
        widget = forms.Textarea(attrs={"rows": 6}) if t == "md" else None
        return forms.CharField(label=label, required=False, max_length=spec.max, widget=widget,
                               help_text=HELP["md"] if t == "md" else "")  # fmt: skip
    if t == "items" and spec.item.type == "media":  # galeria
        return _photo_field(forms.MultipleChoiceField, label, tabs)
    if t == "items":
        return forms.CharField(label=label, required=False, help_text=HELP["lines"],
                               widget=forms.Textarea(attrs={"rows": 5}))  # fmt: skip
    if t == "choice":
        options = [(c, CHOICES.get(c, c)) for c in spec.choices]
        return forms.TypedChoiceField(label=label, choices=options, coerce=type(spec.choices[0]))
    if t == "filters" and name == "type":  # curs o sortida (02)
        return forms.ChoiceField(label=label, choices=[("", "—"), *Activity.Kind.choices],
                                 required=False)  # fmt: skip
    if t == "int" and name == "topic":
        topics = [("", "—")] + [(t.pk, t.name) for t in FaqTopic.objects.all()]
        return forms.TypedChoiceField(label=label, choices=topics, coerce=int, required=False)
    if t in ("int", "filters"):  # el departament, pel número fins que hi hagi el selector
        return forms.IntegerField(label=label, required=False, min_value=spec.min or 1)
    if name == "file":
        found = MediaAsset.objects.filter(status=MediaAsset.Status.ACTIVE, content_type=media.PDF)
        choices = [("", "—")] + [(str(a.key), a.alt_text) for a in found if a.publishable]
        return forms.ChoiceField(label=label, choices=choices, required=False)
    if t == "media":
        return _photo_field(forms.ChoiceField, label, tabs)
    if t in ("target", "url"):
        return forms.CharField(label=label, required=False, max_length=300, help_text=HELP[t])
    if t == "anchor":
        valid = RegexValidator(rf"\A{catalog.ANCHOR.pattern}\Z", ANCHOR_ERROR)
        return forms.CharField(label=label, required=False, max_length=spec.max,
                               help_text=HELP[t], validators=[valid, _not_reserved])  # fmt: skip
    return forms.CharField(label=label, required=False, max_length=100)  # vídeo propi, youtube


def _fields(kind: str):
    """(nom del camp del formulari, camí dins del bloc, camp) per a cada camp editable."""
    for name, spec in catalog.CATALOG[kind].items():
        if spec.type == "columns":
            continue  # P-682: les columnes d'una secció encara no s'editen
        if spec.type == "filters":
            for sub in ("type", "department"):
                yield f"filters_{sub}", ("filters", sub), spec
        elif spec.type == "items" and isinstance(spec.item, dict):
            for i in range(spec.max):
                for sub, item_spec in spec.item.items():
                    yield f"{name}_{i}_{sub}", (name, i, sub), item_spec
        else:
            yield name, (name,), spec


class BlockForm(forms.Form):
    def __init__(self, kind: str, *args, block=None, **kwargs):
        self.kind, block = kind, block or {}
        super().__init__(*args, **kwargs)
        fields = list(_fields(kind))
        tabs = _photo_tabs() if any(_is_photo(spec) for _n, _p, spec in fields) else []
        for form_name, path, spec in fields:
            field = _field(path[-1], spec, tabs)
            if len(path) == 3:
                field.label = f"{LABELS[path[0]]} {path[1] + 1}: {field.label}"
            field.initial = _get(block, path, catalog.CATALOG[kind].get(path[0]))
            if path == ("filters", "type") and field.initial:  # un bloc desat amb `outing`
                field.initial = Activity.Kind.read(field.initial)
            if spec.type == "choice" and not spec.required and field.initial is None:
                field.initial = DEFAULTS.get((kind, path[0]), spec.choices[0])
            if hasattr(field, "choices"):
                _offer_current(field, field.initial)
            self.fields[form_name] = field

    def tabs(self) -> list:
        """Les dues pestanyes del panell (ENC-158): «Aspecte» porta les variants de llista tancada
        (regla 2 del lot J) i «Contingut», la resta."""
        look = {name for name, path, spec in _fields(self.kind)
                if spec.type == "choice" and path[-1] != "source"}  # fmt: skip
        return [(_("Contingut"), [f for f in self if f.name not in look]),
                (_("Aspecte"), [f for f in self if f.name in look])]  # fmt: skip

    def to_block(self, old: dict) -> dict:
        """El bloc nou amb els camps omplerts; conserva `hidden` i les columnes i, tal com era, tot
        camp que ningú no ha tocat (ENC-159, criteri 1): el navegador envia els salts de línia com a
        CRLF i la variant que ensenya, i les fotos en l'ordre del selector."""
        new = {k: old[k] for k in ("kind", "hidden", "columns") if k in old}
        new["kind"] = self.kind
        for form_name, path, _spec in _fields(self.kind):
            value = self.cleaned_data.get(form_name)
            parent = catalog.CATALOG[self.kind].get(path[0])
            if isinstance(value, str):
                value = value.replace("\r\n", "\n")
            if self._untouched(form_name, value):
                value = _get(old, path, None)
            elif _is_list_of(parent, "text"):
                value = [line.strip() for line in (value or "").splitlines() if line.strip()]
            elif isinstance(value, list):  # una galeria: les d'abans, en el seu ordre, i les noves
                before = _get(old, path, None) or []
                value = [k for k in before if k in value] + [k for k in value if k not in before]
            if value in catalog.EMPTY:
                continue
            if len(path) == 1:
                new[path[0]] = value
            elif len(path) == 2:
                new.setdefault(path[0], {})[path[1]] = value
            else:
                items = new.setdefault(path[0], [])
                while len(items) <= path[1]:
                    items.append({})
                items[path[1]][path[2]] = value
        new = {k: [i for i in v if i != {}] if isinstance(v, list) else v for k, v in new.items()}
        return _framed(new, old.get("framing"))

    def _untouched(self, name: str, value) -> bool:
        """`value` és el que el formulari ensenyava (`initial`), amb els ulls del navegador."""
        shown = self.fields[name].initial
        if isinstance(shown, str) and isinstance(value, str):
            return value.strip() == shown.replace("\r\n", "\n").strip()
        return value == shown


def _framed(block: dict, framing) -> dict:
    """El bloc amb el retall i el punt central de les fotos que encara porta (RN-M07-28)."""
    shown = media.block_media_keys([block])
    kept = {key: frame for key, frame in (framing or {}).items() if key in shown}
    block = {k: v for k, v in block.items() if k != "framing"}
    return {**block, "framing": kept} if kept else block


def with_photo(block: dict, field: str, position: int | None, ref: str) -> dict:
    """ENC-161: posa la foto `ref` al camp `field` del formulari. En una galeria o un carrusel,
    substitueix la de `position` o, sense, s'hi afegeix al final."""
    found = (p for name, p, spec in _fields(block["kind"]) if name == field and _is_photo(spec))
    path = next(found, None)
    if path is None:
        raise ValueError(field)
    if not media.usable(ref):
        raise ValidationError(media.NOT_PUBLISHABLE)
    if len(path) == 3:  # una targeta de projecte
        items = [dict(item) for item in block.get(path[0]) or []]
        items[path[1]][path[2]] = ref
        return _framed({**block, path[0]: items}, block.get("framing"))
    value = ref
    if _is_list_of(catalog.CATALOG[block["kind"]][field], "media"):
        value = list(block.get(field) or [])
        if position is None:
            value.append(ref)
        elif 0 <= position < len(value):
            value[position] = ref
        else:
            raise IndexError(position)
    return _framed({**block, field: value}, block.get("framing"))


def with_frame(block: dict, ref: str, crop: str, focal: str) -> dict:
    """ENC-161: el retall i el punt central d'una foto del bloc, en % de la foto sencera. Buits: la
    foto sencera i el punt central de la biblioteca."""
    if ref not in media.block_media_keys([block]):
        raise ValueError(ref)
    if (crop and not catalog.crop_box(crop)) or (focal and not catalog.focal_point(focal)):
        raise ValueError(crop, focal)
    crop = "" if crop == "0-0-100-100" else crop
    if crop and catalog.activity_photo(ref):  # P-1379: mai una còpia (RN-M07-22)
        raise ValidationError(ACTIVITY_CROP)
    frame = {k: v for k, v in (("crop", crop), ("focal", focal)) if v}
    framing = {k: v for k, v in (block.get("framing") or {}).items() if k != ref}
    return _framed(block, {**framing, ref: frame} if frame else framing)


class PhotoForm(forms.Form):
    """Una foto pujada des de la pàgina (ENC-161): el mateix que demana la biblioteca, tot de cop,
    perquè qui edita la pàgina no en podrà canviar després el consentiment (RN-M07-28)."""

    photo = forms.FileField(
        label=_("Foto"), help_text=_("JPG, PNG o WebP. Se li treu la ubicació."),
        error_messages={"required": _("Tria una foto.")},
    )  # fmt: skip
    alt_text = forms.CharField(
        label=_("Text alternatiu"), max_length=300,
        help_text=_("Què es veu a la foto, per a qui no la pot veure."),
        error_messages={
            "required": _("Escriu què es veu a la foto: sense text alternatiu no es pot publicar.")
        },
    )  # fmt: skip
    author = forms.CharField(label=_("Autor"), max_length=200, required=False)
    licence_note = forms.CharField(
        label=_("Permís d'ús"), max_length=300,
        help_text=_("Qui ens deixa fer servir la foto. Per exemple, «Cedida al club»."),
        error_messages={"required": _("Escriu qui ens deixa fer servir la foto.")},
    )  # fmt: skip
    shows_people = forms.TypedChoiceField(
        label=_("S'hi veuen persones?"), choices=YES_NO, coerce=_is_yes, widget=forms.RadioSelect,
        error_messages={"required": _("Digues si s'hi veuen persones.")},
    )  # fmt: skip
    people_consent = forms.BooleanField(
        label=_("Tinc el consentiment de totes les persones que hi surten"), required=False
    )
    shows_minors = forms.TypedChoiceField(
        label=_("Hi surten menors d'edat?"), choices=YES_NO, coerce=_is_yes, required=False,
        empty_value=None, widget=forms.RadioSelect,
    )  # fmt: skip

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["author"].help_text = _(
            "Si no se sap, deixa-ho buit: el crèdit serà «Foto: %(unknown)s»."
        ) % {"unknown": media.unknown_author()}

    def clean(self):
        data = super().clean()
        if data.get("shows_people") is False:  # res del que s'hagi marcat abans hi compta
            return {**data, "people_consent": False, "shows_minors": False}
        if data.get("shows_people"):
            if data.get("shows_minors") is None and "shows_minors" not in self.errors:
                self.add_error("shows_minors", _("Digues si hi surten menors d'edat."))
            elif data.get("shows_minors"):
                self.add_error("shows_minors", MINORS)
            if not data.get("people_consent"):
                self.add_error("people_consent", _("Sense el seu consentiment no es pot pujar."))
        return data


def _is_photo(spec) -> bool:
    return spec.type == "media" or _is_list_of(spec, "media")


def _is_list_of(spec, item_type: str) -> bool:
    return bool(spec) and spec.type == "items" and getattr(spec.item, "type", None) == item_type


def _get(block: dict, path: tuple, parent):
    if len(path) == 1:
        value = block.get(path[0])
        if _is_list_of(parent, "text"):
            return "\n".join(value or [])
        return value
    if len(path) == 2:
        return (block.get(path[0]) or {}).get(path[1])
    items = block.get(path[0]) or []
    return items[path[1]].get(path[2]) if path[1] < len(items) else None
