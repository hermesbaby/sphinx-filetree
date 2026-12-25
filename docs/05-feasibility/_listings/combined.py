from filetree_virtual_index_spike import VirtualProject, IgnoredTocTree, outdated, inject
from filetree_underscore_exclusions_spike import ScopedProject

class CombinedProject(VirtualProject, ScopedProject):
    pass

def install(app):
    project = CombinedProject(app.project, app.doctreedir / "filetree-virtual")
    app.project = app.env.project = project
    app.env.find_files(app.config, app.builder)

def setup(app):
    app.add_directive("toctree", IgnoredTocTree, override=True)
    app.connect("builder-inited", install)
    app.connect("env-get-outdated", outdated)
    app.connect("doctree-read", inject, priority=400)
    return {"version": "0.0.1-spike", "env_version": 1,
            "parallel_read_safe": False, "parallel_write_safe": False}
