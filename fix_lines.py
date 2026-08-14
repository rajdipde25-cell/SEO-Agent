import os
import re

files_to_fix = [
    "frontend/src/App.tsx",
    "frontend/src/index.css",
    "frontend/index.html",
    "frontend/src/components/Sidebar.tsx",
    "frontend/src/pages/Dashboard.tsx",
    "frontend/src/pages/ScanDetail.tsx",
    "frontend/src/pages/Billing.tsx",
    "frontend/tailwind.config.js",
    "frontend/src/pages/CompetitorComparison.tsx",
    "frontend/src/pages/Integrations.tsx"
]

for filepath in files_to_fix:
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            for l in lines:
                l = l.rstrip('\n')
                m = re.match(r"^\d+:\s?(.*)", l)
                if m:
                    f.write(m.group(1) + "\n")
                else:
                    # If it's a completely empty line that was just a number like "230:"
                    m2 = re.match(r"^\d+:$", l.strip())
                    if m2:
                        f.write("\n")
                    else:
                        f.write(l + "\n")

print("Fixed formatting in recovered files.")
