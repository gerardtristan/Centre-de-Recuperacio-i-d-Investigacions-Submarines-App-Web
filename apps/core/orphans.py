"""Responsables orfes (T-RP-02b; RN-RP-12, CA-RP-11): objectes vius el responsable dels quals ja
no té el rol que el fa vàlid. No es desa res: cada mòdul registra una consulta de només lectura i
la llista es calcula cada vegada. Retirar un rol no reassigna res sol (RN-RP-12).

El nucli no importa mai els mòduls: cadascun s'hi registra des del seu `AppConfig.ready`. Cada
fila és un diccionari amb `kind`, `title`, `status`, `responsible` (text), `url` (la fitxa on es
canvia el responsable) i `link` (el verb de l'enllaç; el nom de la fila el posa la plantilla)."""

_PROVIDERS = []


def register(provider) -> None:
    """`provider()` torna les files del seu mòdul."""
    if provider not in _PROVIDERS:
        _PROVIDERS.append(provider)


def orphans() -> list[dict]:
    return [row for provider in _PROVIDERS for row in provider()]
