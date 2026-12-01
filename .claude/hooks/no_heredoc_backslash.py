"""PreToolUse hook (Bash): refuses a command whose shell here-document (<<) holds a backslash.

The shell this project's agents use swallows the backslashes of a here-document: "\n" in generated C
became a real line break, "\\" one backslash, and the result did not compile or did something else
(AGENTS.md rule 9; it happened again and again, 2026-11-23). Write the script to a file with the Write
tool and run the file instead. Exit code 2 blocks the call and shows the message to the agent."""
import json
import re
import sys

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)
command = (data.get("tool_input") or {}).get("command") or ""
m = re.search(r"<<-?\s*['\"]?[A-Za-z_][A-Za-z0-9_]*['\"]?", command)
if m and "\\" in command[m.end():]:
    sys.stderr.write(
        "Blocked: this command has a here-document (<<) with a backslash in it. The shell swallows "
        "here-document backslashes (\\n becomes a line break, \\\\ one backslash), so the code that "
        "comes out is wrong (AGENTS.md rule 9). Write the script to a file with the Write tool "
        "(the scratchpad), then run that file.\n")
    sys.exit(2)
sys.exit(0)
