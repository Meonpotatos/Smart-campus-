"""Sky details: drifting clouds and flying birds by day, a flock resting on a tree at night."""


def _cloud(x, y, s, a, b, dur, delay, tint):
    shape = ('<ellipse rx="46" ry="15"/><circle cx="-16" cy="-9" r="17"/>'
             '<circle cx="8" cy="-17" r="22"/><circle cx="30" cy="-6" r="14"/>')
    return (f'<g class="cl" style="--a:{a:.0f}px;--b:{b:.0f}px;animation-duration:{dur}s;animation-delay:{delay}s">'
            f'<g transform="translate({x:.0f},{y + 6 * s:.0f}) scale({s:.2f})" fill="#dfe5cf">{shape}</g>'
            f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.2f})" fill="{tint}">{shape}</g></g>')


def _flyer(x, y, s, dur, delay, w, color):
    return (f'<g class="bd" style="--a:{-x - 40:.0f}px;--b:{w - x + 40:.0f}px;animation-duration:{dur}s;animation-delay:{delay}s">'
            f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.2f})">'
            f'<path class="wg" d="M-9 0 Q-4.5 -8 0 0 Q4.5 -8 9 0" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" style="animation-delay:{(-delay) % 1:.2f}s"/></g></g>')


def _perched(x, y):
    return (f'<g transform="translate({x},{y - 3})"><polygon points="-8,-8 -18,-3 -8,-4" fill="#c9ccb8"/>'
            '<ellipse cy="-6" rx="8" ry="6" fill="#c9ccb8"/><circle cx="7" cy="-12" r="4" fill="#c9ccb8"/>'
            '<polygon points="11,-12 15,-11 11,-10" fill="#e0a030"/><circle cx="8" cy="-13" r="1" fill="#2E2D1D"/></g>')


def scenery(night, w=800, h=500, perch=0.065):
    """SVG elements for a w x h canvas. perch is the tree's horizontal position (0 to 1)."""
    k = w / 800
    css = ("@keyframes drift{from{transform:translateX(var(--a))}to{transform:translateX(var(--b))}}"
           "@keyframes flap{0%,100%{transform:scaleY(1)}50%{transform:scaleY(.3)}}"
           ".cl,.bd{animation:drift linear infinite}"
           ".wg{transform-box:fill-box;transform-origin:center;animation:flap .7s ease-in-out infinite}"
           "@media (prefers-reduced-motion:reduce){.cl,.bd,.wg{animation:none}}")
    out = [f"<style>{css}</style>"]

    if night:  # two faint clouds lit by the moon
        for x, y, s, dur, delay in ((200, 95, 1.0, 110, -40), (560, 140, 0.8, 140, -90)):
            out.append(_cloud(x * k, y * k, s * k, -300 * k, (w - x * k) + 300 * k, dur, delay, "#ffffff")
                       .replace('fill="#dfe5cf"', 'fill="#ffffff" opacity=".1"').replace(f'fill="#ffffff">', 'fill="#ffffff" opacity=".14">'))
    else:
        for x, y, s, dur, delay in ((120, 62, 1.1, 90, -30), (330, 112, 0.8, 120, -70), (520, 40, 1.3, 100, -10),
                                    (690, 118, 0.75, 130, -95), (40, 150, 0.6, 150, -50)):
            out.append(_cloud(x * k, y * k, s * k, -(x + 160) * k, (800 - x + 160) * k, dur, delay, "#ffffff"))
        for x, y, s, dur, delay in ((100, 95, 1.0, 22, -3), (180, 80, 0.8, 22, -4.2), (260, 105, 0.9, 22, -5),
                                    (520, 60, 0.7, 30, -12), (600, 140, 0.8, 26, -20)):
            out.append(_flyer(x * k, y * k, s * k, dur, delay, w, "#2E2D1D"))

    # the tree the birds rest on (same by day and night)
    x0 = perch * w - 52 * k
    tree = ('<rect x="46" y="330" width="12" height="190" fill="%s"/>'
            '<path d="M52 352 Q120 336 190 330" stroke="%s" stroke-width="7" fill="none" stroke-linecap="round"/>'
            '<circle cx="40" cy="318" r="38" fill="#0C3C01"/><circle cx="78" cy="300" r="30" fill="#5B6D49"/>'
            '<circle cx="14" cy="335" r="26" fill="#5B6D49"/><circle cx="190" cy="324" r="15" fill="#0C3C01"/>'
            '<circle cx="205" cy="334" r="11" fill="#5B6D49"/>') % (("#14130c",) * 2 if night else ("#2E2D1D",) * 2)
    birds = "".join(_perched(x, y) for x, y in ((110, 341), (138, 337), (166, 333))) if night else ""
    out.append(f'<g transform="translate({x0:.0f},0) scale({k})">{tree}{birds}</g>')
    return "".join(out)
