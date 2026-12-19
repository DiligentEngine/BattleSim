"""icons.py: BattleSim's skill and status icons, in the roster's style (ink outline, two flat tones):
one SVG per icon on a rounded badge, all drawn on one page, rendered by headless Edge (its
background transparent), cut into 128 px PNGs (icon_textures/Icon<Name>.png) and imported as
textures into UI/Icons. Icons.cs names them (codeids.py writes their ids there); a skill's icon is
Icon<its name without spaces>, a status's IconStatus<Name>."""
import math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "icon_textures")
INK = "#1F1A24"; S = 128

def badge(bg, bg2):
    return ('<rect x="6" y="6" width="116" height="116" rx="26" fill="%s" stroke="%s" stroke-width="6"/>'
            '<path d="M12 80 Q64 104 116 80 L116 96 Q116 116 96 116 L32 116 Q12 116 12 96 Z" fill="%s"/>'
            '<rect x="6" y="6" width="116" height="116" rx="26" fill="none" stroke="%s" stroke-width="6"/>') % (bg, INK, bg2, INK)
def p(d, fill, w=5): return '<path d="%s" fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round" stroke-linecap="round"/>' % (d, fill, INK, w)
def ln(d, col, w): return '<path d="%s" fill="none" stroke="%s" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round"/>' % (d, col, w)
def inked(d, col, w): return ln(d, INK, w + 8) + ln(d, col, w)

def fist(cx, cy, s=1.0, col="#BDB6CC", shade="#8C85A6"):
    d = "M%g %g q %g %g %g %g l %g 0 q %g %g %g %g l 0 %g q %g %g %g %g l %g 0 q %g %g %g %g Z" % (
        cx - 26 * s, cy - 14 * s, 0, -16 * s, 16 * s, -16 * s, 20 * s, 16 * s, 0, 16 * s, 16 * s, 28 * s, 0, 16 * s, -16 * s, 16 * s, -20 * s, -16 * s, 0, -16 * s, -16 * s)
    k = "".join(ln("M%g %g l 0 %g" % (cx + dx * s, cy - 24 * s, 14 * s), INK, 4) for dx in (-10, 0, 10))
    return p(d, col) + '<path d="M%g %g l %g 0 l 0 %g l %g 0 Z" fill="%s" opacity="0.6"/>' % (cx - 22 * s, cy + 8 * s, 44 * s, 6 * s, -44 * s, shade) + p(d, "none") + k

ICONS = {
    # Pip
    "Slash": badge("#FF9F6E", "#E07A48") + "".join(inked("M%d 30 Q %d 64 %d 98" % (x, x + 16, x - 4), "#FFFFFF", 9) for x in (40, 62, 84)),
    "Bite": badge("#E8614E", "#B8402F") + p("M24 52 Q64 22 104 52 L92 58 L84 46 L76 60 L64 44 L52 60 L44 46 L36 58 Z", "#FFFFFF")
            + p("M24 76 Q64 106 104 76 L92 70 L84 82 L76 68 L64 84 L52 68 L44 82 L36 70 Z", "#FFFFFF"),
    "DragonBeam": badge("#8A63D2", "#6A46B0") + '<circle cx="40" cy="64" r="20" fill="#FFE070" stroke="%s" stroke-width="5"/>' % INK
            + p("M52 52 L108 40 L108 88 L52 76 Z", "#FFB347") + p("M56 58 L108 54 L108 74 L56 70 Z", "#FFF4C2", 3) + '<circle cx="40" cy="64" r="9" fill="#FFFFFF"/>',
    # Slime
    "Bounce": badge("#7EC8FF", "#4C98E0") + p("M38 96 Q30 66 50 52 Q64 30 78 52 Q98 66 90 96 Z", "#5AA8F0")
            + ln("M24 40 Q30 26 44 24", "#FFFFFF", 5) + ln("M104 40 Q98 26 84 24", "#FFFFFF", 5)
            + '<ellipse cx="64" cy="104" rx="34" ry="6" fill="%s" opacity="0.35"/>' % INK + '<circle cx="54" cy="72" r="5" fill="%s"/><circle cx="74" cy="72" r="5" fill="%s"/>' % (INK, INK),
    "GooSpit": badge("#9BE07A", "#66B04E") + p("M28 72 Q28 52 52 52 Q76 52 96 64 Q76 76 52 82 Q28 86 28 72 Z", "#B8F08E")
            + "".join('<circle cx="%d" cy="%d" r="%d" fill="#B8F08E" stroke="%s" stroke-width="4"/>' % (x, y, r, INK) for x, y, r in ((102, 46, 7), (106, 84, 5), (88, 96, 6)))
            + '<circle cx="44" cy="64" r="5" fill="#FFFFFF"/>',
    # Golem
    "GroundSlam": badge("#9B8FBF", "#6E6888") + fist(64, 50, 1.1) + inked("M40 96 L30 108 M88 96 L100 106 M58 98 L52 112 M72 98 L80 112", "#7CF7E4", 4)
            + '<ellipse cx="64" cy="94" rx="48" ry="10" fill="none" stroke="#7CF7E4" stroke-width="5"/>',
    "RockThrow": badge("#9B8FBF", "#6E6888") + inked("M18 46 L42 46 M12 64 L40 64 M18 82 L42 82", "#7CF7E4", 5) + fist(76, 66, 1.05),
    "Harden": badge("#9B8FBF", "#6E6888") + p("M64 16 L104 38 L104 84 L64 110 L24 84 L24 38 Z", "#7CF7E4")
            + p("M64 30 L92 46 L92 78 L64 96 L36 78 L36 46 Z", "#BDF9EF", 4) + p("M64 40 L78 64 L64 86 L50 64 Z", "#FFFFFF", 4),
    # Bat
    "Swoop": badge("#9A86D6", "#6E5BB0") + inked("M16 20 L40 44 M34 14 L52 32 M14 40 L30 56", "#E8DEFF", 5)
            + '<g transform="rotate(30 70 74)">' + p("M24 62 Q44 46 58 62 Q62 54 70 54 Q78 54 82 62 Q96 46 116 62 Q106 68 104 80 Q96 72 88 82 Q82 74 78 84 L62 84 Q58 74 52 82 Q44 72 36 80 Q34 68 24 62 Z", "#C6B6F0")
            + '<circle cx="70" cy="70" r="14" fill="#9A86D6" stroke="#1F1A24" stroke-width="5"/>' + p("M60 58 L62 46 L68 56 Z M80 58 L78 46 L72 56 Z", "#9A86D6", 4) + "</g>",
    "Screech": badge("#9A86D6", "#6E5BB0") + p("M22 52 L40 52 L62 32 L62 96 L40 76 L22 76 Z", "#E8DEFF")
            + inked("M76 48 Q84 64 76 80", "#FF9BB0", 5) + inked("M88 38 Q102 64 88 90", "#FF9BB0", 5) + inked("M100 28 Q120 64 100 100", "#FF9BB0", 5),
    "Drain": badge("#6E5BB0", "#4E3E8E") + p("M64 22 Q92 58 92 76 Q92 104 64 104 Q36 104 36 76 Q36 58 64 22 Z", "#E8445E")
            + p("M52 70 Q52 84 64 90", "none", 0) + inked("M50 74 Q50 88 62 92", "#FFB3C1", 4) + p("M44 30 L54 30 L49 46 Z", "#FFFFFF", 4) + p("M74 30 L84 30 L79 46 Z", "#FFFFFF", 4),
    # Bramble
    "ShellBash": badge("#8FBF6A", "#5E9446") + inked("M14 40 L36 40 M10 60 L32 60 M14 80 L36 80", "#FFF1D6", 5)
            + p("M38 86 Q40 34 76 30 Q112 34 114 86 Z", "#8FBF6A") + p("M60 46 L76 38 L92 46 L92 62 L76 70 L60 62 Z", "#B8E08E", 4)
            + p("M32 84 Q76 100 120 84 L118 94 Q76 108 34 94 Z", "#E2C27F", 4),
    "Guard": badge("#5E9446", "#3E7030") + p("M64 16 L104 30 Q104 80 64 110 Q24 80 24 30 Z", "#8FBF6A")
            + p("M52 44 L64 36 L76 44 L76 58 L64 66 L52 58 Z", "#B8E08E", 4) + p("M38 64 L48 58 L48 74 L38 80 Z M90 64 L80 58 L80 74 L90 80 Z", "#B8E08E", 4),
    "SpinAttack": badge("#8FBF6A", "#5E9446") + inked("M20 64 Q20 24 64 22 M108 64 Q108 104 64 106", "#FFF1D6", 6)
            + p("M30 86 Q32 46 64 44 Q96 46 98 86 Z", "#8FBF6A") + p("M26 84 Q64 98 102 84 L100 92 Q64 104 28 92 Z", "#E2C27F", 4)
            + p("M56 20 L68 22 L58 30 Z M72 108 L60 106 L70 98 Z", "#FFF1D6", 3),
    # Fennel
    "LeafSwipe": badge("#FFA25C", "#E07A3A") + inked("M24 96 Q40 40 100 24", "#FFF1DC", 6)
            + p("M40 92 Q44 52 84 36 Q100 30 104 26 Q100 60 84 80 Q64 100 40 92 Z", "#7CCB6B") + ln("M42 90 Q68 66 100 30", "#3E7F38", 4),
    "Heal": badge("#7CCB6B", "#4F9E47") + p("M52 24 L76 24 L76 52 L104 52 L104 76 L76 76 L76 104 L52 104 L52 76 L24 76 L24 52 L52 52 Z", "#FFF1DC")
            + p("M90 20 L94 30 L104 34 L94 38 L90 48 L86 38 L76 34 L86 30 Z", "#FFE070", 3),
    "PollenPuff": badge("#FFC857", "#E0A030") + p("M28 84 Q20 64 40 58 Q42 36 64 40 Q80 26 94 44 Q112 46 106 66 Q114 86 92 88 Q80 100 64 92 Q44 100 28 84 Z", "#FFF3B8")
            + "".join('<circle cx="%d" cy="%d" r="5" fill="#E8A020" stroke="%s" stroke-width="3"/>' % (x, y, INK) for x, y in ((50, 66), (70, 58), (84, 72), (62, 80), (40, 78))),
    # Ripple
    "Splash": badge("#7FD8FF", "#45AEE0") + p("M34 92 Q30 60 58 46 Q78 36 96 30 Q90 56 80 74 Q66 98 34 92 Z", "#D6F2FF")
            + p("M30 100 Q22 92 28 84 Q36 90 30 100 Z M98 100 Q106 92 100 84 Q92 90 98 100 Z M64 108 Q58 100 64 94 Q70 100 64 108 Z", "#FFFFFF", 3),
    "Soak": badge("#3A8FD0", "#2A6BA8") + p("M28 56 Q24 36 46 34 Q52 18 72 22 Q92 16 100 36 Q114 40 108 56 Z", "#E6F4FF")
            + "".join(p("M%d %d Q%d %d %d %d Q%d %d %d %d Z" % (x, y, x - 7, y + 14, x, y + 18, x + 7, y + 14, x, y), "#7FD8FF", 3) for x, y in ((40, 66), (62, 74), (84, 64), (52, 92), (76, 92))),
    "TidalWave": badge("#2F7FC0", "#1F5C94") + p("M14 104 Q20 50 62 34 Q96 24 112 46 Q90 42 82 58 Q100 58 104 72 Q84 66 72 80 Q66 96 70 104 Z", "#7FD8FF")
            + p("M62 34 Q96 24 112 46 Q90 42 82 58 Q76 46 62 34 Z", "#FFFFFF", 4),
    # statuses
    "StatusDefenseUp": badge("#2E8C80", "#1F6B62") + p("M60 18 L96 30 Q96 76 60 104 Q24 76 24 30 Z", "#7CF7E4") + p("M92 70 L110 92 L100 92 L100 112 L84 112 L84 92 L74 92 Z", "#FFE070", 4),
    "StatusSpeedDown": badge("#3A6E9E", "#2A5278") + p("M26 70 Q26 44 52 44 L80 44 Q104 44 104 64 Q104 82 84 82 L40 82 Q26 82 26 70 Z", "#D8F0FF")
            + inked("M14 52 L24 52 M10 64 L22 64", "#D8F0FF", 4) + p("M92 116 L110 94 L100 94 L100 74 L84 74 L84 94 L74 94 Z", "#FF6B5E", 4),
    "StatusDefenseDown": badge("#2F7FC0", "#1F5C94") + p("M60 18 L96 30 Q96 76 60 104 Q24 76 24 30 Z", "#BFE6FF")
            + p("M56 42 Q48 56 56 62 Q64 56 56 42 Z", "#45AEE0", 3) + p("M92 116 L110 94 L100 94 L100 74 L84 74 L84 94 L74 94 Z", "#FF6B5E", 4),
    # Ember
    "Flick": badge("#4B3F52", "#342A3A") + inked("M24 104 Q40 56 92 40", "#FF8A2A", 6)
            + p("M96 22 Q112 34 106 50 Q100 62 86 58 Q74 52 80 40 Q84 30 96 22 Z", "#FFD36E"),
    "FireSpit": badge("#FF8A2A", "#D9532B") + p("M22 64 Q44 40 74 46 Q98 30 110 44 Q100 50 104 60 Q114 70 104 80 Q86 92 70 82 Q44 88 22 64 Z", "#FFD36E")
            + p("M60 64 Q72 56 86 62 Q80 72 66 72 Z", "#FFF4C8", 4),
    "Flare": badge("#D9532B", "#A83A1C") + p("M64 14 L74 44 L104 30 L88 58 L116 68 L86 76 L98 106 L68 88 L56 116 L50 86 L20 96 L38 70 L12 56 L42 50 L32 22 L56 42 Z", "#FFD36E")
            + p("M64 50 Q78 60 72 76 Q64 84 56 76 Q50 62 64 50 Z", "#FFF4C8", 4),
    # Glimmer
    "StarKick": badge("#3D438C", "#292D66") + inked("M18 30 L36 44 M12 52 L32 58 M18 76 L36 70", "#CDD3FF", 5)
            + p("M50 92 L58 40 Q60 30 70 32 L84 36 Q92 40 90 50 L80 96 Z", "#3D438C") + p("M48 92 L82 96 L80 110 L46 106 Z", "#FFD45A")
            + '<g transform="translate(96 28) scale(0.32) translate(-64 -64)">' + p("M64 14 L76 48 L112 48 L83 70 L94 104 L64 84 L34 104 L45 70 L16 48 L52 48 Z", "#FFE68A", 9) + "</g>",
    "Blessing": badge("#FFD45A", "#E0A030") + p("M64 14 L76 48 L112 48 L83 70 L94 104 L64 84 L34 104 L45 70 L16 48 L52 48 Z", "#FFF6C8")
            + inked("M64 112 L64 96", "#FFFFFF", 5) + inked("M30 30 L38 38 M98 30 L90 38", "#FFFFFF", 5),
    "Starfall": badge("#292D66", "#1C1D3C") + "".join('<g transform="translate(%d %d) scale(%g) translate(-64 -64)">' % (x, y, k) + p("M64 14 L76 48 L112 48 L83 70 L94 104 L64 84 L34 104 L45 70 L16 48 L52 48 Z", "#FFE68A", 10) + "</g>"
            + inked("M%d %d L%d %d" % (x - 14, y - 16, x - 26, y - 30), "#CDD3FF", 4) for x, y, k in ((86, 46, 0.36), (48, 74, 0.3), (88, 96, 0.24))),
    "StatusAttackUp": badge("#C9902A", "#9E6E18") + p("M30 92 L82 24 L94 34 L42 102 Z", "#FFF6C8") + p("M26 84 L48 106", "none", 8)
            + p("M92 70 L110 92 L100 92 L100 112 L84 112 L84 92 L74 92 Z", "#7CE08A", 4),
    # Wisp
    "Spook": badge("#5E5A8C", "#403C6A") + p("M34 100 L34 54 Q34 24 64 24 Q94 24 94 54 L94 100 L84 90 L74 100 L64 90 L54 100 L44 90 Z", "#DFF7F2")
            + p("M48 52 Q54 44 60 52 Q54 62 48 52 Z", "#1F1A24", 3) + p("M68 52 Q74 44 80 52 Q74 62 68 52 Z", "#1F1A24", 3)
            + p("M56 70 Q64 64 72 70 Q72 82 64 82 Q56 82 56 70 Z", "#1F1A24", 3),
    "Mend": badge("#E8B84A", "#B8862A") + p("M46 34 L82 34 L88 40 L88 92 L82 98 L46 98 L40 92 L40 40 Z", "#FFF4C8")
            + p("M64 46 Q78 62 76 76 Q74 90 64 90 Q54 90 52 76 Q50 62 64 46 Z", "#FFC75A", 4)
            + p("M52 24 Q64 12 76 24", "none", 6) + p("M36 34 L92 34 L92 42 L36 42 Z", "#E8B84A", 4) + p("M36 92 L92 92 L92 100 L36 100 Z", "#E8B84A", 4),
    "Purify": badge("#7FD8C8", "#4FA898") + p("M64 16 L72 52 L108 60 L72 68 L64 104 L56 68 L20 60 L56 52 Z", "#FFFFFF")
            + inked("M24 24 L34 34 M104 24 L94 34 M24 100 L34 90 M104 100 L94 90", "#FFF4C8", 5),
    "StatusRegen": badge("#3FA868", "#2A7E4A") + p("M52 24 L76 24 L76 52 L104 52 L104 76 L76 76 L76 104 L52 104 L52 76 L24 76 L24 52 L52 52 Z", "#FFF1DC")
            + inked("M92 112 Q104 100 92 90 Q80 80 92 68", "#C8FFD8", 5),
    # Thistle
    "Roll": badge("#8A6A52", "#6B4F3B") + inked("M14 40 L30 46 M10 64 L28 64 M14 88 L30 82", "#F6DDB8", 5)
            + p("M66 24 L74 36 L88 30 L90 44 L104 46 L98 58 L110 66 L98 74 L104 86 L90 88 L88 102 L74 96 L66 108 L58 96 L44 102 L42 88 L30 84 L38 72 L36 60 L42 48 L44 34 L58 36 Z", "#6B4F3B")
            + p("M68 46 Q90 46 90 66 Q90 86 68 86 Q46 86 46 66 Q46 46 68 46 Z", "#8A6A52"),
    "CurlUp": badge("#6B4F3B", "#4E3828") + p("M64 18 L72 32 L86 24 L88 40 L104 38 L98 52 L112 60 L98 68 L104 82 L88 82 L86 98 L72 90 L64 104 L56 90 L42 98 L40 82 L24 82 L30 68 L16 60 L30 52 L24 38 L40 40 L42 24 L56 32 Z", "#B8936E")
            + p("M64 40 Q84 40 84 60 Q84 80 64 80 Q44 80 44 60 Q44 40 64 40 Z", "#8A6A52") + p("M56 54 Q64 48 72 54", "none", 5),
    "QuillBurst": badge("#B88AE0", "#8E62BF") + p("M64 50 Q80 50 80 66 Q80 82 64 82 Q48 82 48 66 Q48 50 64 50 Z", "#8A6A52")
            + "".join(p("M%d %d L%d %d L%d %d Z" % (64 + 22 * math.cos(a) - 5 * math.sin(a), 66 + 22 * math.sin(a) + 5 * math.cos(a),
                                                     64 + 50 * math.cos(a), 66 + 50 * math.sin(a),
                                                     64 + 22 * math.cos(a) + 5 * math.sin(a), 66 + 22 * math.sin(a) - 5 * math.cos(a)), "#F6DDB8", 4)
                      for a in [i * math.pi / 4 for i in range(8)]),
    "StatusTaunt": badge("#C24A3A", "#962E22") + p("M30 34 L98 34 L98 82 L70 82 L52 100 L54 82 L30 82 Z", "#FFF1DC")
            + p("M60 42 L68 42 L66 64 L62 64 Z", "#C24A3A", 3) + p("M60 70 L68 70 L68 76 L60 76 Z", "#C24A3A", 3),
    # Puffcap
    "Bonk": badge("#6FA8DC", "#4A7FB8") + p("M24 60 Q24 24 64 24 Q104 24 104 60 Q84 68 64 68 Q44 68 24 60 Z", "#6FA8DC")
            + p("M44 40 Q50 34 56 40 Q50 46 44 40 Z", "#F4F8FF", 3) + p("M72 36 Q80 30 86 38 Q78 44 72 36 Z", "#F4F8FF", 3)
            + inked("M30 86 L44 78 M64 100 L64 82 M98 86 L84 78", "#FFF1DC", 5),
    "SnoozeSpores": badge("#8E7BC8", "#6A58A6") + '<g transform="translate(14 40) scale(0.6)">' + p("M40 30 L88 30 L88 42 L58 84 L90 84 L90 96 L38 96 L38 84 L70 42 L40 42 Z", "#FFF6D6", 6) + "</g>"
            + '<g transform="translate(62 18) scale(0.45)">' + p("M40 30 L88 30 L88 42 L58 84 L90 84 L90 96 L38 96 L38 84 L70 42 L40 42 Z", "#FFF6D6", 7) + "</g>"
            + "".join(p("M%d %d m-7 0 a7 7 0 1 0 14 0 a7 7 0 1 0 -14 0" % (x, y), "#E7F0FF", 3) for x, y in ((90, 76), (100, 96), (76, 100))),
    "SporeCloud": badge("#4A7FB8", "#2F5F92") + p("M26 82 Q18 64 36 58 Q38 38 60 42 Q72 28 88 42 Q108 42 104 62 Q114 78 96 86 Z", "#E7F0FF")
            + "".join(p("M%d %d m-5 0 a5 5 0 1 0 10 0 a5 5 0 1 0 -10 0" % (x, y), "#BFD0EA", 3) for x, y in ((40, 100), (64, 106), (88, 100))),
    "StatusSleep": badge("#5E5A8C", "#403C6A") + '<g transform="translate(22 30) scale(0.62)">' + p("M40 30 L88 30 L88 42 L58 84 L90 84 L90 96 L38 96 L38 84 L70 42 L40 42 Z", "#FFF6D6", 7) + "</g>"
            + '<g transform="translate(66 14) scale(0.42)">' + p("M40 30 L88 30 L88 42 L58 84 L90 84 L90 96 L38 96 L38 84 L70 42 L40 42 Z", "#FFF6D6", 8) + "</g>",
    # the plates' role badges (a glyph alone: the plate draws the round badge) and the HUD's Auto
    "RoleDamage": p("M84 16 L108 16 L108 40 L54 94 L36 76 Z", "#E6E9F2", 7) + p("M28 72 L58 102 L50 110 L40 100 L26 114 L16 104 L30 90 L20 80 Z", "#E8B84A", 7),
    "RoleTank": p("M64 12 L108 28 Q108 84 64 116 Q20 84 20 28 Z", "#8FC8FF", 7) + p("M64 32 L90 42 Q88 78 64 96 Z", "#D6ECFF", 5),
    "RoleHealer": p("M50 16 L78 16 L78 50 L112 50 L112 78 L78 78 L78 112 L50 112 L50 78 L16 78 L16 50 L50 50 Z", "#7CE08A", 7),
    "RoleSupport": p("M64 10 L78 46 L116 48 L86 72 L96 110 L64 88 L32 110 L42 72 L12 48 L50 46 Z", "#FFD866", 7),
    "Auto": inked("M100 56 A38 38 0 0 0 30 44", "#F4F1E8", 10) + p("M18 30 L44 30 L34 58 Z", "#F4F1E8", 5)
            + inked("M28 72 A38 38 0 0 0 98 84", "#F4F1E8", 10) + p("M110 98 L84 98 L94 70 Z", "#F4F1E8", 5),
    "StatusBurn": badge("#A83A1C", "#7E2A12") + p("M64 14 Q92 40 90 70 Q90 104 64 110 Q38 104 38 72 Q38 52 52 40 Q54 56 62 60 Q58 34 64 14 Z", "#FF8A2A")
            + p("M64 58 Q78 72 76 88 Q72 102 64 102 Q54 100 52 88 Q52 74 64 58 Z", "#FFD36E", 4),
    "Back": p("M54 22 L14 64 L54 106 L54 80 L110 80 L110 48 L54 48 Z", "#F4F1E8", 7),
    "StatusAttackDown": badge("#8E2418", "#6E1A10") + p("M30 92 L82 24 L94 34 L42 102 Z", "#E6E3EE") + p("M26 84 L48 106", "none", 8)
            + p("M92 116 L110 94 L100 94 L100 74 L84 74 L84 94 L74 94 Z", "#FF6B5E", 4),
}

# The Elementals: their three skills drawn alike in each element's colours, with its glyph (a
# flame, a drop, a crystal, a swirl): the bolt (a trail and a glyph-marked orb), the charged shot
# (the glyph large, sparks about it) and the surge (a burst, the glyph at its heart).
def glyph(el, fill, cx=64, cy=64, s=1.0):
    t = '<g transform="translate(%g %g) scale(%g) translate(-64 -64)">' % (cx, cy, s)
    if el == "Fire":
        g = p("M64 18 Q94 46 92 74 Q90 106 64 110 Q38 106 36 76 Q36 54 52 40 Q54 58 62 62 Q58 38 64 18 Z", fill, 6)
    elif el == "Water":
        g = p("M64 16 Q96 58 96 80 Q96 110 64 110 Q32 110 32 80 Q32 58 64 16 Z", fill, 6) + ln("M50 82 Q50 96 62 100", "#FFFFFF", 6)
    elif el == "Earth":
        g = p("M64 14 L92 40 L86 104 L42 104 L36 40 Z", fill, 6) + ln("M64 14 L64 104 M36 40 L64 56 L92 40", INK, 4)
    else:
        g = inked("M64 64 m-8 0 a8 8 0 1 1 16 0 a20 20 0 1 1 -40 0 a32 32 0 1 1 64 0", fill, 8)
    return t + g + "</g>"

ELEMENTS = {  # bg, bg2, glyph fill, trail
    "Fire": ("#FF6A3A", "#C9402A", "#FFD45A", "#FFF08A"),
    "Water": ("#5EC8F2", "#3A8FD0", "#E6FBFF", "#BFF1FF"),
    "Earth": ("#B08355", "#7E5A3A", "#7FE3C4", "#E2C9A6"),
    "Air": ("#8FB4DE", "#6A8FC0", "#FFFFFF", "#E6F4FF"),
}
ELEMENT_SKILLS = {"Fire": ("FlameBolt", "Scorch", "Inferno"), "Water": ("WaterBolt", "Drench", "Torrent"),
                  "Earth": ("StoneBolt", "Crush", "Quake"), "Air": ("Gust", "Squall", "Cyclone")}
BURST = "M64 10 L74 42 L106 28 L90 58 L118 68 L88 78 L100 110 L70 92 L58 120 L50 90 L18 100 L36 72 L10 56 L42 50 L30 20 L54 40 Z"
for el, (bg, bg2, fill, trail) in ELEMENTS.items():
    bolt, imbue, surge = ELEMENT_SKILLS[el]
    ICONS[bolt] = badge(bg, bg2) + inked("M20 108 Q36 70 66 56", trail, 7) + glyph(el, fill, 82, 44, 0.5)
    ICONS[imbue] = (badge(bg2, bg2) + glyph(el, fill, 64, 66, 0.82)
                    + p("M104 18 L108 28 L118 32 L108 36 L104 46 L100 36 L90 32 L100 28 Z", "#FFFFFF", 3)
                    + p("M24 84 L27 91 L34 94 L27 97 L24 104 L21 97 L14 94 L21 91 Z", "#FFFFFF", 3))
    ICONS[surge] = badge(bg, bg2) + p(BURST, trail, 5) + glyph(el, fill, 64, 66, 0.42)

names = list(ICONS)
cols = 6
html = ['<html><body style="margin:0;background:transparent"><div style="display:grid;grid-template-columns:repeat(%d,%dpx)">' % (cols, S)]
for n in names:
    html.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 128 128">%s</svg>' % (S, S, ICONS[n]))
html.append("</div></body></html>")
os.makedirs(OUT, exist_ok=True)
page = os.path.join(OUT, "icons.html"); open(page, "w").write("".join(html))
rows = (len(names) + cols - 1) // cols
sheet = os.path.join(OUT, "icons_sheet.png")
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
subprocess.run([edge, "--headless", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                "--window-size=%d,%d" % (cols * S, rows * S), "--screenshot=" + sheet, "file:///" + page.replace("\\", "/")], check=True, capture_output=True)
from PIL import Image
im = Image.open(sheet).convert("RGBA")
for i, n in enumerate(names):
    im.crop(((i % cols) * S, (i // cols) * S, (i % cols + 1) * S, (i // cols + 1) * S)).save(os.path.join(OUT, "Icon%s.png" % n))
print("icons", len(names))

if "--draw-only" not in sys.argv:
    sys.path.insert(0, HERE)
    from mcp import call
    for n in names:
        r = call("asset_import", {"source": os.path.join(OUT, "Icon%s.png" % n), "group": "UI/Icons", "importer": "Texture", "onConflict": "replace"})
        print("UI/Icons/Icon%s %s" % (n, r.get("guid")))
    print(call("asset_cook", {}))
