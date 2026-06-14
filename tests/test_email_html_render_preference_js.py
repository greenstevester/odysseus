"""HTML mail must render through the rich HTML path, not the plain-text paths.

Proton delivers HTML mail as single-part text/html; its tag-stripped plain
body must not pre-empt the `_sanitizeHtml(body_html)` renderer in
`_renderEmailBody`. The self/sent and cached-boundary branches operate on the
plain-text `body` and escape it, so they must yield when an HTML body is
present, letting HTML mail fall through to the HTML renderer (server-parsed
thread bubbles still take precedence when available).

This is a source-structure assertion — the same approach as
`test_email_html_sanitizer_runs_to_fixpoint` — because `_renderEmailBody` needs
a real DOM (`DOMParser`) and the full browser module graph, which the headless
node harness cannot provide. Behavioural verification is done by running the app.
"""

from pathlib import Path

_SRC = (
    Path(__file__).resolve().parents[1] / "static" / "js" / "emailLibrary.js"
).read_text(encoding="utf-8")


def _render_email_body_source() -> str:
    start = _SRC.index("function _renderEmailBody(")
    end = _SRC.index("function _safeRenderEmailBody(")
    return _SRC[start:end]


def test_plain_text_branches_yield_to_html_body():
    body = _render_email_body_source()
    # An HTML body is detected once...
    assert "const hasHtml = !!(data && data.body_html)" in body
    # ...and used to gate at least the self/sent and cached-boundary
    # plain-text branches so HTML mail is not escaped as source.
    assert body.count("!hasHtml") >= 2
