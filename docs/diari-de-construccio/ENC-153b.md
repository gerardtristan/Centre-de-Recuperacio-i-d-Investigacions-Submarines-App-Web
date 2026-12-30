# ENC-153 (b, 1) · La cerca global: els socis i els no socis

| Data i hora (Europa/Madrid) | Commit | Proves | CI |
|---|---|---|---|
| 30/12/2026 11:32 | 04128e43 | unes 1.700 unitàries i 2 de navegador en local (amb la part b, 2) | [A comprovar] |

**En tres línies:** la cerca global ja troba persones, amb la mateixa consulta i els mateixos permisos que el seu llistat. «Gracia» troba «Garcia». D'una persona anonimitzada només surt la referència.

## Què s'ha fet
- Dues fonts del mòdul de socis: socis (P4) i no socis (P24). Cada resultat porta a la fitxa.
- Noms semblants amb `pg_trgm` (migració `core/0149`), només quan la cerca exacta no omple el grup.
- Títols de les fitxes de soci, no soci, alta i canvi o baixa, amb el permís de cada pantalla.

## Decisions i perquè
- **Dues passes per als noms.** Els trigrames sols posaven «Grau» davant de «Garcia» quan s'escrivia «Gracia». Ara només trien candidats (50 com a màxim), i una comparació lletra a lletra decideix i ordena.
- **Cap índex.** Amb un any de dades el PostgreSQL no en faria servir cap. Amb 5.000 persones, s'estalviarien 5 ms.

## Mesura
Amb un any de dades inventades (74 persones, 394 càrrecs i 609 moviments) i totes les fonts, també les de la part (b, 2): de 63 a 123 ms de mediana, sense comptar la pàgina. La primera cerca d'un procés acabat d'engegar triga uns 2 segons.

## Seguretat i privacitat
El correu i el telèfon només es busquen si el compte els pot veure, i el document, amb C2 i sencer; cap dels tres no surt al resultat. La semblança només val per als noms. Una prova comprova que el text no queda en cap registre.

## Captures
![La cerca d'una persona, 1280 px](captures/2026-12-30_1132_ENC-153b_persones-1280.png)
![La cerca d'una persona, 390 px](captures/2026-12-30_1132_ENC-153b_persones-390.png)

*30/12/2026 11:32 (Europa/Madrid) · local, dades inventades*
