"""Munta `static/vendor/prosemirror/` amb els paquets del registre oficial d'npm (ENC-159, decisió
134). Sense empaquetador: posa un darrere l'altre els `index.cjs` publicats, tal com són, amb un
`require` mínim. Com es baixen els paquets i les seves sumes: el README d'aquella carpeta.

Ús: python tools/empaqueta_prosemirror.py <carpeta amb node_modules i package-lock.json>
"""

import json
import sys
from pathlib import Path

DEST = Path(__file__).resolve().parent.parent / "static" / "vendor" / "prosemirror"
# En l'ordre en què es necessiten: cada paquet només demana els d'abans.
PACKAGES = (
    "orderedmap", "rope-sequence", "w3c-keyname", "prosemirror-model", "prosemirror-transform",
    "prosemirror-state", "prosemirror-view", "prosemirror-keymap", "prosemirror-history",
    "prosemirror-commands", "prosemirror-schema-list",
)  # fmt: skip


def main(source: Path) -> None:
    modules = source / "node_modules"
    lock = json.loads((source / "package-lock.json").read_text(encoding="utf-8"))["packages"]
    if sorted(k.removeprefix("node_modules/") for k in lock if k) != sorted(PACKAGES):
        sys.exit("Els paquets baixats no són exactament els de la llista.")
    names = ", ".join(f"{p} {lock[f'node_modules/{p}']['version']}" for p in PACKAGES)
    code = [f"/*! ProseMirror - MIT | {names} | tools/empaqueta_prosemirror.py */",
            "(function () {", "var loaded = {};",
            "function require(name) { return loaded[name]; }"]  # fmt: skip
    licenses: dict[str, list[str]] = {}
    for name in PACKAGES:
        main_file = json.loads((modules / name / "package.json").read_text(encoding="utf-8"))[
            "main"
        ]
        body = (modules / name / main_file).read_text(encoding="utf-8")
        code += [f"(function (module) {{ var exports = module.exports; // {name}", body.rstrip(),
                 f'loaded["{name}"] = module.exports; }})({{ exports: {{}} }});']  # fmt: skip
        text = (modules / name / "LICENSE").read_text(encoding="utf-8").strip()
        licenses.setdefault(text, []).append(name)
    code.append("window.ProseMirror = Object.assign({}, ...Object.values(loaded));")
    code.append("})();")
    DEST.mkdir(parents=True, exist_ok=True)
    css = (modules / "prosemirror-view/style/prosemirror.css").read_text(encoding="utf-8")
    texts = [f"{', '.join(p)}\n\n{text}\n" for text, p in licenses.items()]
    for file, content in (("prosemirror.js", "\n".join(code) + "\n"), ("prosemirror.css", css),
                          ("LICENSE", "\n\n".join(texts))):  # fmt: skip
        (DEST / file).write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
