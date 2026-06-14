"""Proton Mail (via Bridge) delivers HTML mail as a single-part text/html
message rather than multipart/alternative. `_extract_text` already strips tags
for the multipart case but historically returned the raw payload for the
single-part case, so the "plain text" body was actually raw HTML source — which
the email reader then escaped and showed as markup. These tests pin the
expected behaviour: the plain-text body of a single-part text/html message is
tag-stripped, readable text.
"""

import email as email_mod

from routes.email_helpers import _extract_text


def test_extract_text_strips_tags_from_single_part_html_message():
    raw = (
        b"Content-Type: text/html; charset=utf-8\r\n\r\n"
        b"<html><head><meta charset=utf-8></head>"
        b"<body><p>Hello world</p></body></html>"
    )
    msg = email_mod.message_from_bytes(raw)

    assert _extract_text(msg).strip() == "Hello world"


def test_extract_text_single_part_html_converts_br_to_newlines_and_unescapes():
    raw = (
        b"Content-Type: text/html; charset=utf-8\r\n\r\n"
        b"<body>line one<br>line two &amp; three</body>"
    )
    msg = email_mod.message_from_bytes(raw)

    assert _extract_text(msg).strip() == "line one\nline two & three"


def test_extract_text_single_part_html_drops_style_and_script_blocks():
    # Real HTML mail wraps CSS in <style> and JS in <script>; their contents
    # are not body text and must not leak into the extracted plain text.
    raw = (
        b"Content-Type: text/html; charset=utf-8\r\n\r\n"
        b"<html><head><style>.x{color:red}</style></head>"
        b"<body><script>alert(1)</script><p>Visible text</p></body></html>"
    )
    msg = email_mod.message_from_bytes(raw)
    text = _extract_text(msg)

    assert text.strip() == "Visible text"
    assert "color:red" not in text
    assert "alert" not in text


def test_extract_text_single_part_plain_is_unchanged():
    raw = b"Content-Type: text/plain; charset=utf-8\r\n\r\njust <plain> text"
    msg = email_mod.message_from_bytes(raw)

    assert _extract_text(msg) == "just <plain> text"
