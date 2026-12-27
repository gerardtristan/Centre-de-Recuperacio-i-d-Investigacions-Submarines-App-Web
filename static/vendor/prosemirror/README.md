# ProseMirror (ENC-159, decisió 134)

L'única peça de tercers d'escriure sobre la pàgina. Només la carrega la vista prèvia de l'editor
(`templates/website/admin/page_preview.html`), mai la web pública. Sense CDN (decisió 046).

Baixada el 27/12/2026 del registre oficial (`https://registry.npmjs.org/`). Els tres últims
paquets són del mateix autor i ProseMirror els necessita per funcionar.

| Paquet | Versió | Llicència | Integritat (la del registre, comprovada per npm) |
|---|---|---|---|
| prosemirror-commands | 1.7.3 | MIT | `sha512-0qasJJL5b8qa12ofih8FNsEHHGND83CxKHTYqnkyBB0jZXyeoZCnknJW/TjSs9Tv3l5aHWTnCaPeYI8BdpCIJQ==` |
| prosemirror-history | 1.5.3 | MIT | `sha512-eVxyydMxDLDud1kfuLjv6TgNeu0gsjoSSZC88gRlZezUblmfhOjPPBI2Xe26619EwlO/0vdeeyio7DQTXj8GrA==` |
| prosemirror-keymap | 1.2.3 | MIT | `sha512-4HucRlpiLd1IPQQXNqeo81BGtkY8Ai5smHhKW9jjPKRc2wQIxksg7Hl1tTI2IfT2B/LgX6bfYvXxEpJl7aKYKw==` |
| prosemirror-model | 1.26.0 | MIT | `sha512-nCbqZZj862Szny6XpxDHRObBxENtGAX598t0bOecSJA0HznoeQ3fDRJAWZ2HYzdydexnnYgJBVBk9h9qLPCz1Q==` |
| prosemirror-schema-list | 1.6.1 | MIT | `sha512-QiL/QjgCWr+3Mhukm48E5d3XCC8lVEIanixGkXbWKUyxCUGy4ntVffFapmMwQ4vxhZw+8i7117W2N6FSyqyWfA==` |
| prosemirror-state | 1.4.4 | MIT | `sha512-6jiYHH2CIGbCfnxdHbXZ12gySFY/fz/ulZE333G6bPqIZ4F+TXo9ifiR86nAHpWnfoNjOb3o5ESi7J8Uz1jXHw==` |
| prosemirror-transform | 1.13.1 | MIT | `sha512-51Zo6e7ZdZw6VQh1TS3HMHgEbUWmEDm8bXsytl8ZEIGy2yffhHHd6ztB6RP43KXMC+jWCXuZFqOJurty2A8eFw==` |
| prosemirror-view | 1.45.0 | MIT | `sha512-QjM9xIIls7k/76hKTsXowdUw+YiJLWhSkcjrDIJw6EQre/8zpF1Ni3iRBRqP56nI0QemZNlAECucdqtmeglQ1A==` |
| orderedmap | 2.1.1 | MIT | `sha512-TvAWxi0nDe1j/rtMcWcIj94+Ffe6n7zhow33h40SKxmsmozs6dz/e+EajymfoFcHd7sxNn8yHM8839uixMOV6g==` |
| rope-sequence | 1.3.4 | MIT | `sha512-UT5EDe2cu2E/6O4igUr5PSFs23nvvukicWHx6GnOPlHAiiYbzNuCRQCuiUdHJQcqKalLKlrYJnjY0ySGsXNQXQ==` |
| w3c-keyname | 2.2.8 | MIT | `sha512-dpojBhNsCNN7T82Tm7k26A6G9ML3NkhDsnw9n/eoxSRlVBB4CEtIQ/KTCLI2Fwf3ataSXRhYFkQi3SlnFwPvPQ==` |

## Com s'ha generat

En una carpeta nova i buida, fora del repositori:

    npm install --ignore-scripts --save-exact prosemirror-commands@1.7.3 prosemirror-history@1.5.3 prosemirror-keymap@1.2.3 prosemirror-model@1.26.0 prosemirror-schema-list@1.6.1 prosemirror-state@1.4.4 prosemirror-view@1.45.0
    npm audit signatures
    python tools/empaqueta_prosemirror.py <aquella carpeta>

`prosemirror.js` són els fitxers `index.cjs` publicats, un darrere l'altre i sense cap canvi;
`prosemirror.css`, el de `prosemirror-view`. No s'editen a mà: una versió nova torna a passar per
aquests passos.

| Fitxer | SHA-256 (amb finals de línia LF) |
|---|---|
| prosemirror.js | `a6a0dfb0e8093a8159a470f73849d72b55ce65a5a8859298531231df483dd892` |
| prosemirror.css | `1234171efd99cd16d1a6754c0f6586d0d8b69573432aff2e671cb6a26c9eaa57` |
