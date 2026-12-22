# ENC-009d · Informe per departament, subtipus i projecte

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 21/12/2026 15:21 | da33710a | 8 unitàries noves, 1 e2e nova i 2 adaptades (menú) | [A comprovar] |

**En tres línies:** l'informe per departament i el seu CSV existien com a serveis, però només el dashboard en mostrava xifres. Ara hi ha «Despeses i ajuts → Informe per departament»: es tria el departament, el període i l'agrupació (activitat, subtipus o projecte) i surten els marges, les despeses sense activitat, els ajuts en una línia pròpia, els altres ingressos i el total, amb el botó «Baixa el CSV».

## Què s'ha fet
- Pantalla `/gestio/marges/informe/` (MG8: el tresorer i l'administrador; la Junta, en consulta), només de lectura, amb el filtre per GET.
- El CSV és el de `margins.reports.to_csv`, que ja existia: en cèntims enters i amb els textos que comencen com una fórmula protegits (CA-M09-20).
- Detall: [encàrrec ENC-009](../funcionalitats/encarrecs.md#enc-009), punt (d), i [D-23](../funcionalitats/arees/d-despeses-marge-ajuts.md#d-23).

## Decisions i perquè
- **Cap servei nou:** la pantalla només crida `department_report` i `to_csv`. El CSV és el mateix que ja tenia proves (T-M09-14).
- **Una data final anterior a la inicial no fa cap informe:** surt l'error al formulari.
- **Sense permís, «no trobat»:** el President, la Secretaria i el Responsable de cursos no hi entren, tampoc al CSV.

## Problemes trobats
- Cap.

## Com se sap que funciona
- Les 8 proves de `apps/margins/tests/test_report_view.py` es van escriure abans de la vista: l'ajut en una línia pròpia i el total, el CSV en cèntims amb un departament de nom «=…» protegit, la Junta en consulta, el període invertit i «no trobat».
- E2e: el tresorer demana l'informe de General d'octubre i baixa el CSV.

## Evidències
- Captura: `captures/2026-12-21_1518_ENC-009d_informe-departament-1280.png` i `-390.png`
  *21/12/2026 15:18 (Europa/Madrid) · local, dades inventades · commit da33710a*
