# Plugin SDK Guide

This document describes how to implement new audit rules and register them as plugin extensions in the platform.

---

## 🔌 Plugin Contract

All audit plugins must implement the baseline interface. They receive crawled HTML and resource payloads and return issue findings.

```python
from __future__ import annotations
import abc
from typing import List, Dict, Any

class AuditPlugin(abc.ABC):
    @property
    @abc.abstractmethod
    def plugin_id(self) -> str:
        """Unique ID of this audit plugin."""
        pass

    @property
    @abc.abstractmethod
    def category(self) -> str:
        """Audit category: 'seo', 'accessibility', 'performance', 'security'."""
        pass

    @abc.abstractmethod
    async def run(self, page_data: Dict[str, Any], config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Run audit logic against page crawled data.
        
        Args:
            page_data: Dict containing 'url', 'status_code', 'html_content', 'headers', etc.
            config: Audit rule thresholds.
            
        Returns:
            List of generated issue dictionaries.
        """
        pass
```

---

## 📦 Starter Template

Here is a starter template for a custom plugin evaluating metadata structures:

```python
from app.audits.base import AuditPlugin

class MetadataTitlePlugin(AuditPlugin):
    @property
    def plugin_id(self) -> str:
        return "metadata-title-rule"

    @property
    def category(self) -> str:
        return "seo"

    async def run(self, page_data: dict, config: dict) -> list[dict]:
        issues = []
        html = page_data.get("html_content", "")
        
        # Simple evaluation logic
        if "<title>" not in html or "</title>" not in html:
            issues.append({
                "rule_id": self.plugin_id,
                "category": self.category,
                "title": "Missing Title Tag",
                "description": "Page is missing a title tag inside the header block.",
                "severity": "critical",
                "affected_urls": [page_data.get("url")],
                "seo_impact": "Severe. Title tags govern main search snippet headings.",
                "business_impact": "Direct decrease in click-through rates (CTR)."
            })
            
        return issues
```
