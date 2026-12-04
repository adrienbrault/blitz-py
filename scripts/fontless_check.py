"""Smoke check for hosts where system-font enumeration fails or is empty.

Run on a container with fontconfig installed but zero fonts (fresh Home
Assistant base images): blitz-py must use the bundled font and still
measure, render and fit (`--text-shrink`) text, not raise
pyo3_runtime.PanicException.
"""

import blitz_py

w, _ = blitz_py.measure_text("hello", font_size=16)
assert w > 0, "measure_text returned zero width"

_, _, rgba = blitz_py.render_rgba(
    '<body style="background:#fff;color:#000;font-size:32px">hello</body>',
    width=200,
    height=60,
)
assert any(rgba[i] < 128 for i in range(0, len(rgba), 4)), "render is blank"

# --text-shrink fits a line wider than its box with the bundled font too.
_, _, rgba = blitz_py.render_rgba(
    '<body style="margin:0;background:#fff;color:#000;font-size:32px;--text-shrink:8px">'
    '<div style="width:100px;white-space:nowrap">hello hello hello</div></body>',
    width=200,
    height=60,
)
ink = [x for x in range(200) if any(rgba[(y * 200 + x) * 4] < 128 for y in range(60))]
assert ink and ink[-1] < 100, "--text-shrink did not fit the text into its box"
print("fontless host: text rendered with bundled font")
