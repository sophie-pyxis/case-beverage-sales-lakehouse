"""Paint the opening scene: bottles pass a gate and leave on three lit lanes beside a lake.

What it does: places hand-drawn SVG shapes; the engine adds only the title and the frame.
Who calls it: tools/build_docs.py, first of all figures.
What it returns: a `Figure` named "hero"; nothing in it carries information that the text does not give.

    sky and hills -> lake -> belt and lanes -> gate -> bottles that travel for ever
"""

# fmt: off
# One drawing call stays on one line, like a row of a table, so the formatter is told to leave this file alone.

# The engine writes the file and keeps the motion switch working.
from figures import Figure

# Glass colours of the three lanes: valid, quarantine, duplicate.
GOLD, RED, VIOLET = "#facc15", "#fb7185", "#a78bfa"
# The belt that everything arrives on.
BELT = "M-20 178H290"
# From the gate to the water, to the red shelf and to the violet shelf.
LANES = {
    # Upper lane: valid bottles reach the lake.
    GOLD: "M330 170C400 160 430 122 500 128S610 176 655 196",
    # Middle lane: refused bottles wait on a shelf.
    RED: "M330 184C400 190 420 240 480 252H548",
    # Lower lane: copies wait on another shelf.
    VIOLET: "M330 198C370 214 370 300 430 314H548",
}


# One bottle around the point (0, 0), so it can be moved by a path or by a transform.
def bottle(colour: str, scale: float = 1.0) -> str:
    """Return a glass bottle that stands on its origin."""
    # The group scales the whole bottle.
    return (
        # Origin at the foot of the bottle.
        f'<g transform="scale({scale:g})">'
        # Body, shoulders and neck in one closed line.
        f'<path d="M-9 0V-24C-9 -31 -4 -32 -4 -39V-46H4V-39C4 -32 9 -31 9 -24V0Q9 3 6 3H-6Q-9 3 -9 0Z" fill="{colour}" '
        # Glass lets some light through.
        f'fill-opacity=".72" stroke="{colour}" stroke-width="1.2"/>'
        # The drink is darker than the glass above it.
        '<path d="M-7.500 -20H7.500V0H-7.500Z" fill="#000" fill-opacity=".22"/>'
        # A paper label without any brand.
        '<rect x="-9" y="-19" width="18" height="11" fill="#f8fafc" fill-opacity=".88"/>'
        # The cap closes the bottle.
        '<rect x="-5" y="-50" width="10" height="5" rx="1.500" fill="#f8fafc"/>'
        # A line of light on the left side.
        '<path d="M-5.500 -25V-2" stroke="#fff" stroke-opacity=".6" stroke-width="1.600" stroke-linecap="round"/></g>'
    )


# Movement hides behind the class of the engine, so the motion switch reaches it.
def travelling(colour: str, path: str, seconds: float, delay: float) -> str:
    """Return a bottle that follows a path for ever."""
    # A negative start fills the lane from the first moment.
    move = f'<animateMotion dur="{seconds:g}s" begin="-{delay:g}s" repeatCount="indefinite" path="{path}"/>'
    # The class "dot" disappears when motion is switched off.
    return f'<g class="dot">{move}{bottle(colour, 0.8)}</g>'


# The background needs no meaning, only depth.
def _landscape(figure: Figure) -> None:
    """Draw sky, moon, hills and lake."""
    # Colours are defined before the shapes that use them.
    figure.raw(
        # Evening sky, from deep blue to a warm horizon.
        '<defs><linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1026"/>'
        # The warm part is low and thin.
        '<stop offset=".45" stop-color="#2b2350"/><stop offset=".62" stop-color="#7c3f58"/>'
        # The ground swallows the light.
        '<stop offset=".7" stop-color="#1b1c2e"/><stop offset="1" stop-color="#0b0d0e"/></linearGradient>'
        # Water repeats the sky, darker.
        '<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e08e6d"/>'
        # Deep water is almost black.
        '<stop offset=".25" stop-color="#2f6f8f"/><stop offset="1" stop-color="#0b2233"/></linearGradient>'
        # The light of the gate.
        '<radialGradient id="light"><stop offset="0" stop-color="#6ee7b7" stop-opacity=".55"/>'
        # Nothing is left at the border.
        '<stop offset="1" stop-color="#6ee7b7" stop-opacity="0"/></radialGradient>'
        # Round corners for everything in the scene.
        '<clipPath id="frame"><rect x="12" width="736" height="372" rx="16"/></clipPath></defs>'
        # The sky fills the scene.
        '<rect x="12" width="736" height="372" rx="16" fill="url(#dusk)"/>',
        # Under everything else.
        behind=True,
    )
    # Stars at fixed places, so the file is the same on every run.
    for index in range(34):
        # Large odd steps spread them without a visible pattern.
        x, y = 26 + index * 211 % 708, 10 + index * 47 % 104
        # Each star has its own moment.
        delay = f"animation-delay:{index * 0.41 % 4:.2f}s"
        # Light changes, place does not.
        figure.raw(f'<circle class="twinkle" style="{delay}" cx="{x}" cy="{y}" r="1.3" fill="#fff"/>', behind=True)
    # Moon, hills and water.
    figure.raw(
        # A thin halo makes the moon glow.
        '<circle cx="640" cy="58" r="42" fill="#fde68a" fill-opacity=".10"/><circle cx="640" cy="58" r="24" fill="#fde9b8"/>'
        # Two flat craters.
        '<circle cx="633" cy="52" r="5" fill="#f5d48a"/><circle cx="648" cy="66" r="3.500" fill="#f5d48a"/>'
        # The far hills are lighter.
        '<path d="M12 190C100 138 180 170 268 146S430 120 520 150 660 132 748 158V240H12Z" fill="#33264f"/>'
        # The near hills are darker.
        '<path d="M12 214C120 176 230 208 340 186S560 190 748 176V260H12Z" fill="#1f1d38"/>'
        # The lake lies on the right side and runs out of the picture.
        '<g clip-path="url(#frame)"><path d="M560 196C600 182 700 184 770 188V380H640C600 340 556 300 566 262 572 236 540 214 560 196Z" '
        # A bright line marks the shore.
        'fill="url(#water)" stroke="#8fd3ff" stroke-opacity=".5"/>'
        # The moon lies on the water in short strokes.
        '<g stroke="#fde9b8" stroke-width="3" stroke-linecap="round"><path class="twinkle" d="M620 214h44"/>'
        # Each stroke has its own moment.
        '<path class="twinkle" style="animation-delay:1s" d="M612 232h60"/>'
        # The lower strokes are shorter.
        '<path class="twinkle" style="animation-delay:2s" d="M624 252h36"/>'
        # The last one is almost gone.
        '<path class="twinkle" style="animation-delay:3s" d="M632 272h20" stroke-opacity=".6"/></g></g>'
    )


# The machine: a belt, three lanes, two shelves and the gate.
def _machine(figure: Figure) -> None:
    """Draw everything that carries bottles."""
    # The belt with its rollers.
    figure.raw(
        # Clipped, because the belt comes from outside the picture.
        '<g clip-path="url(#frame)"><rect x="0" y="181" width="300" height="13" rx="6" fill="#3b4252"/>'
        # A light edge gives it thickness.
        '<rect x="0" y="181" width="300" height="3" fill="#8b95a7"/>'
        # Ten rollers under the belt.
        + "".join(f'<circle cx="{26 + 29 * n}" cy="201" r="6" fill="#1f2430" stroke="#6b7280"/>' for n in range(10))
        # Three legs carry it.
        + "".join(f'<path d="M{x} 207v150" stroke="#2c3342" stroke-width="7"/>' for x in (60, 160, 260))
        # End of the clipped part.
        + "</g>"
    )
    # Each lane is a ribbon of light.
    for colour, path in LANES.items():
        # A wide soft line under a thin bright one looks like neon.
        figure.raw(f'<path d="{path}" fill="none" stroke="{colour}" stroke-opacity=".22" stroke-width="17"/>')
        # The thin line shows the way.
        figure.raw(f'<path class="breathe" d="{path}" fill="none" stroke="{colour}" stroke-width="2.4"/>')
    # Two shelves where refused bottles and copies wait.
    for colour, y in ((RED, 256), (VIOLET, 318)):
        # Colours are defined before the shapes that use them.
        figure.raw(f'<rect x="446" y="{y}" width="126" height="7" rx="3" fill="{colour}" fill-opacity=".85"/>')
        # The light under the board.
        figure.raw(f'<ellipse class="wave" cx="509" cy="{y + 14}" rx="60" ry="7" fill="{colour}" fill-opacity=".25"/>')
    # The gate stands over the belt.
    figure.raw(
        # A cloud of light behind it.
        '<circle class="wave" cx="312" cy="160" r="108" fill="url(#light)"/>'
        # Two posts and an arch in one line.
        '<path d="M280 208V140A32 32 0 0 1 344 140V208" fill="none" stroke="#1d2b2a" stroke-width="17"/>'
        # The inner line is lit.
        '<path class="breathe" d="M280 208V140A32 32 0 0 1 344 140V208" fill="none" stroke="#6ee7b7" stroke-width="4"/>'
        # A tick on top of the arch.
        '<circle cx="312" cy="98" r="15" fill="#0f2f27" stroke="#6ee7b7" stroke-width="2.500"/>'
        # The sign that something was checked.
        '<path d="M305 98l5 6 9-12" fill="none" stroke="#6ee7b7" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
        # The beam that looks at each bottle.
        '<path class="twinkle" d="M288 150H336M288 166H336" stroke="#6ee7b7" stroke-width="1.600"/>'
    )


# Bottles at rest keep the scene complete when motion is off.
def _bottles(figure: Figure) -> None:
    """Place the bottles that wait and the bottles that travel."""
    # Colour, place and size of the bottles at rest.
    waiting = [
        # Not judged yet: any colour may come next.
        *((GOLD, 52, 178, 1.0), (VIOLET, 104, 178, 1.0), (GOLD, 156, 178, 1.0), (RED, 208, 178, 1.0), (GOLD, 254, 178, 1.0)),
        # Three refused bottles on the upper shelf.
        *((RED, 470, 253, 0.8), (RED, 502, 253, 0.8), (RED, 534, 253, 0.8)),
        # Copies stand in pairs on the lower shelf.
        *((VIOLET, 466, 315, 0.8), (VIOLET, 482, 315, 0.8), (VIOLET, 520, 315, 0.8), (VIOLET, 536, 315, 0.8)),
    ]
    # Each one stands at its place.
    for colour, x, y, size in waiting:
        # The bottle is drawn around its foot.
        figure.raw(f'<g transform="translate({x} {y})">{bottle(colour, size)}</g>')
    # Valid bottles swim in the lake.
    for index, (x, y, size) in enumerate([(608, 246, 0.8), (668, 268, 0.95), (716, 236, 0.75), (690, 326, 1.15), (632, 312, 1.0)]):
        # The place is outside and the movement inside, because both use a transform.
        figure.raw(f'<g transform="translate({x} {y})"><g class="float" style="animation-delay:-{index * 1.3:.1f}s">')
        # The ring on the water lies under the bottle.
        figure.raw(f'<ellipse rx="{19 * size:g}" ry="{5 * size:g}" fill="none" stroke="#e0f2fe" stroke-opacity=".7"/>')
        # A little tilt, as things float.
        figure.raw(f'<g transform="rotate({-9 + index * 5})">{bottle(GOLD, size)}</g></g></g>')
    # Three bottles arrive on the belt, clipped at the border of the picture.
    arriving = "".join(travelling(colour, BELT, 9, n * 3) for n, colour in enumerate((GOLD, RED, VIOLET)))
    # The belt is slow, so each bottle can be seen.
    figure.raw(f'<g clip-path="url(#frame)">{arriving}</g>')
    # Two bottles per lane.
    for number, (colour, path) in enumerate(LANES.items()):
        # Half a round apart.
        figure.raw(travelling(colour, path, 8, number * 1.4) + travelling(colour, path, 8, number * 1.4 + 4))


# The first thing that a visitor sees.
def hero() -> Figure:
    """Draw the opening scene."""
    # The promise of the whole project.
    title = "Every bottle has one lane, and the lake receives only what was checked"
    # Which colour means what.
    how = "Gold passed the gate, red waits with a reason, violet is a copy."
    # For people who do not see the scene.
    alt = "At dusk, bottles on a belt pass a lit gate and leave on three lanes: gold ones float on a lake, others wait on shelves."
    # A wide scene fits the top of a README.
    figure = Figure("hero", title, "Scene", how, alt, height=372)
    # From the back to the front.
    _landscape(figure)
    # The machine stands in the landscape.
    _machine(figure)
    # Bottles are the last layer.
    _bottles(figure)
    # The caller writes it.
    return figure
