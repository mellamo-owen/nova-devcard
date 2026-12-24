import base64
import requests

API = "https://api.github.com"

WORKFLOW_YAML_TEMPLATE = """name: Update Nova Dev Card

on:
  schedule:
    - cron: "0 0 * * *"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update-card:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Fetch latest card
        run: |
          curl -sL "{card_url}" -o devcard.svg

      - name: Commit if changed
        run: |
          git config user.name "devcard-bot"
          git config user.email "bot@devcard.local"
          git add devcard.svg
          git diff --cached --quiet || git commit -m "Update Nova Dev Card SVG"
          git push
"""

README_START = "<!-- NOVA-DEVCARD:START -->"
README_END = "<!-- NOVA-DEVCARD:END -->"

def _headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "NovaDevCard-SaaS",
    }

def ensure_profile_repo(username, token):
    r = requests.get(f"{API}/repos/{username}/{username}", headers=_headers(token), timeout=15)
    if r.status_code == 200:
        return r.json()

    create = requests.post(
        f"{API}/user/repos",
        headers=_headers(token),
        json={
            "name": username,
            "description": "My GitHub profile README",
            "private": False,
            "auto_init": True,
        },
        timeout=15,
    )
    if create.status_code not in (201, 422):
        raise RuntimeError(f"Could not create profile repo: {create.text}")
    return create.json()

def get_file(username, repo, path, token):
    r = requests.get(f"{API}/repos/{username}/{repo}/contents/{path}", headers=_headers(token), timeout=15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    content = base64.b64decode(data["content"]).decode("utf-8")
    return {"sha": data["sha"], "content": content}

def put_file(username, repo, path, content, message, token, sha=None):
    payload = {
        "message": message,
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
    }
    if sha:
        payload["sha"] = sha
    r = requests.put(
        f"{API}/repos/{username}/{repo}/contents/{path}",
        headers=_headers(token),
        json=payload,
        timeout=15,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"GitHub write failed for {path}: {r.text}")
    return r.json()

def inject_readme_block(existing_readme, block):
    if README_START in existing_readme and README_END in existing_readme:
        before = existing_readme.split(README_START)[0]
        after = existing_readme.split(README_END)[1]
        return f"{before}{README_START}\n{block}\n{README_END}{after}"
    return f"{README_START}\n{block}\n{README_END}\n\n{existing_readme}"

def install_devcard(username, token, base_url, theme="dark", crop="face"):
    ensure_profile_repo(username, token)

    readme = get_file(username, username, "README.md", token)
    existing = readme["content"] if readme else f"# {username}\n"
    card_url = f"{base_url}/api/card/{username}?theme={theme}&crop={crop}"

    block = "![My GitHub Card](devcard.svg)"
    new_readme = inject_readme_block(existing, block)

    put_file(
        username, username, "README.md",
        new_readme,
        "Add Nova Dev Card to profile README",
        token,
        sha=readme["sha"] if readme else None,
    )

    workflow_path = ".github/workflows/devcard.yml"
    wf = get_file(username, username, workflow_path, token)
    workflow_content = WORKFLOW_YAML_TEMPLATE.format(card_url=card_url)

    put_file(
        username, username, workflow_path,
        workflow_content,
        "Add Nova Dev Card auto-update workflow",
        token,
        sha=wf["sha"] if wf else None,
    )

    svg = requests.get(card_url, timeout=20).text
    svg_file = get_file(username, username, "devcard.svg", token)
    put_file(
        username, username, "devcard.svg",
        svg,
        "Initial Nova Dev Card SVG",
        token,
        sha=svg_file["sha"] if svg_file else None,
    )

    return {"ok": True}
