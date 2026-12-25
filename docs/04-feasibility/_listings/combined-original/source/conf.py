import sys
sys.path.extend(["/mnt/data", "/tmp/underscore-combined"])
extensions = ["myst_parser", "combined"]
project = "Combined Spike"
source_suffix = {".md": "markdown"}
html_static_path = ["_static"]
html_css_files = ["_theme.css"]
