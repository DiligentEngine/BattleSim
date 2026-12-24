"""portraits.py: BattleSim's unit portraits, as in a roster: each unit rendered from its .blend by
Blender headless (blender/portrait.py: the front three-quarters at its Idle's first frame, in its Toon
materials and ink outline), then cut at the chest onto a rounded square of its own colour (a light
top, a soft band across, an ink border), 256 px, into portrait_textures/Portrait<Card>.png, and
imported as textures into UI/Portraits. Icons.cs names them (codeids.py writes their ids there);
Icons.ForUnit gives a card's.

    python portraits.py              render, compose, import
    python portraits.py --no-render  compose from the last renders, import
    python portraits.py --draw-only  render and compose, no import
"""
import os, subprocess, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "portrait_textures")
RAW = os.path.join(OUT, "raw")
ART = os.environ.get("BATTLESIM_ART", r"C:\DEV\Blender")
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
S, R, BORDER, INK = 256, 40, 8, (31, 26, 36, 255)

# Card: (model, variant, background) -- the background a colour the unit stands out on.
UNITS = {
    "Pip": ("Pip", "", "#F28A5C"), "Slime": ("Slime", "", "#F06D8B"), "Golem": ("Golem", "", "#4FC2B0"),
    "Bat": ("Bat", "", "#F2B84B"), "Bramble": ("Bramble", "", "#E8746A"), "Fennel": ("Fennel", "", "#4DB6E8"),
    "Ripple": ("Ripple", "", "#3FB8C9"), "Ember": ("Ember", "", "#F5A13B"),
    "FireElemental": ("Elemental", "Fire", "#8C5BD6"), "WaterElemental": ("Elemental", "Water", "#F0905A"),
    "EarthElemental": ("Elemental", "Earth", "#69C46D"), "AirElemental": ("Elemental", "Air", "#7E6BE0"),
    "Glimmer": ("Glimmer", "", "#F27BB0"), "Wisp": ("Wisp", "", "#6A7BE0"), "Thistle": ("Thistle", "", "#8FD16A"),
    "Puffcap": ("Puffcap", "", "#F2C14E"), "Salamite": ("Salamite", "", "#5BC8D6"),
    "Axolittle": ("Axolittle", "", "#7FD6C2"), "Serpibloom": ("Serpibloom", "", "#B58CE0"),
}


def render(name, model, variant):
    blend = os.path.join(ART, model, model + ".blend")
    out = os.path.join(RAW, name + ".png")
    subprocess.run([BLENDER, "-b", blend, "--python", os.path.join(HERE, "blender", "portrait.py"), "--",
                    out, "384", "0.85", variant], check=True, capture_output=True)
    return out


def compose(name, hexc):
    raw = Image.open(os.path.join(RAW, name + ".png")).convert("RGBA")
    x0, y0, x1, y1 = raw.getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox()
    # Square on the head and chest: its height rules, a wide one (wings, a shell) cut at the sides.
    side = max((y1 - y0) * 0.98, (x1 - x0) * 0.72)
    cx, top = (x0 + x1) / 2, y0 - side * 0.06
    inner = S - 2 * BORDER
    crop = raw.crop((int(cx - side / 2), int(top), int(cx + side / 2), int(top + side))).resize((inner, inner), Image.LANCZOS)
    c = tuple(int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    bg = Image.new("RGBA", (S, S))
    d = ImageDraw.Draw(bg)
    for y in range(S):
        k = 1.18 - 0.38 * y / S
        d.line([(0, y), (S, y)], fill=tuple(max(0, min(255, int(v * k))) for v in c) + (255,))
    band = Image.new("L", (S, S), 0)
    ImageDraw.Draw(band).polygon([(0, S * 0.62), (S, S * 0.30), (S, S * 0.44), (0, S * 0.76)], fill=60)
    bg = Image.composite(Image.new("RGBA", (S, S), (255, 255, 255, 255)), bg, band)
    bg.alpha_composite(crop, (BORDER, BORDER))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], R, fill=255)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle([BORDER // 2, BORDER // 2, S - 1 - BORDER // 2, S - 1 - BORDER // 2],
                                          R - BORDER // 2, outline=INK, width=BORDER)
    path = os.path.join(OUT, "Portrait%s.png" % name)
    out.save(path)
    return path


def main():
    os.makedirs(RAW, exist_ok=True)
    for name, (model, variant, hexc) in UNITS.items():
        if "--no-render" not in sys.argv:
            render(name, model, variant)
        compose(name, hexc)
        print("Portrait" + name)

    if "--draw-only" not in sys.argv:
        sys.path.insert(0, HERE)
        from mcp import call
        for name in UNITS:
            r = call("asset_import", {"source": os.path.join(OUT, "Portrait%s.png" % name), "group": "UI/Portraits",
                                      "importer": "Texture", "onConflict": "replace"})
            print("UI/Portraits/Portrait%s %s" % (name, r.get("guid")))
        print(call("asset_cook", {}))


if __name__ == "__main__":
    main()
