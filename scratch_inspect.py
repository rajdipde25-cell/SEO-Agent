import sqlite3
import json

conn = sqlite3.connect('wip.db')
cur = conn.cursor()
rows = cur.execute('SELECT url, status_code, depth, rendered, link_graph_data FROM pages').fetchall()
print(f"Total pages: {len(rows)}")

# Query database issues for loops
issues = cur.execute('SELECT rule_id, evidence FROM issues WHERE rule_id="technical_seo.redirect_loop"').fetchall()
if issues:
    rule_id, evidence = issues[-1]
    ev_list = json.loads(evidence)
    for ev in ev_list[:5]:
        print("Source URL:", ev.get("source_url"))
        raw_data = ev.get("raw_data") or {}
        print("Raw Data:", raw_data)
else:
    print("No loop issues found")


