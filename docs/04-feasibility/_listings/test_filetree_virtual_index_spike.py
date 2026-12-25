"""Reproducible feasibility checks. Run with Python and Sphinx/MyST installed."""
from pathlib import Path
import hashlib
import pickle
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
WORK = Path(tempfile.mkdtemp(prefix='filetree-spike-'))
SRC = WORK / 'source'
SRC.mkdir()
BUILD = WORK / 'build'

def put(name, text):
    p = SRC / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')

def snapshot():
    return {p.relative_to(SRC).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in SRC.rglob('*') if p.is_file()}

def build(builder='html', fresh=False):
    before = snapshot()
    out = BUILD / builder
    cache = BUILD / (builder + '-cache')
    cmd = [sys.executable, '-m', 'sphinx', '-W', '-b', builder, '-d', str(cache)]
    if fresh: cmd += ['-E']
    cmd += [str(SRC), str(out)]
    result = subprocess.run(cmd, text=True, capture_output=True)
    print(f'--- {builder} fresh={fresh} ---')
    print(result.stdout)
    print(result.stderr)
    assert result.returncode == 0, f'Sphinx failed: {result.returncode}'
    assert snapshot() == before, 'Authored source files changed'
    # Sphinx cache includes extension class, so ensure it is importable.
    sys.path.insert(0, str(HERE))
    with (cache/'environment.pickle').open('rb') as f:
        env = pickle.load(f)
    return out, cache, env, result.stdout

put('conf.py', f"""import sys
sys.path.insert(0, {str(HERE)!r})
extensions = ['myst_parser', 'filetree_virtual_index_spike']
project = 'Filetree Spike'
root_doc = 'index'
source_suffix = {{'.md': 'markdown', '.rst': 'restructuredtext'}}
exclude_patterns = []
html_theme = 'alabaster'
epub_author = 'Experiment'
copyright = '2026, Experiment'
version = '0.1'
epub_identifier = 'urn:filetree-spike'
""")
put('index.md', '# Root\n\nSee {doc}`architecture/index`.\n\n```{toctree}\nmissing-document\n```\n')
put('architecture/context.md', '# Context\n\nContext content.\n\n## Detail\n\nDeep detail.\n')
put('architecture/components/hardware.rst', 'Hardware\n========\n\nHardware content.\n')

out, cache, env, log = build(fresh=True)
expected = {'index': ['architecture/index'],
            'architecture/index': ['architecture/components/index', 'architecture/context'],
            'architecture/components/index': ['architecture/components/hardware']}
assert env.toctree_includes == expected, env.toctree_includes
assert env.found_docs == {'index','architecture/index','architecture/context','architecture/components/index','architecture/components/hardware'}
assert env.doc2path('architecture/index').is_file()
assert Path(env.doc2path('architecture/index')).is_relative_to(cache)
assert not (SRC/'architecture/index.rst').exists()
assert 'Architecture' in (out/'architecture/index.html').read_text()
assert 'components/index.html' in (out/'architecture/index.html').read_text()
assert 'context.html' in (out/'architecture/index.html').read_text()
assert 'architecture/index.html' in (out/'index.html').read_text()
assert env.toc_secnumbers['architecture/index'][''] == (1,)
assert (out/'_sources/architecture/index.rst.txt').is_file()
print('PASS clean HTML, nested virtual pages, native TOC, doc references, numbering, source copy, unchanged sources')

out, cache, env, log = build()
assert '0 added, 0 changed, 0 removed' in log, log
print('PASS no-op incremental build')

put('architecture/deployment.md', '# Deployment\n\nDeployment content.\n')
out, cache, env, log = build()
assert 'architecture/deployment' in env.toctree_includes['architecture/index']
assert 'deployment.html' in (out/'architecture/index.html').read_text()
print('PASS add child and update unchanged virtual parent')

put('architecture/index.md', '# Authored Architecture\n\nAuthored landing content.\n')
out, cache, env, log = build()
assert 'Authored Architecture' in (out/'architecture/index.html').read_text()
assert 'architecture/index' not in env.project.virtual
assert Path(env.doc2path('architecture/index')).is_relative_to(SRC)
print('PASS virtual to authored index')

(SRC/'architecture/index.md').unlink()
out, cache, env, log = build()
assert 'architecture/index' in env.project.virtual
assert 'Authored landing content.' not in (out/'architecture/index.html').read_text()
print('PASS authored to virtual index')

shutil.rmtree(SRC/'architecture/components')
out, cache, env, log = build()
assert 'architecture/components/index' not in env.found_docs
assert 'architecture/components/index' not in env.toctree_includes['architecture/index']
assert 'components/index.html' not in (out/'architecture/index.html').read_text()
stale = (out/'architecture/components/index.html').exists()
print(f'PASS remove virtual branch from navigation; stale HTML output: {stale}')

# Recreate branch so consolidated builders test nested virtual indexes.
put('architecture/components/hardware.rst', 'Hardware\n========\n\nHardware content.\n')
out, cache, env, log = build('latex', fresh=True)
tex = next(out.glob('*.tex')).read_text()
for value in ('Architecture', 'Components', 'Hardware content.', 'Context content.', 'Deployment content.'):
    assert value in tex, value
assert tex.index('Hardware content.') < tex.index('Context content.') < tex.index('Deployment content.')
print('PASS LaTeX source with virtual hierarchy and ordered content')

out, cache, env, log = build('epub', fresh=True)
with zipfile.ZipFile(next(out.glob('*.epub'))) as z:
    names = z.namelist()
    assert any(n.endswith('architecture/index.xhtml') for n in names)
    assert any(n.endswith('architecture/components/index.xhtml') for n in names)
print('PASS EPUB nested virtual documents')
# Verify virtual source selection when reStructuredText is not enabled.
(SRC/'architecture/components/hardware.rst').unlink()
put('architecture/components/hardware.md', '# Hardware\n\nHardware content.\n')
config = SRC/'conf.py'
config.write_text(config.read_text().replace(
    "source_suffix = {'.md': 'markdown', '.rst': 'restructuredtext'}",
    "source_suffix = {'.md': 'markdown'}"), encoding='utf-8')
out, cache, env, log = build(fresh=True)
assert Path(env.doc2path('architecture/index')).suffix == '.md'
assert (out/'architecture/index.html').is_file()
assert (out/'_sources/architecture/index.md.txt').is_file()
print('PASS Markdown-only project with generated Markdown indexes')
print('ALL FEASIBILITY CHECKS PASSED:', WORK)
