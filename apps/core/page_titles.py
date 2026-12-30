"""El títol d'una pantalla de l'administració a partir del seu camí (ENC-153 i ENC-155; RN-M01-110).

El navegador només desa camins; el títol, que pot portar un nom, el posa el servidor cada cop amb
els permisos del moment. Un camí que no és de l'administració, que no té títol o que el compte no
pot obrir ara desapareix sense dir-ho.

Les pantalles del menú ja hi són. Una fitxa amb identificador la registra el seu mòdul a
l'`AppConfig.ready()`: `register(ruta, permisos, títol, icona)`. El permís es comprova abans de
cridar `títol(account, permissions, **identificadors)`, que torna el text o `None`."""

from django.urls import Resolver404, resolve, reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .search import Result, check_needs

_PAGES: dict[str, tuple] = {}


def register(route, needs, title, icon) -> None:
    check_needs(route, needs)
    _PAGES[route] = (needs, title, icon)


def has_title(route) -> bool:
    return route in _PAGES


def _match(path):
    """La ruta de l'administració d'un camí intern, sense paràmetres; si no ho és, `None`."""
    if not path.startswith("/") or "?" in path or "#" in path:
        return None
    if not url_has_allowed_host_and_scheme(path, allowed_hosts=None):  # «//», «/\\», control
        return None
    try:
        match = resolve(path)
    except Resolver404:
        return None
    return match if match.namespaces[:1] == ["administration"] else None


def for_paths(paths, account, permissions, *, menu_label=False) -> list[Result]:
    """Amb `menu_label` (les pestanyes), una pantalla que no té títol porta el de l'entrada del menú
    d'on penja, si el compte la veu: no diu res de què hi ha a dins."""
    from apps.accounts import navigation

    screens = {screen.url: screen for screen in navigation.screens(account, permissions)}
    parents = {}
    if menu_label:
        for name, _label, children in navigation.visible_entries(account, permissions):
            parents = dict.fromkeys(children, screens[reverse(name)]) | parents
    results = []
    for path in paths:
        if path in screens:
            results.append(Result(str(screens[path].label), path, "", screens[path].icon))
            continue
        match = _match(path)
        if match is None:
            continue
        if match.view_name not in _PAGES:
            if parent := parents.get(match.view_name):
                results.append(Result(str(parent.label), path, "", parent.icon))
            continue
        needs, title, icon = _PAGES[match.view_name]
        if navigation.groups_met(account, needs, permissions):
            if text := title(account, permissions, **match.kwargs):
                results.append(Result(text, path, "", icon))
    return results
