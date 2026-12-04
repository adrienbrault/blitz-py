"""`--text-shrink`, blitz-py's Blitz shrink-to-fit text (adrienbrault/blitz#3).

A block whose unbreakable text (a `nowrap` line, a long word) is wider than
its box lays that text out smaller, by one factor, until it fits, down to a
minimum: `10px`, or a percentage of the block's own font size. At the
minimum, what still overflows is left to `text-overflow`, or cut with "…"
when the value ends with `ellipsis`. It is an inherited custom property, so
`:root` turns it on for a document and `none` turns it off for a subtree.
Unset, nothing changes.
"""

import blitz_py

W, H = 120, 30
# The viewport is wider than the box, so text that overflows the box shows.
VW = W + 40

LONG = "Living room temperature sensor"


def render(text: str, style: str = "", line: str = "16px/30px") -> bytes:
    html = (
        "<style>body { margin: 0; background: #fff; color: #000;"
        f" font: {line} sans-serif }}"
        f".t {{ width: {W}px; white-space: nowrap }} {style}"
        f"</style><div class='t'>{text}</div>"
    )
    return blitz_py.render_rgba(html, width=VW, height=H)[2]


def ink_columns(rgba: bytes, width: int = VW, height: int = H) -> list[int]:
    """Columns holding any dark pixel."""
    return [x for x in range(width) if any(rgba[(y * width + x) * 4] < 128 for y in range(height))]


def ink_rows(rgba: bytes, columns: range, width: int = VW, height: int = H) -> list[int]:
    """Rows holding a dark pixel within `columns`."""
    return [y for y in range(height) if any(rgba[(y * width + x) * 4] < 128 for x in columns)]


def test_overflowing_text_shrinks_into_its_box() -> None:
    natural = render(LONG)
    shrunk = render(LONG, ".t { --text-shrink: 8px }")
    assert ink_columns(natural)[-1] > W + 20
    assert ink_columns(shrunk)[-1] < W
    # Smaller glyphs, and the absolute line height scales with them.
    assert len(ink_rows(shrunk, range(VW))) < len(ink_rows(natural, range(VW)))


def test_the_minimum_holds() -> None:
    """At 12px the text still overflows, drawn exactly as authored 12px text.

    The 30px line height scales by the same factor (16 -> 12px: 22.5px).
    """
    floor = render(LONG, ".t { --text-shrink: 12px }")
    assert floor == render(LONG, line="12px/22.5px")
    assert ink_columns(floor)[-1] > W
    # A percentage is relative to the block's own font size.
    assert render(LONG, ".t { --text-shrink: 75% }") == floor


def test_ellipsis_at_the_minimum() -> None:
    marked = render(LONG, ".t { --text-shrink: 12px ellipsis }")
    end = ink_columns(marked)[-1]
    assert end < W - 1
    # The last ink is the "…": dots on the baseline, nothing above them.
    marker = ink_columns(render("…", line="12px/22.5px"))
    tail = range(end - (marker[-1] - marker[0]), end + 1)
    rows = ink_rows(marked, tail)
    assert max(rows) - min(rows) <= 3, rows
    # A box that clips gets the same marker from text-overflow.
    clipped = ".t { --text-shrink: 12px; overflow: hidden; text-overflow: ellipsis }"
    assert render(LONG, clipped) == marked
    # Without either, a clipping box cuts the glyphs at its edge.
    cut = render(LONG, ".t { --text-shrink: 12px; overflow: hidden }")
    assert ink_columns(cut)[-1] >= W - 2


def test_text_that_fits_is_unchanged() -> None:
    assert render("21.5°", ".t { --text-shrink: 10px ellipsis }") == render("21.5°")


def test_inherits_and_none_opts_out() -> None:
    own = render(LONG, ".t { --text-shrink: 8px }")
    natural = render(LONG)
    assert own != natural
    assert render(LONG, ":root { --text-shrink: 8px }") == own
    assert render(LONG, ":root { --text-shrink: 8px } .t { --text-shrink: none }") == natural
    # An invalid value is `none`.
    assert render(LONG, ".t { --text-shrink: tiny }") == natural


CELL = 110
PADDING = CELL * 0.03


def kit_cell(value: str, shrink: str | None = "10px ellipsis") -> str:
    """A dashboard cell: the shape of geekmagic-hacs' fluid kit."""
    prop = f":root {{ --text-shrink: {shrink} }}" if shrink else ""
    return (
        f"<style>{prop}"
        "html, body { margin: 0; height: 100%; background: #000; color: #fff;"
        " font-family: sans-serif }"
        ".cell { height: 100%; display: flex; flex-direction: column; align-items: center;"
        " justify-content: space-evenly; text-align: center; box-sizing: border-box;"
        " padding: 3% }"
        ".hero { font-size: 40px; font-weight: 700; line-height: 0.85; white-space: nowrap }"
        f"</style><div class='cell' id='cell'><div class='hero' id='v'>{value}</div></div>"
    )


def light_columns(rgba: bytes) -> list[int]:
    """Columns holding any light pixel (the cell is white on black)."""
    return [x for x in range(CELL) if any(rgba[(y * CELL + x) * 4] > 128 for y in range(CELL))]


def render_cell(value: str, shrink: str | None = "10px ellipsis") -> bytes:
    return blitz_py.render_rgba(kit_cell(value, shrink), width=CELL, height=CELL)[2]


def test_centred_flex_column_item_fits_its_cell() -> None:
    """A centred column-flex item is as wide as its text: it shrinks with the
    cell (its min-content follows the minimum), so no `min-width: 0` needed."""
    for value in ("unavailable", "A very long value that cannot fit"):
        # Without the property the text runs across the padding on both sides.
        natural = light_columns(render_cell(value, None))
        assert natural[0] <= 1
        assert natural[-1] >= CELL - 2
        columns = light_columns(render_cell(value))
        assert columns[0] >= PADDING - 1
        assert columns[-1] <= CELL - PADDING
    assert render_cell("On") == render_cell("On", None)


def test_template_boxes_follow_the_fit() -> None:
    tpl = blitz_py.Template(kit_cell("On"), width=CELL, height=CELL)
    natural = tpl.get_box("v")
    tpl.set_text("v", "unavailable")
    x, _, width, height = tpl.get_box("v")
    assert x >= PADDING - 1
    assert x + width <= CELL - PADDING + 1
    # The block's height follows its smaller text.
    assert height < natural[3]
    assert tpl.boxes()["v"] == tpl.get_box("v")
    # Shorter text grows back to its natural size.
    tpl.set_text("v", "On")
    assert tpl.get_box("v") == natural
    fresh = blitz_py.Template(kit_cell("On"), width=CELL, height=CELL)
    assert tpl.render_rgba() == fresh.render_rgba()


def test_max_content_stays_natural() -> None:
    def box(prop: str) -> tuple[float, float, float, float]:
        html = (
            f"<style>{prop} body {{ margin: 0; font: 16px sans-serif }}</style>"
            f"<div style='width: {W}px'>"
            f"<div id='t' style='width: max-content; white-space: nowrap'>{LONG}</div></div>"
        )
        return blitz_py.Template(html, width=VW, height=H).get_box("t")

    natural = box("")
    assert natural[2] > W
    assert box(":root { --text-shrink: 8px }") == natural


def test_measure_text_is_not_fitted() -> None:
    """measure_text lays text out on its own, at the size asked for."""
    before = blitz_py.measure_text(LONG, font_size=16)
    render(LONG, ".t { --text-shrink: 8px }")
    assert blitz_py.measure_text(LONG, font_size=16) == before
    assert before[0] > W
