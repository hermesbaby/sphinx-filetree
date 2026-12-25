"""Experimental comparison of global vs discovery-only underscore exclusions."""
from sphinx.project import Project

UNDERSCORE_PATTERNS = ("_*", "**/_*")

def global_exclusions(app, config):
    """Candidate A: modify a native global configuration value."""
    config.exclude_patterns = list(config.exclude_patterns)
    config.exclude_patterns.extend(UNDERSCORE_PATTERNS)

class ScopedProject(Project):
    """Candidate B: contribute patterns only to source discovery."""

    def discover(self, exclude_paths=(), include_paths=("**",)):
        return super().discover(
            (*exclude_paths, *UNDERSCORE_PATTERNS), include_paths
        )

def install_scoped_project(app):
    # This is the same integration boundary exercised in the virtual-index
    # spike, not a public Sphinx project-registration API.
    project = ScopedProject(app.project.srcdir, app.project.source_suffix)
    project.restore(app.project)
    app.project = app.env.project = project
    app.env.find_files(app.config, app.builder)

def setup(app):
    app.add_config_value("underscore_spike_mode", "global", "env", types=[str])
    def configure(app, config):
        if config.underscore_spike_mode == "global":
            global_exclusions(app, config)
        elif config.underscore_spike_mode != "scoped":
            raise ValueError("use global or scoped")
    def init(app):
        if app.config.underscore_spike_mode == "scoped":
            install_scoped_project(app)
    app.connect("config-inited", configure)
    app.connect("builder-inited", init)
    return {"version": "0.0.1-spike", "env_version": 1,
            "parallel_read_safe": False, "parallel_write_safe": False}
