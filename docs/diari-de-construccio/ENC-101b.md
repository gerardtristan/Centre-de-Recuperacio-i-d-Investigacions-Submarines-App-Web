# ENC-101b · Els motius escrits a mà dels cobraments desapareixen quan venç el termini legal

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 24/12/2026 10:27 | c08a6d6f | 11 unitàries noves | [A comprovar] |

**En tres línies:** quan s'esborra una persona, els seus cobraments es conserven sis anys, amb els motius que algú hi va escriure («ho ha demanat per…»). Passat el termini, aquests motius ja no expliquen res i poden dir coses de la persona. Ara la plataforma els canvia per la referència. Està construït i apagat.

## Què s'ha fet
- **Motius que se substitueixen:** els de les quotes, els càrrecs, els pagaments a mà, les devolucions, els moviments, les conciliacions desfetes i les factures, i les seves còpies al registre d'activitat.
- **El que no canvia:** l'import, l'estat, la data i qui ho va fer.
- **Quan passa:** la mateixa nit que es destrueix la identitat bloquejada, i mai abans.

## Decisions i perquè
- **És la resposta C del propietari** (P-1234, decisió 132). Mentre dura el termini, el motiu pot caldre per explicar un import.
- **També se substitueixen els motius que escriu la plataforma.** No es distingeixen dels escrits a mà i, passats els sis anys, ja no cal explicar cap import.
- **Una conciliació amb diverses persones** s'espera fins que el termini ha vençut per a totes.
- **Interruptor nou, apagat.** La destrucció de la identitat bloquejada no en té cap, i aquesta no es pot desfer.

## Problemes trobats
- Quatre taules no admetien cap canvi, ni tan sols aquest. La base de dades n'accepta ara un de sol: posar la referència d'una persona esborrada en lloc del motiu, quan la seva identitat ja no hi és.

## Com se sap que funciona
- Una prova crea una persona amb tota mena de motius, l'esborra i comprova que es queden fins a l'últim dia. L'endemà desapareixen tots i cap altra dada no ha canviat.
- Per a cada taula protegida, la base de dades rebutja un altre text, un altre camp, el canvi fora de termini i l'esborrat.
- Els motius d'una altra persona no es toquen, i amb l'interruptor apagat no passa res.

## Evidències
- Sortida de proves · commit c08a6d6f · executada el 24/12/2026 en local (PostgreSQL 16):
  ```
  $ pytest -q (tresoreria, pagaments, factures, RGPD, registre d'activitat, permisos i dades de demostració)
  6963 passed, 1 failed
  $ pytest -q (la que havia fallat, el temps dels saldos amb 50.000 moviments, repetida)
  1 failed (màquina carregada); després, 2 de 2 passades en aquesta branca i 2 de 2 en l'anterior
  $ pytest -m e2e (dades bloquejades, RGPD, ajustos de formularis i conjunt mínim)
  12 passed
  ```
- Sense captures: cap pantalla no canvia.

## Termes nous
Cap.
