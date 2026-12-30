"""Quines pantalles es poden obrir al costat d'una altra, dins d'un marc (ENC-175, decisió 134).

Per defecte, cap: `X_FRAME_OPTIONS` és `DENY` a tot arreu. Només passen a `SAMEORIGIN` les pantalles
que pengen d'una entrada del menú de l'administració, i mai les dels comptes, els rols i els
permisos. Una ruta nova que no és al menú (entrar, el codi, un fitxer, una acció) es queda tancada
sense haver-ho de dir."""

from django.middleware.clickjacking import XFrameOptionsMiddleware

from .navigation import ACTIVITY_SCREENS, ENTRIES

# Entrades del menú que mai no van dins d'un marc, amb tot el que en penja.
NEVER_ENTRIES = frozenset({
    "administration:accounts",
    "administration:account_create",
    "administration:permission_matrix",
})  # fmt: skip
# Pantalles soltes que pengen d'una altra entrada i toquen la seguretat d'un compte.
NEVER_ROUTES = frozenset({"administration:member_totp_reset", "administration:member_invite"})

_ALLOWED = (
    frozenset(ACTIVITY_SCREENS)
    | {route for name, _label, kids in ENTRIES if name not in NEVER_ENTRIES
       for route in (name, *kids)}
) - NEVER_ENTRIES - NEVER_ROUTES  # fmt: skip


def can_be_framed(route) -> bool:
    return route in _ALLOWED


class FrameOptionsMiddleware(XFrameOptionsMiddleware):
    def get_xframe_options_value(self, request, response):
        if can_be_framed(getattr(request.resolver_match, "view_name", None)):
            return "SAMEORIGIN"
        return super().get_xframe_options_value(request, response)
