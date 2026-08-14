import json
import os
import re

transcript_path = r"C:\Users\rajdi\.gemini\antigravity\brain\dfc4e329-ad93-47f1-ab16-2ad7c9159db8\.system_generated\logs\transcript_full.jsonl"

file_contents = {}

with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        try:
            entry = json.loads(line)
            content = entry.get("content", "")
            if "File Path:" in content and "Total Lines:" in content:
                # Extract file path
                match = re.search(r"File Path: `file:///(.*?)`", content)
                if match:
                    path = match.group(1).replace("%20", " ")
                    # Windows paths might use / or \
                    path = path.replace("/", "\\")
                    
                    # Extract content lines (after 'The following code has been modified...')
                    if "The following code has been modified to include a line number" in content:
                        lines_part = content.split("The following code has been modified to include a line number before every line, in the format: <line_number>: <original_line>. Please note that any changes targeting the original code should remove the line number, colon, and leading space.")[1]
                        
                        # Remove trailing messages
                        if "The above content shows the entire, complete file contents" in lines_part:
                            lines_part = lines_part.split("The above content shows the entire, complete file contents")[0]
                        elif "The above content does NOT show the entire file contents" in lines_part:
                            lines_part = lines_part.split("The above content does NOT show the entire file contents")[0]
                            
                        lines = lines_part.strip().split("\n")
                        cleaned_lines = []
                        for l in lines:
                            # Remove line number prefix "1: "
                            m = re.match(r"^\d+:\s(.*)", l)
                            if m:
                                cleaned_lines.append(m.group(1))
                            else:
                                cleaned_lines.append(l) # fallback
                                
                        if path not in file_contents:
                            file_contents[path] = []
                        file_contents[path].append("\n".join(cleaned_lines))
        except Exception as e:
            pass

print("Recovered pieces for:")
for k in file_contents.keys():
    print(k)

# Save recovered contents to a recovery folder
os.makedirs("recovery", exist_ok=True)
for path, chunks in file_contents.items():
    basename = os.path.basename(path)
    # Write the FIRST chunk because it's usually the original view before edits
    with open(os.path.join("recovery", basename + ".txt"), "w", encoding='utf-8') as f:
        f.write(chunks[0])
