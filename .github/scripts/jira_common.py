"""Small Jira Cloud REST helpers shared by the intake and feed scripts.

Env:
  JIRA_SITE       default https://hornesci.atlassian.net
  JIRA_EMAIL      account email for the API token
  JIRA_API_TOKEN  Atlassian API token
  JIRA_PROJECT    default KAN
"""
import base64
import json
import os
import urllib.parse
import urllib.request

SITE = os.environ.get("JIRA_SITE", "https://hornesci.atlassian.net").rstrip("/")
PROJECT = os.environ.get("JIRA_PROJECT", "KAN")


def _auth():
    email, token = os.environ.get("JIRA_EMAIL"), os.environ.get("JIRA_API_TOKEN")
    if not email or not token:
        raise SystemExit("JIRA_EMAIL and JIRA_API_TOKEN must be set")
    return "Basic " + base64.b64encode(f"{email}:{token}".encode()).decode()


def jira(method, path, body=None, params=None):
    url = SITE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": _auth(),
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "hornesci-jira-scripts",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def search(jql, fields, limit=100):
    """Run a JQL search and return issues (enhanced search endpoint, token paging)."""
    out, token = [], None
    while True:
        body = {"jql": jql, "fields": fields, "maxResults": min(limit - len(out), 100)}
        if token:
            body["nextPageToken"] = token
        page = jira("POST", "/rest/api/3/search/jql", body)
        out += page.get("issues", [])
        token = page.get("nextPageToken")
        if not token or len(out) >= limit:
            return out


def adf_text(node):
    """Flatten an Atlassian Document Format node into plain text."""
    if not node:
        return ""
    if isinstance(node, str):
        return node
    if node.get("type") == "text":
        return node.get("text", "")
    parts = [adf_text(c) for c in node.get("content", [])]
    sep = "\n" if node.get("type") in ("doc", "bulletList", "orderedList", "listItem") else ""
    text = sep.join(p for p in parts if p)
    if node.get("type") in ("paragraph", "heading", "codeBlock"):
        text += "\n"
    return text


def adf_doc(lines):
    """Build a simple ADF document: one paragraph per line, lines starting with '- ' become bullets."""
    content, bullets = [], []

    def flush():
        if bullets:
            content.append({"type": "bulletList", "content": [
                {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": b}]}]}
                for b in bullets]})
            bullets.clear()

    for ln in lines:
        if ln.startswith("- "):
            bullets.append(ln[2:])
            continue
        flush()
        if ln.startswith("## "):
            content.append({"type": "heading", "attrs": {"level": 3},
                            "content": [{"type": "text", "text": ln[3:]}]})
        elif ln.strip():
            content.append({"type": "paragraph", "content": [{"type": "text", "text": ln}]})
    flush()
    return {"type": "doc", "version": 1, "content": content}


def browse(key):
    return f"{SITE}/browse/{key}"
