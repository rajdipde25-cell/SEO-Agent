"""GEO / AI Search Readiness audit plugin package.

Importing the plugin module here ensures `PluginRegistry.discover()`
(app.audits.base) registers it even in code paths that only import the
package itself rather than walking submodules explicitly.
"""

from app.audits.geo import geo_ai_search  # noqa: F401
