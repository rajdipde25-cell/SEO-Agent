from app.audits.base import PluginRegistry, ScanContext
from app.core.enums import TechStack

PluginRegistry.discover()

_intro = ("In this comprehensive and exhaustive guide we will explore in tremendous "
          "detail every conceivable aspect of widgets across many industries and "
          "contexts and use cases and scenarios that you might possibly encounter. ")
_body = "Widgets are useful. " * 300

pages = [
    {
        "url": "http://example.com/thin", "final_url": "http://example.com/thin",
        "status_code": 200, "title": "Thin Page", "meta_description": "desc",
        "canonical": "", "word_count": 40, "text_content": "This is a very short page. " * 6,
        "headings": [{"level": 1, "text": "Thin Page"}], "structured_data": [],
        "external_links": [], "internal_links": [],
    },
    {
        "url": "https://example.com/guide", "final_url": "https://example.com/guide",
        "status_code": 200, "title": "Complete Guide to Widgets", "meta_description": "A guide",
        "canonical": "https://example.com/guide", "word_count": 600,
        "text_content": _intro + _body,
        "headings": [{"level": 1, "text": "Complete Guide to Widgets"}],
        "structured_data": [{"syntax": "json-ld", "@type": "WebPage", "name": "Totally Different Name",
                             "datePublished": "2019-01-01"}],
        "external_links": [], "internal_links": [],
    },
    {
        "url": "https://example.com/guide?utm=abc", "final_url": "https://example.com/guide?utm=abc",
        "status_code": 200, "title": "Complete Guide to Widgets", "meta_description": "A guide",
        "canonical": "", "word_count": 600, "text_content": _intro + _body,
        "headings": [{"level": 1, "text": "Complete Guide to Widgets"}], "structured_data": [],
        "external_links": [], "internal_links": [],
    },
]

ctx = ScanContext(website_id="w1", root_url="https://example.com", tech_stack=TechStack.STATIC_HTML,
                  tech_stack_signals=[], pages=pages)

VALID_KEYS = {"nextjs", "react", "wordpress", "shopify", "webflow", "vue_nuxt",
              "angular", "static_html", "manual"}

for pid in ["content_quality", "eeat", "geo_ai_search", "duplicate_content"]:
    plugin = PluginRegistry.get(pid)()
    issues = plugin.run(ctx)
    print(f"\n=== {pid}: {len(issues)} issue(s) ===")
    for iss in issues:
        assert iss.evidence, f"{iss.rule_id} no evidence"
        assert 0 <= iss.confidence_score <= 1
        assert set(iss.tech_stack_guidance) <= VALID_KEYS, f"{iss.rule_id} bad keys"
        assert "manual" in iss.tech_stack_guidance, f"{iss.rule_id} missing manual"
        assert iss.affected_urls, f"{iss.rule_id} no affected_urls"
        if iss.confidence_score < 0.7:
            d = iss.description.lower()
            assert "heuristic" in d or "proxy" in d, f"{iss.rule_id} low conf w/o heuristic wording"
        print(f"  [{iss.severity.value:8}] {iss.rule_id} conf={iss.confidence_score} urls={len(iss.affected_urls)}")

# Empty-context / missing-field graceful-skip test
empty_ctx = ScanContext(website_id="w", root_url="https://x.com", tech_stack=TechStack.UNKNOWN,
                        tech_stack_signals=[], pages=[])
for pid in ["content_quality", "eeat", "geo_ai_search", "duplicate_content"]:
    assert PluginRegistry.get(pid)().run(empty_ctx) == [], f"{pid} not empty on empty ctx"

# Pages with missing fields entirely
sparse_ctx = ScanContext(website_id="w", root_url="https://x.com", tech_stack=TechStack.UNKNOWN,
                         tech_stack_signals=[], pages=[{"url": "https://x.com/", "status_code": 200}])
for pid in ["content_quality", "eeat", "geo_ai_search", "duplicate_content"]:
    PluginRegistry.get(pid)().run(sparse_ctx)  # must not raise

print("\nALL ASSERTIONS PASSED")
