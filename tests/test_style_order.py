"""`<style>` blocks cascade in document order on a reused `Template` (#8).

`Template.set_html` replaces an element's content in place, and the engine
hands the dropped nodes' ids out again, the last freed first. It used to order
the stylesheets by their elements' node ids, so on every other call a later
`<style>` block lost to an earlier one of equal specificity. It orders them by
the elements' position in the document since adrienbrault/blitz#4.
"""

import blitz_py

HOST = '<body id="host" style="margin:0"></body>'
W, H = 100, 20
# Equal specificity, so the later block wins: the red bar is 20px wide.
DOC = (
    "<style>.a { width: 60px; height: 10px; background: red }</style>"
    "<style>.a { width: 20px }</style>"
    "<div class='a' id='a'></div>"
)


def red_width(rgba: bytes) -> int:
    """Red pixels in the first row."""
    return sum(rgba[x * 4 : x * 4 + 3] == b"\xff\x00\x00" for x in range(W))


def test_set_html_keeps_style_blocks_in_document_order() -> None:
    reused = blitz_py.Template(HOST, width=W, height=H)
    widths = []
    for _ in range(6):
        reused.set_html("host", DOC)
        widths.append(reused.get_box("a")[2])
    assert widths == [20.0] * 6


def test_set_html_paints_like_a_fresh_render() -> None:
    fresh = blitz_py.render_rgba(HOST.replace("></body>", f">{DOC}</body>"), width=W, height=H)[2]
    assert red_width(fresh) == 20
    reused = blitz_py.Template(HOST, width=W, height=H)
    frames = []
    for _ in range(4):
        reused.set_html("host", DOC)
        frames.append(reused.render_rgba()[2])
    assert [red_width(frame) for frame in frames] == [20] * 4
    assert all(frame == fresh for frame in frames)
