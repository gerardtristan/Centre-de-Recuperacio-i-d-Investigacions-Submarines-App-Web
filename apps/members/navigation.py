"""Navegació de l'àrea del soci (T-DX-238; auditoria T-DX-220, P1-3; P-985 A i P-986 A): una sola
llista per als tres menús (la barra i el ventall del mòbil, el panell de l'escriptori i la
navegació sense JavaScript), en el mateix ordre a totes les mides.

- Entrades principals: Inici, Activitats, El meu carnet i Les meves quotes.
- «Més», en cinc grups: El meu compte, Configuració, Tràmits, Documents i Ajuda.

Es construeix al servidor amb el compte de la sessió. Amagar una entrada no és cap control:
cada vista torna a comprovar qui hi pot entrar. Els textos són etiquetes de la interfície, no
valors de negoci."""

from dataclasses import dataclass

from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext_lazy as _

from apps.core import business_settings, notices

# clau: (ruta, etiqueta, etiqueta curta de la barra, icona, condició, rutes que la marquen)
ENTRIES = {
    "home": ("core:home", _("Inici"), _("Inici"), "house", None, ()),
    "activities": (
        "activities:mine",
        _("Activitats"),
        _("Activitats"),
        "calendar-days",
        None,
        # T-DX-238: també a les pàgines públiques de les activitats, amb sessió
        ("activities:member_enrol", "activities:public_list", "activities:public_detail"),
    ),
    "card": (
        "members:card",
        _("El meu carnet"),
        _("Carnet"),
        "id-card",
        "member",
        ("members:card_renew",),
    ),
    "fees": (
        "members:fees",
        _("Les meves quotes"),
        _("Quotes"),
        "receipt",
        "member",
        (
            "members:fee_detail",
            "members:fee_instalments",
            "payments:charge",
            "payments:pay_card",
            "payments:pay_bizum",
            "payments:pay_transfer",
            "payments:attempt_status",
            "payments:receipt",
        ),
    ),
    # ENC-004 (§6.36): la safata d'avisos, amb el número d'avisos sense llegir del compte.
    "notices": ("core:notices", _("Avisos"), _("Avisos"), "list", None, ()),
    # ENC-167: les activitats guardades (Marcador).
    "saved": ("activities:saved", _("Activitats guardades"), _("Guardades"), "star", None, ()),
    "profile": (
        "members:profile",
        _("El meu perfil"),
        _("Perfil"),
        "user",
        None,
        (
            "members:declare_expiry",
            "members:consent",
            "members:change_email",
            "members:birth_date",
            "members:erase",
            "members:export_data",
            "licences:mine",
            "licences:documents",  # ENC-134
        ),
    ),
    "security": (
        "accounts:security",
        _("Seguretat i aparença"),
        _("Seguretat"),
        "shield-check",
        None,
        ("accounts:totp_enrol", "accounts:totp_disable"),
    ),
    "fee_method": (
        "payments:fee_method",
        _("Com pago la quota"),
        _("Pagament"),
        "credit-card",
        "member",
        ("payments:saved_card", "payments:saved_card_remove"),
    ),
    "mandate": (
        "payments:mandate",
        _("Mandat de domiciliació"),
        _("Mandat"),
        "file-signature",
        "mandate",
        ("payments:mandate_revoke",),
    ),
    "newsletter": ("website:my_newsletter", _("Butlletí"), _("Butlletí"), "mail", "newsletter", ()),
    "change_type": (
        "members:change_type",
        _("Canvi de tipus"),
        _("Canvi de tipus"),
        "repeat",
        "member",
        ("members:change_type_withdraw",),
    ),
    "leave": ("members:leave", _("Baixa"), _("Baixa"), "door-open", "member", ()),
    "certifications": (
        "activities:my_certifications",
        _("Les meves titulacions"),
        _("Titulacions"),
        "badge-check",
        None,
        ("activities:my_certification_photo", "licences:filing_identity"),
    ),
    "invoices": (
        "invoicing:my_invoices",
        _("Les meves factures"),
        _("Factures"),
        "file-down",
        None,
        (),
    ),
    "help": (
        "website:help",
        _("Ajuda i tutorials"),
        _("Ajuda"),
        "circle-help",
        None,
        ("website:tutorial", "core:install_help_iphone"),
    ),
}

MAIN = ("home", "activities", "card", "fees")
GROUPS = (
    (_("El meu compte"), "user", ("notices", "saved", "profile", "security")),
    (_("Configuració"), "settings", ("fee_method", "mandate", "newsletter")),
    (_("Tràmits"), "file-signature", ("change_type", "leave")),
    (_("Documents"), "file-down", ("certifications", "invoices")),
    (_("Ajuda"), "circle-help", ("help",)),
)


@dataclass(frozen=True)
class Entry:
    key: str
    url: str
    label: str
    short: str
    icon: str
    current: bool
    count: int = 0  # avisos sense llegir (ENC-004): 0 vol dir cap número ni cap punt


@dataclass(frozen=True)
class Group:
    label: str
    icon: str
    entries: tuple[Entry, ...]

    @property
    def current(self) -> bool:
        return any(e.current for e in self.entries)

    @property
    def unread(self) -> bool:
        return any(e.count for e in self.entries)


@dataclass(frozen=True)
class MemberNav:
    main: tuple[Entry, ...]
    groups: tuple[Group, ...]

    @property
    def bar_start(self):
        """La barra del mòbil: la meitat de les entrades, «Més» al mig i l'altra meitat (sense
        soci, Inici, «Més» i Activitats: «Més» sempre al centre)."""
        return self.main[: len(self.main) // 2]

    @property
    def bar_end(self):
        return self.main[len(self.main) // 2 :]

    @property
    def unread(self) -> bool:
        """Hi ha avisos sense llegir: el punt dels contenidors tancats del camí (§6.36)."""
        return any(g.unread for g in self.groups)

    @property
    def more_current(self) -> bool:
        return any(g.current for g in self.groups)

    @property
    def flat(self) -> tuple[Entry, ...]:
        """La navegació sense JavaScript: les mateixes entrades, en el mateix ordre."""
        return self.main + tuple(e for g in self.groups for e in g.entries)


def _conditions(request):
    from apps.payments.templatetags.payments_nav import mandate_signing_enabled
    from apps.website import newsletter

    person = getattr(request.user, "person", None)
    is_member = bool(person and getattr(person, "member", None))
    return {
        None: True,
        "member": is_member,
        "mandate": is_member and mandate_signing_enabled({"request": request}),
        "newsletter": bool(business_settings.get(newsletter.ENABLED)),
    }


def _unread(request) -> int:
    """Els avisos sense llegir (ENC-004): un sol COUNT per petició, encara que diverses
    plantilles de la mateixa pàgina construeixin el menú."""
    if getattr(request, "_avisos_sense_llegir", None) is None:
        request._avisos_sense_llegir = notices.unread_count(request.user)
    return request._avisos_sense_llegir


def build(request) -> MemberNav:
    current = getattr(request.resolver_match, "view_name", None)
    allowed = _conditions(request)

    def entry(key):
        name, label, short, icon, condition, children = ENTRIES[key]
        if not allowed[condition]:
            return None
        try:
            url = reverse(name)
        except NoReverseMatch:  # una ruta que aquest desplegament no té
            return None
        count = _unread(request) if key == "notices" else 0
        return Entry(key, url, label, short, icon, current == name or current in children, count)

    def entries(keys):
        return tuple(e for e in map(entry, keys) if e)

    groups = (Group(label, icon, entries(keys)) for label, icon, keys in GROUPS)
    return MemberNav(entries(MAIN), tuple(g for g in groups if g.entries))
