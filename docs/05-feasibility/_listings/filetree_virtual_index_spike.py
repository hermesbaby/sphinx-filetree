"""Experimental Sphinx 9 project adapter. Not a production extension."""
from pathlib import Path
from docutils import nodes
from sphinx import addnodes
from sphinx.directives.other import TocTree
from sphinx.project import Project

class IgnoredTocTree(TocTree):
    def run(self):
        return []

class VirtualProject(Project):
    def __init__(self, original, cache):
        super().__init__(original.srcdir, original.source_suffix)
        self.restore(original)
        self.cache = Path(cache)
        self.virtual = {}
        self.children = {}

    def discover(self, exclude_paths=(), include_paths=('**',)):
        super().discover(exclude_paths, include_paths)
        # Spike only: conventional root index, no custom root, orphan or
        # collision policy. Honor ordinary native discovery for real sources.
        authored = set(self.docnames)
        dirs = {p.as_posix() for doc in authored
                for p in Path(doc).parents if p.as_posix() != '.'}
        self.virtual = {}
        suffix = '.rst' if '.rst' in self.source_suffix else '.md'
        for directory in sorted(dirs):
            name = directory + '/index'
            if name in authored:
                continue
            title = Path(directory).name.replace('-', ' ').title()
            path = self.cache / (name + suffix)
            path.parent.mkdir(parents=True, exist_ok=True)
            content = (f'{title}\n{"=" * len(title)}\n' if suffix == '.rst'
                       else f'# {title}\n')
            if not path.exists() or path.read_text(encoding='utf-8') != content:
                path.write_text(content, encoding='utf-8')
            self.virtual[name] = path
            self.docnames.add(name)

        self.children = {}
        for name in sorted(self.docnames):
            if name == 'index':
                continue
            p = Path(name)
            directory = p.parent.parent if p.name == 'index' else p.parent
            parent = (directory / 'index').as_posix()
            self.children.setdefault(parent, []).append(name)
        return self.docnames

    def doc2path(self, docname, absolute):
        if docname in self.virtual:
            path = self.virtual[docname]
            # Sphinx expects its own Path-compatible type, with logical
            # suffix-bearing relative path for HTML source-copy naming.
            return type(self.srcdir)(path if absolute else docname + path.suffix)
        return super().doc2path(docname, absolute)

    def path2doc(self, filename):
        p = Path(filename)
        for doc, path in self.virtual.items():
            if p == path or p == Path(doc + path.suffix):
                return doc
        return super().path2doc(filename)

def install_project(app):
    project = VirtualProject(app.project, app.doctreedir / 'filetree-virtual')
    # Adapter replacement is not an official project-registration API.
    app.project = app.env.project = project
    # Fresh discovery has already happened once; Builder.read discovers again.
    app.env.find_files(app.config, app.builder)

def outdated(app, env, added, changed, removed):
    # Compare virtual/real identity and direct children to re-read unchanged
    # parents and handle authored-index <-> virtual-index transitions.
    plan = {doc: (doc in app.project.virtual,
                  tuple(app.project.children.get(doc, ())))
            for doc in env.found_docs}
    old = getattr(env, 'filetree_spike_plan', {})
    env.filetree_spike_plan = plan
    return [doc for doc, signature in plan.items() if old.get(doc) != signature]

def inject(app, doctree):
    doc = app.env.current_document.docname
    children = app.project.children.get(doc, [])
    if not children:
        return
    virtual = doc in app.project.virtual
    toc = addnodes.toctree(
        parent=doc, entries=[(None, child) for child in children],
        includefiles=list(children), maxdepth=1 if virtual else -1,
        caption=None, glob=False, hidden=not virtual, includehidden=True,
        numbered=999 if doc == 'index' else 0, titlesonly=virtual,
    )
    toc.source = doctree.source
    wrapper = nodes.compound(classes=['toctree-wrapper', 'sphinx-filetree'])
    wrapper += toc
    # Put TOC after existing content in the outer document section, if present.
    sections = [n for n in doctree.children if isinstance(n, nodes.section)]
    target = sections[0] if len(sections) == 1 else doctree
    target += wrapper

def setup(app):
    app.add_directive('toctree', IgnoredTocTree, override=True)
    app.connect('builder-inited', install_project)
    app.connect('env-get-outdated', outdated)
    app.connect('doctree-read', inject, priority=400)
    return {'version': '0.0.1-spike', 'env_version': 1,
            'parallel_read_safe': False, 'parallel_write_safe': False}
