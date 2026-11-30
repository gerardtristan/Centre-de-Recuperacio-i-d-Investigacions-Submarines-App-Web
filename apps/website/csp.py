"""CSP de la web pública (RN-M07-20, T-M07-27): tot del mateix origen i, només amb
`website.youtube_enabled` encès, els marcs de `youtube-nocookie.com`. S'aplica a totes les rutes de
`website/urls.py` (`public`), la de les pàgines inclosa."""

from functools import wraps

from apps.core import business_settings

YOUTUBE = "https://www.youtube-nocookie.com"
# L'únic estil en línia: el que l'HTMX 2.0.4 posa al <head> per als indicadors
# (`includeIndicatorStyles`). shortcut: l'empremta canvia amb la versió de l'HTMX; la prova e2e de
# la consola ho detecta. Treure-la quan la base desactivi aquest estil (T-DX-185).
HTMX_STYLE = "'sha256-bsV5JivYxvGywDAZ22EZJKBFip65Ng9xoJVLbBg7bdo='"


def policy() -> str:
    rules = ["default-src 'self'", f"style-src 'self' {HTMX_STYLE}", "base-uri 'self'"]
    if business_settings.get("website.youtube_enabled"):
        rules.append(f"frame-src {YOUTUBE}")
    return "; ".join(rules)


def public(view):
    """La capçalera a la resposta de la vista, si no en porta una de pròpia."""

    @wraps(view)
    def wrapped(request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        response.headers.setdefault("Content-Security-Policy", policy())
        return response

    wrapped.csp = True
    return wrapped
