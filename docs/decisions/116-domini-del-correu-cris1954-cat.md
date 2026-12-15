# 116. Domini del correu: cris1954.cat

- **Data:** 14/12/2026
- **Estat:** Acceptada (sí escrit del propietari del 14/12/2026, punt 5). **Substitueix la [085](085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md) en el remitent dels correus** (I-2 i l'advertiment 1), que ja havia substituït el de la [019](019-domini-i-correu.md).
- **Completa:** la [115](115-respostes-del-propietari-del-14-12-2026.md) (respostes del mateix dia) i la línia del domini de les «Regles que sempre s'han de complir» de [`CLAUDE.md`](../../CLAUDE.md).

## Context

La 085 (I-2) va fixar que els correus de la plataforma surten de `cris@cris.es`, que també en rep les respostes, i va advertir que calia el domini cris.es autenticat al proveïdor de correu (SPF i DKIM) abans de producció. El 14/12/2026 el propietari va aclarir que el domini del correu del club no és cris.es, sinó cris1954.cat, que ja és el domini de la plataforma (019).

## Decisió

1. **Els correus de la plataforma surten de `cris@cris1954.cat`**, que **també rep les respostes**.
2. L'adreça és una **variable d'entorn** (no s'escriu al codi).
3. **Els registres SPF i DKIM s'afegeixen a cris1954.cat**, i el domini ha d'estar autenticat al proveïdor de correu (Brevo) abans de producció. És la mateixa condició de la 085 (advertiment 1), ara sobre cris1954.cat.

## Conseqüències

- `CLAUDE.md`: la línia del domini passa a `cris@cris1954.cat` i «cal el domini cris1954.cat autenticat al proveïdor de correu (SPF i DKIM) abans de producció», amb aquesta decisió.
- La [085](085-respostes-del-responsable-a-les-preguntes-pendents-de-t-m00-i-t-m01.md) porta una nota d'estat: substituïda en el remitent per aquesta decisió.
- **Codi (un altre carril):** el valor per defecte de les variables del remitent i de la resposta a `config/settings`, `.env.example` i les proves que el comproven.
- **Pla (PR de les regles del pla de la 115):** el domini del correu allà on el pla diu cris.es.
- Qui afegeix SPF i DKIM al DNS de cris1954.cat és la pregunta de la junta a [`fase1-pendents-externs.md`](../estat/fase1-pendents-externs.md#junta) (P-25).

## Font

Missatge escrit del propietari del 14/12/2026, punt 5:

> «DOMINI: el domini del correu no és cris.es, és cris1954.cat. Els correus surten de cris@cris1954.cat (variable d'entorn), que també rep les respostes, i els registres SPF i DKIM s'afegeixen a cris1954.cat. Nova decisió que substitueix la 085 en aquest punt.»
