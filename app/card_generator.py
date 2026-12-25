import io
import requests
from PIL import Image, ImageOps
from app.tiers import tier_permissions

THEMES = {
    "dark": {"bg": "#0d1117", "border": "#30363d", "title": "#58a6ff",
             "ascii": "#7ee787", "label": "#f0883e", "text": "#c9d1d9", "accent": "#a371f7"},
    "tokyo": {"bg": "#1a1b26", "border": "#414868", "title": "#7aa2f7",
              "ascii": "#9ece6a", "label": "#e0af68", "text": "#c0caf5", "accent": "#bb9af7"},
    "matrix": {"bg": "#000000", "border": "#00ff00", "title": "#00ff41",
               "ascii": "#00ff41", "label": "#00ff00", "text": "#00ff41", "accent": "#008f11"},
    "light": {"bg": "#ffffff", "border": "#d0d7de", "title": "#0969da",
              "ascii": "#1a7f37", "label": "#bc4c00", "text": "#24292f", "accent": "#8250df"},
    "glass": {
        "bg": "#060a17",
        "border": "#1e315a",
        "title": "#c8d6f5",
        "ascii": "#7cc4ff",
        "label": "#6f8bb8",
        "text": "#e8eefc",
        "accent": "#5b7fff",
    },
}
FREE_THEMES = {"dark", "light", "glass"}

def fetch_github_data(username: str, token: str = None):
    headers = {"User-Agent": username, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    user_res = requests.get(f"https://api.github.com/users/{username}", headers=headers, timeout=15)
    if user_res.status_code != 200:
        return None, []

    repos_res = requests.get(
        f"https://api.github.com/users/{username}/repos?per_page=100",
        headers=headers, timeout=15,
    )
    repos = repos_res.json() if repos_res.status_code == 200 and isinstance(repos_res.json(), list) else []
    return user_res.json(), repos

def image_to_ascii(username: str, crop_mode: str = "face", width: int = 46):
    try:
        img_bytes = requests.get(f"https://github.com/{username}.png?size=640", timeout=15).content
        img = Image.open(io.BytesIO(img_bytes)).convert("L")
    except Exception:
        return []

    w, h = img.size
    if crop_mode == "face":
        img = img.crop((int(w * 0.25), int(h * 0.05), int(w * 0.75), int(h * 0.55)))
    elif crop_mode == "center":
        img = img.crop((int(w * 0.15), int(h * 0.10), int(w * 0.85), int(h * 0.90)))

    img = ImageOps.autocontrast(img)
    aspect = img.height / img.width * 0.48
    height = max(1, int(width * aspect))
    img = img.resize((width, height))

    chars = " .:-=+*#%@"
    pixels = list(img.getdata())
    lines = []
    for y in range(height):
        row = pixels[y * width:(y + 1) * width]
        lines.append("".join(chars[p * (len(chars) - 1) // 255] for p in row))
    return lines

def _esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def generate_svg(username: str, theme_name="dark", ascii_mode=True, crop="face",
                 tagline="", is_pro=False, token=None, tier=None):
    user, repos = fetch_github_data(username, token)
    if not user:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="80">'
            '<rect width="100%" height="100%" fill="#0d1117"/>'
            f'<text x="20" y="45" fill="#f85149" font-family="monospace">'
            f'User "{_esc(username)}" not found</text></svg>'
        )

    effective_tier = tier or ("pro700" if is_pro else "free")
    perms = tier_permissions(effective_tier)
    if theme_name not in perms["themes"]:
        theme_name = "dark"
    theme = THEMES.get(theme_name, THEMES["dark"])
    show_watermark = perms["watermark"] and not is_pro

    stars = 0
    langs = {}
    for r in repos:
        if not isinstance(r, dict) or r.get("fork"):
            continue
        stars += r.get("stargazers_count", 0) or 0
        lang = r.get("language")
        if lang:
            langs[lang] = langs.get(lang, 0) + 1
    top_langs = ", ".join([k for k, _ in sorted(langs.items(), key=lambda x: -x[1])[:4]]) or "Python"

    ascii_lines = image_to_ascii(username, crop) if ascii_mode else []
    effective_tagline = tagline if perms["tagline"] else ""
    bio = (effective_tagline or user.get("bio") or "Developer").splitlines()[0][:52]

    stats_lines = [
        ("", f"{username}@github", "title"),
        ("", "-" * 28, "border"),
        ("Name:", user.get("name") or username, "text"),
        ("Role:", bio, "text"),
        ("Location:", user.get("location") or "Earth", "text"),
        ("Repos:", str(user.get("public_repos", 0)), "text"),
        ("Stars:", str(stars), "text"),
        ("Followers:", str(user.get("followers", 0)), "text"),
        ("Languages:", top_langs, "text"),
        ("Focus:", "DevOps • Python • Linux • Cloud", "text"),
    ]

    line_count = max(len(ascii_lines), len(stats_lines))
    line_h = 18
    footer_h = 26 if show_watermark else 0
    svg_h = line_count * line_h + 60 + footer_h
    svg_w = 920 if ascii_mode else 560
    right_x = 450 if ascii_mode else 30

    defs = (
        '<defs>'
        '<radialGradient id="glowTL" cx="0%" cy="0%" r="55%">'
        '<stop offset="0%" stop-color="#22d3ee" stop-opacity="0.45"/>'
        '<stop offset="100%" stop-color="#22d3ee" stop-opacity="0"/>'
        '</radialGradient>'
        '<radialGradient id="glowBR" cx="100%" cy="100%" r="55%">'
        '<stop offset="0%" stop-color="#4169e1" stop-opacity="0.45"/>'
        '<stop offset="100%" stop-color="#4169e1" stop-opacity="0"/>'
        '</radialGradient>'
        '</defs>'
    ) if theme_name == "glass" else ""

    glow_rects = (
        '<rect width="100%" height="100%" rx="12" fill="url(#glowTL)"/>'
        '<rect width="100%" height="100%" rx="12" fill="url(#glowBR)"/>'
    ) if theme_name == "glass" else ""

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        defs,
        f'<rect width="100%" height="100%" rx="12" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1.5"/>',
        glow_rects,
        '<style>text{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13.5px;white-space:pre;}</style>',
    ]

    for i, line in enumerate(ascii_lines):
        y = 55 + i * line_h
        parts.append(f'<text x="24" y="{y}" fill="{theme["ascii"]}">{_esc(line)}</text>')

    for i, (label, val, style) in enumerate(stats_lines):
        y = 55 + i * line_h
        if style == "title":
            parts.append(f'<text x="{right_x}" y="{y}" fill="{theme["title"]}" font-weight="bold">{_esc(val)}</text>')
        elif style == "border":
            parts.append(f'<text x="{right_x}" y="{y}" fill="{theme["border"]}">{_esc(val)}</text>')
        else:
            parts.append(f'<text x="{right_x}" y="{y}" fill="{theme["label"]}">{_esc(label)}</text>')
            parts.append(f'<text x="{right_x + 95}" y="{y}" fill="{theme["text"]}"> {_esc(val)}</text>')

    if show_watermark:
        fy = svg_h - 12
        parts.append(
            f'<text x="{svg_w - 230}" y="{fy}" fill="{theme["accent"]}" font-size="11">'
            'Nova Dev Card Free — upgrade at /checkout.html</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)
