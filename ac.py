"""Tiny CLI for Archicad's JSON API. Archicad must be running.

Usage:
  python ac.py API.GetProductInfo
  python ac.py API.GetElementsByType "{\"elementType\": \"Window\"}"
"""
import json
import sys
import urllib.error
import urllib.request

# shortcut: fixed default port; a second running Archicad takes the next free one (up to 19744), add a scan if you run two
URL = "http://127.0.0.1:19723"


def call(command, params=None):
    body = {"command": command}
    if params is not None:
        body["parameters"] = params
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    params = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
    try:
        res = call(sys.argv[1], params)
    except urllib.error.URLError as e:
        sys.exit(f"Cannot reach Archicad at {URL} ({e.reason}). Is Archicad open?")
    print(json.dumps(res, indent=2))
    sys.exit(0 if res.get("succeeded") else 1)
