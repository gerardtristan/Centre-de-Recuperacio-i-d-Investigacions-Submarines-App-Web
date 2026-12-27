"""ProseMirror servit des del VPS, sense CDN (decisions 046 i 134, ENC-159): els fitxers són els que
diu el README de la carpeta, amb la llicència i les versions."""

import hashlib
import re
from pathlib import Path

from django.contrib.staticfiles import finders


def test_prosemirror_is_in_the_static_files_as_generated():
    folder = Path(finders.find("vendor/prosemirror/README.md")).parent
    readme = (folder / "README.md").read_text(encoding="utf-8")
    for name in ("prosemirror.js", "prosemirror.css"):
        content = (folder / name).read_text(encoding="utf-8")  # sempre amb LF
        assert hashlib.sha256(content.encode()).hexdigest() in readme
    header = (folder / "prosemirror.js").read_text(encoding="utf-8").splitlines()[0]
    packages = re.findall(r"^\| ([\w-]+) \| ([\d.]+) \| MIT \| `sha512-", readme, re.MULTILINE)
    assert len(packages) == 11 and all(f"{name} {version}" in header for name, version in packages)
    assert "Permission is hereby granted" in (folder / "LICENSE").read_text(encoding="utf-8")
