# Technical feasibility

**DR;TL:** Both high-risk hypotheses were demonstrated with actual native Sphinx builds. Use a single cache-backed Project adapter that filters underscore-prefixed source paths during discovery only.

| Experiment | Conclusion |
| --- | --- |
| [Virtual index](01-virtual-index.md) | PASS: a stable logical directory/index backed by a generated cache file is a native document; HTML, LaTeX/PDF, EPUB and incremental transitions demonstrated. |
| [Underscore exclusions](02-underscore-exclusions.md) | PASS for discovery-only exclusion. Reject global exclusion-pattern mutation: 0/6 affected HTML assets copied versus 6/6 in discovery-scoped variant. Actual PDF and clean combined HTML build passed. |

The exact Python files and fixture are in `_listings/`; the compiled PDF evidence is in `_attachments/`. Experiments are not the implementation. They use Linux, Sphinx 9.1.1 and MyST 5.2.1; combined incremental, parallel, other versions and Windows remain unverified.

Reproduce the individual runners from `_listings/` in an isolated Python environment. For the combined check, copy the preserved fixture to a temporary directory, replace its original conf.py absolute import paths with the absolute path to `_listings/`, and run `python -m sphinx -W -b html -d <cache> <source> <output>`. The original log is preserved; this relocation guidance is not an additional executed test.
