"""Drop-in audit plugin package.

Custom/third-party checks live here and are discovered automatically by
`PluginRegistry.discover()` (app.audits.base) via `pkgutil.walk_packages`.
Modules are also imported explicitly here so the plugins register even in
code paths that import this package directly rather than walking submodules.
"""

from app.audits.plugins import duplicate_content  # noqa: F401
