"""
Helper: load a web_search MCP response (copied JSON from the conversation) and save it
to data/raw_searches/<query_slug>.json for later parsing.
"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).parent / "data" / "raw_searches"


def slug(s: str) -> str:
    return "".join(c.lower() if c.isalnum() else "_" for c in s)[:80]


def main():
    if len(sys.argv) < 3:
        print("Usage: save_search.py <query_text> <json_path_with_response>")
        print("  query_text: the actual web_search query string (used for filename)")
        print("  json_path_with_response: path to a file containing the raw JSON response")
        sys.exit(1)
    query = sys.argv[1]
    src = Path(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{slug(query)}.json"
    target.write_text(src.read_text())
    print(f"Saved to {target}")


if __name__ == "__main__":
    main()