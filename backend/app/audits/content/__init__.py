"""Content Quality audit plugin package.

Importing the plugin module here ensures `PluginRegistry.discover()`
(app.audits.base) registers it even in code paths that only import the
package itself rather than walking submodules explicitly.
"""

from app.audits.content import content_quality  # noqa: F401
