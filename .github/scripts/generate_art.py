#!/usr/bin/env python3
"""Generate Shanto's profile art — GodProfile (MIT, pinned) + live GitHub/WakaTime data.
Stdlib only. Runs inside GitHub Actions; outputs to assets/."""
import os, sys, json, time, pathlib, urllib.request

USERNAME = "shantoopaul"
THEME    = "luxury-glass"
PIN      = "fbc8b8f"
ROOT     = pathlib.Path(__file__).resolve().parent
VENDOR   = ROOT / "_vendor" / "godprofile"
ASSETS   = ROOT.parent.parent / "assets"

NAME     = "SHANTO PAUL"
TAGLINE  = "FULL-STACK DEVELOPER - REACT / NEXT.JS / NODE"
TERMINAL = [
    "$ whoami",
    "shanto paul :: full-stack developer @ dhaka, bd",
    "$ cat stack.txt",
    "typescript | react | next.js | node | express",
    "postgresql | mongodb | prisma | redis | docker",
    "$ ./current_status --now",
    "shipping CourseMaster + grinding Helsinki MOOCs",
    "$ echo 'open to collabs & interesting problems'",
]
STACK = {
    "Frontend": ["React", "Next.js", "TypeScript", "Tailwind", "Redux", "Zod"],
    "Backend":  ["Node.js", "Express", "GraphQL", "Prisma", "Stripe"],
    "Data":     ["PostgreSQL", "MongoDB", "Redis", "Supabase", "Firebase"],
    "DevOps":   ["Docker", "Kubernetes", "Vercel", "Git"],
}
MARQUEE = ["TypeScript","React","Next.js","Node.js","Express","Prisma","PostgreSQL","MongoDB","Redis","Docker","Kubernetes","GraphQL","Tailwind","Supabase","Firebase","Stripe","Redux","Zod","Vercel","Git"]

FILES = ["core/terminal_emulator.py","core/neural_bezier_engine.py","core/icon_marquee.py",
         "core/animated_banner.py","core/github_trophies.py","core/wakatime_metrics.py","resources.py"]

def ensure_vendor():
    base = f"https://raw.githubusercontent.com/Luc0-0/GodProfile/{PIN}/src/godprofile_mcp/"
    (VENDOR / "core").mkdir(parents=True, exist_ok=True)
    (VENDOR / "__init__.py").write_text("")
    (VENDOR / "core" / "__init__.py").write_text("")
    for f in FILES:
        p = VENDOR / f
        if p.exists() and p.stat().st_size > 400: continue
        for attempt in range(5):
            try:
                req = urllib.request.Request(base + f, headers={"User-Agent": "profile-art-bot"})
                src = urllib.request.urlopen(req, timeout=15).read().decode()
                if f == "resources.py":
                    src = src.replace("from .server import mcp", "").replace('@mcp.resource("theme://{name}")', "")
                p.write_text(src)
                break
            except Exception:
                time.sleep(2)
        else:
            raise SystemExit(f"could not fetch {f}")
    nf = VENDOR / "core" / "neural_bezier_engine.py"
    src = nf.read_text()
    src = src.replace(
        "    width, height = 800, 260",
        "    width = 800\n"
        "    max_n = max(len(v) for v in tech_stack.values())\n"
        "    pitch, top = 58, 52\n"
        "    height = top + (max_n - 1) * pitch + 46",
    )
    src = src.replace(
        "        ys = [int(height * (j + 1) / (n + 1)) for j in range(n)]",
        "        ys = [int(top + (max_n - n) * pitch / 2 + j * pitch) for j in range(n)]",
    )
    nf.write_text(src)

def api(url, token):
    headers = {"User-Agent": "profile-art-bot", "Accept": "application/vnd.github+json"}
    if token: headers["Authorization"] = f"Bearer {token}"
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20).read())
    except Exception:
        return {}

def github_stats(token):
    user  = api(f"https://api.github.com/users/{USERNAME}", token)
    repos = api(f"https://api.github.com/users/{USERNAME}/repos?per_page=100", token)
    stars = sum(r.get("stargazers_count", 0) for r in repos) if isinstance(repos, list) else 0
    prs    = api(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr", token).get("total_count", 0)
    issues = api(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:issue", token).get("total_count", 0)
    commits= api(f"https://api.github.com/search/commits?q=author:{USERNAME}", token).get("total_count", 0)
    return {"stars": stars, "commits": commits, "prs": prs, "issues": issues,
            "repos": user.get("public_repos", 0), "followers": user.get("followers", 0)}

def wakatime_chart(token):
    """Read stats with a personal OAuth token (wakatime.com/oauth).
    Plugin API keys are write-only now -> HTTP 403 on stats reads."""
    import urllib.error
    from godprofile.core import wakatime_metrics
    req = urllib.request.Request(
        "https://wakatime.com/api/v1/users/current/stats/last_7_days",
        headers={"Authorization": "Bearer " + token,
                 "User-Agent": "Mozilla/5.0 (profile-art-bot)",
                 "Accept": "application/json"},
    )
    try:
        payload = json.loads(urllib.request.urlopen(req, timeout=20).read())
        langs = {e["name"]: float(e["percent"])
                 for e in (payload.get("data") or {}).get("languages", [])
                 if e.get("percent") is not None}
        if not langs:
            return wakatime_metrics._error_card(THEME, "WakaTime", "no activity logged in the last 7 days")
        return wakatime_metrics.render_wakatime_activity_chart(THEME, langs)
    except urllib.error.HTTPError as e:
        return wakatime_metrics._error_card(THEME, "WakaTime API Error", f"HTTP {e.code}")
    except Exception:
        return wakatime_metrics._error_card(THEME, "WakaTime", "fetch failed - retries next run")

def fetch_avatar():
    """GitHub avatar (auto-syncs when you change your profile pic).
    Optional override: commit a photo as .github/scripts/avatar.png."""
    local = ROOT / "avatar.png"
    if local.exists():
        return local.read_bytes()
    for i in range(3):
        try:
            img = urllib.request.urlopen(urllib.request.Request(
                f"https://github.com/{USERNAME}.png?size=240",
                headers={"User-Agent": "Mozilla/5.0"}), timeout=15).read()
            if img[:8] == b"\x89PNG\r\n\x1a\n" or img[:2] == b"\xff\xd8":
                return img
        except Exception:
            time.sleep(2)
    return None

def banner_with_avatar(svg, img):
    if not img:
        return svg
    import base64
    mime = "image/png" if img[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
    b64 = base64.b64encode(img).decode()
    cx, cy, r = 710, 80, 52
    inject = (
        f'  <defs><clipPath id="avatar-clip"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>\n'
        f'  <g class="subtitle">\n'
        f'    <circle cx="{cx}" cy="{cy}" r="{r+14}" fill="url(#logo-glow)"/>\n'
        f'    <image href="data:{mime};base64,{b64}" x="{cx-r}" y="{cy-r}" width="{2*r}" height="{2*r}"'
        f' clip-path="url(#avatar-clip)" preserveAspectRatio="xMidYMid slice"/>\n'
        f'    <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#b6a891" stroke-width="2" opacity="0.9"/>\n'
        f'    <circle cx="{cx}" cy="{cy}" r="{r+5}" fill="none" stroke="#b6a891" stroke-width="0.75" opacity="0.35"/>\n'
        f'  </g>\n</svg>'
    )
    return svg.replace("</svg>", inject)

def main():
    ensure_vendor()
    sys.path.insert(0, str(VENDOR.parent))
    from godprofile.core import terminal_emulator, neural_bezier_engine, icon_marquee, animated_banner, github_trophies, wakatime_metrics
    ASSETS.mkdir(exist_ok=True)
    token = os.environ.get("GITHUB_TOKEN", "")
    wk    = os.environ.get("WAKATIME_API_KEY", "")

    (ASSETS / "banner.svg").write_text(banner_with_avatar(animated_banner.generate_banner(NAME, TAGLINE, THEME), fetch_avatar()))
    (ASSETS / "terminal.svg").write_text(terminal_emulator.create_typing_svg(TERMINAL, THEME).replace(">terminal</text>", ">shanto@dhaka: ~</text>"))
    (ASSETS / "stack-map.svg").write_text(neural_bezier_engine.generate_map(STACK, THEME))
    (ASSETS / "marquee.svg").write_text(icon_marquee.build_marquee(MARQUEE, THEME, speed=35))
    (ASSETS / "trophies.svg").write_text(github_trophies.generate_trophy_case(USERNAME, THEME, github_stats(token)))
    if wk:
        (ASSETS / "wakatime.svg").write_text(wakatime_chart(wk.strip()))
    else:
        (ASSETS / "wakatime.svg").write_text(wakatime_metrics._error_card(THEME, "WakaTime", "add WAKATIME_API_KEY secret to go live"))
    print("generated:", sorted(p.name for p in ASSETS.glob("*.svg")))

if __name__ == "__main__":
    main()
