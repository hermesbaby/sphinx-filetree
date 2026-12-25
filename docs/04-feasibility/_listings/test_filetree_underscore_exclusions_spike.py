"""Reproduce the two candidate implementations against real Sphinx builders."""
from pathlib import Path
import struct
import zlib
import hashlib
import pickle
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
WORK = Path(tempfile.mkdtemp(prefix="underscore-spike-"))
SRC = WORK / "source"
SRC.mkdir()

def put(name, value):
    path = SRC / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, bytes):
        path.write_bytes(value)
    else:
        path.write_text(value, encoding="utf-8")

def snapshot():
    return {p.relative_to(SRC).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in SRC.rglob("*") if p.is_file()}

def build(mode, builder="html", fresh=False):
    before = snapshot()
    out = WORK / f"{mode}-{builder}"
    cache = WORK / f"{mode}-{builder}-cache"
    cmd = [sys.executable, "-m", "sphinx", "-W", "-b", builder,
           "-d", str(cache), "-D", f"underscore_spike_mode={mode}"]
    if fresh:
        cmd.append("-E")
    cmd.extend([str(SRC), str(out)])
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(f"--- {mode} / {builder} / fresh={fresh} ---", flush=True)
    print(proc.stdout, proc.stderr, flush=True)
    assert proc.returncode == 0, f"Sphinx failed: {proc.returncode}"
    assert snapshot() == before, "Authored sources were modified"
    sys.path.insert(0, str(HERE))
    with (cache / "environment.pickle").open("rb") as f:
        env = pickle.load(f)
    return out, env, proc.stdout

put("conf.py", f"""import sys
sys.path.insert(0, {str(HERE)!r})
extensions = ['myst_parser', 'filetree_underscore_exclusions_spike']
project = 'Underscore Exclusions Spike'
version = '0.1'
source_suffix = {{'.md': 'markdown', '.rst': 'restructuredtext'}}
exclude_patterns = ['manual-exclusion.md']
include_patterns = ['*.md', '*.rst', '**/*.md', '**/*.rst']
html_theme = 'alabaster'
html_static_path = ['_static']
html_extra_path = ['_extra']
templates_path = ['_templates']
html_css_files = ['_theme.css']
""")
put("index.md", """# Root

```{toctree}
:maxdepth: 2

public_name
nested/index
a_b/normal
```

```{include} _parts/shared.md
```

```{figure} _figures/pixel.png
FIGURE_MARKER
```

```{image} _figures/_image.png
:alt: IMAGE_MARKER
```

```{literalinclude} _code/_snippet.py
:language: python
```

{download}`Download auxiliary resource <_downloads/_resource.txt>`
""")
put("public_name.md", "# Public Name\n\nPUBLIC_NAME_MARKER\n")
put("nested/index.rst", """Nested
======

.. include:: _fragment.rst

.. toctree::

   ordinary
""")
put("nested/ordinary.md", "# Ordinary\n\nNESTED_ORDINARY_MARKER\n")
put("a_b/normal.md", "# Normal\n\nUNDERSCORE_IN_MIDDLE_MARKER\n")
put("_notes.md", "# Private notes\n\nROOT_AUX_MARKER\n")
put("nested/_notes.md", "# Nested notes\n\nNESTED_AUX_MARKER\n")
put("_parts/shared.md", "SHARED_INCLUDE_MARKER\n")
put("_parts/deeper/ordinary.md", "# Auxiliary descendant\n\nAUX_DESCENDANT_MARKER\n")
put("nested/_parts/public.md", "# Nested auxiliary descendant\n\nNESTED_AUX_DESCENDANT_MARKER\n")
put("nested/_fragment.rst", "RST_INCLUDE_MARKER\n")
put("manual-exclusion.md", "# Explicitly excluded\n\nEXCLUDED_BY_USER\n")
put("_code/_snippet.py", "print('LITERAL_INCLUDE_MARKER')\n")
put("_downloads/_resource.txt", "DOWNLOAD_MARKER\n")
# Construct a valid 16x16 RGB PNG test fixture with the standard library.
def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
pixel = (b"\x89PNG\r\n\x1a\n"
         + chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0))
         + chunk(b"IDAT", zlib.compress((b"\x00" + b"\x00\x80\xff" * 16) * 16))
         + chunk(b"IEND", b""))
put("_figures/pixel.png", pixel)
put("_figures/_image.png", pixel)
put("_static/normal.css", "/* NORMAL_CSS */\n")
put("_static/_theme.css", "/* UNDERSCORE_CSS */\n")
put("_static/deep/_nested.css", "/* NESTED_UNDERSCORE_CSS */\n")
put("_static/_assets/normal.js", "// UNDERSCORE_STATIC_DIR\n")
put("_extra/robots.txt", "User-agent: *\n")
put("_extra/_config.json", '{"marker":"UNDERSCORE_EXTRA"}\n')
put("_extra/deep/_config.json", '{"marker":"NESTED_UNDERSCORE_EXTRA"}\n')
put("_extra/_assets/normal.txt", "UNDERSCORE_EXTRA_DIR\n")
put("_templates/layout.html", """{% extends "!layout.html" %}
{% block extrahead %}{{ super() }}{% include "_marker.html" %}{% endblock %}
""")
put("_templates/_marker.html", "<!-- UNDERSCORE_TEMPLATE_MARKER -->\n")

expected = {"index", "public_name", "nested/index", "nested/ordinary", "a_b/normal"}
asset_paths = [
    "_static/_theme.css", "_static/deep/_nested.css", "_static/_assets/normal.js",
    "_config.json", "deep/_config.json", "_assets/normal.txt",
]

for mode in ("global", "scoped"):
    out, env, log = build(mode, fresh=True)
    assert env.found_docs == expected, env.found_docs
    assert "manual-exclusion.md" in env.config.exclude_patterns
    assert ("_*" in env.config.exclude_patterns) == (mode == "global")
    assert set(env.toctree_includes["index"]) == {"public_name", "nested/index", "a_b/normal"}
    html = (out / "index.html").read_text(encoding="utf-8")
    nested = (out / "nested/index.html").read_text(encoding="utf-8")
    for marker in ["SHARED_INCLUDE_MARKER", "FIGURE_MARKER", "IMAGE_MARKER",
                   "LITERAL_INCLUDE_MARKER", "UNDERSCORE_TEMPLATE_MARKER"]:
        assert marker in html, (mode, marker)
    assert "RST_INCLUDE_MARKER" in nested
    assert (out / "_images/pixel.png").exists()
    assert (out / "_images/_image.png").exists()
    assert any(p.read_text() == "DOWNLOAD_MARKER\n"
               for p in (out / "_downloads").rglob("_resource.txt"))
    assert (out / "_static/normal.css").exists()
    assert (out / "robots.txt").exists()
    assert "_theme.css" in html  # configured CSS link still exists in both modes
    assets = [p for p in asset_paths if (out / p).is_file()]
    # The experiment deliberately expects the undesirable behavior in A.
    if mode == "global":
        assert assets == [], assets
    else:
        assert assets == asset_paths, assets
    print(f"PASS {mode}: source discovery, user exclusions, include_patterns, explicit resources, template")
    print(f"OBSERVED {mode}: underscore static/extra assets copied {len(assets)}/{len(asset_paths)}")
    out, env, log = build(mode)
    assert "0 added, 0 changed, 0 removed" in log
    print(f"PASS {mode}: no-op incremental build")

# Modify an excluded resource to confirm Sphinx still tracks dependencies.
put("_parts/shared.md", "UPDATED_SHARED_INCLUDE_MARKER\n")
put("nested/_fragment.rst", "UPDATED_RST_INCLUDE_MARKER\n")
put("nested/_new.md", "# New auxiliary document\n")
put("nested/_newdir/ordinary.md", "# New auxiliary descendant\n")
for mode in ("global", "scoped"):
    out, env, log = build(mode)
    assert env.found_docs == expected
    assert "UPDATED_SHARED_INCLUDE_MARKER" in (out / "index.html").read_text()
    assert "UPDATED_RST_INCLUDE_MARKER" in (out / "nested/index.html").read_text()
    assert "0 added" in log
    print(f"PASS {mode}: edit excluded dependency; new auxiliary files remain unpublished")

# Verify actual LaTeX source generated with scoped exclusions.
out, env, log = build("scoped", "latex", fresh=True)
tex = next(out.glob("*.tex")).read_text()
for marker in ["UPDATED_SHARED_INCLUDE_MARKER", "UPDATED_RST_INCLUDE_MARKER", "FIGURE_MARKER"]:
    # LaTeX escapes underscores, so compare normalized text.
    assert marker in tex.replace(r"\_", "_"), marker
assert "AUX_DESCENDANT_MARKER" not in tex.replace(r"\_", "_")
assert env.found_docs == expected
print("PASS scoped: LaTeX output includes auxiliary content, not standalone files")
if "--pdf" in sys.argv:
    texfile = next(out.glob("*.tex"))
    subprocess.run(["latexmk", "-g", "-pdf", "-interaction=nonstopmode",
                    "-halt-on-error", texfile.name], cwd=out, check=True)
    pdf = texfile.with_suffix(".pdf")
    assert pdf.is_file() and pdf.stat().st_size > 0
    if shutil.which("pdftotext"):
        extracted = subprocess.check_output(["pdftotext", str(pdf), "-"], text=True)
        for marker in ["UPDATED_SHARED_INCLUDE_MARKER", "UPDATED_RST_INCLUDE_MARKER", "FIGURE_MARKER"]:
            assert marker in extracted, marker
    print("PASS scoped: actual PDF compilation and content verification")
print("ALL CHECKS PASSED:", WORK)
