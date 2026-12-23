"""Scraping helpers for the Magister login page and its JavaScript bundle.

Everything here is pure string parsing (no I/O) so it can be tested against saved
fixtures. Magister can change these patterns at any time; this is the module to fix
when ``MagisterLoginPageError`` starts to appear.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

from .errors import MagisterLoginPageError

DEFAULT_SCOPE = (
    "openid profile opp.read opp.manage attendance.overview "
    "attendance.administration calendar.user calendar.ical.user "
    "calendar.to-do.user grades.read grades.manage oso.administration "
    "registration.admin lockers.administration exams.administration "
    "enrollment.admin privacyportal.administration learningmaterials.user"
)

_SCRIPT_SRC_RE = re.compile(r"<script\b[^>]*?\bsrc=[\"']([^\"']+\.js)[\"']", re.I)
_ACCOUNT_BUNDLE_RE = re.compile(r"(?:^|/)js/account-[\w-]+\.js$")

# The code is assembled from fragments, picked by a list of indexes. Two forms:
#   2026-11: a=["49","b701434d","1d0a1a08","e602"],
#            ["2","1"].map(function(t){return a[parseInt(t)||0]}).join("")
#   2026-12: let e=[Ul,gi,Rl,Bl];return[`1`,`2`].map(t=>e[parseInt(t)||0]).join(``)
# In the second form the fragments are identifiers, defined elsewhere in the bundle.
_QUOTED = r"""(?:"[^"]*"|'[^']*'|`[^`]*`)"""
_ELEMENT = rf"(?:{_QUOTED}|[A-Za-z_$][\w$]*)"
_INDEX = r"""(?:"\d+"|'\d+'|`\d+`|\d+)"""
# The separators between elements are mandatory, which avoids regex backtracking.
_ASSEMBLED_RE = re.compile(
    rf"""(?<![\w$])[\w$]+\s*=\s*\[\s*(?P<parts>{_ELEMENT}(?:\s*,\s*{_ELEMENT})*)\s*,?\s*\]
        \s*(?:,|;\s*return\b)\s*
        \[\s*(?P<order>{_INDEX}(?:\s*,\s*{_INDEX})*)\s*,?\s*\]\s*\.map\(
        [^;]{{0,120}}?parseInt\([^;]{{0,120}}?\.join\(\s*(?:""|''|``)\s*\)""",
    re.X,
)
# Older / alternative form: a literal next to the key.
_LITERAL_RE = re.compile(
    r"""["'`]?authCode["'`]?\s*[:=]\s*["'`]([0-9a-fA-F]{8,})["'`]"""
)
_ELEMENT_RE = re.compile(_ELEMENT)
_DIGITS_RE = re.compile(r"\d+")

_SCOPE_RE = re.compile(r"""\bscope\s*:\s*(["'])(?P<scope>.+?)\1""")


def find_login_script_url(html: str) -> str:
    """Return the (relative) URL of the login page's main JS bundle."""
    sources: list[str] = _SCRIPT_SRC_RE.findall(html)
    for source in sources:
        if _ACCOUNT_BUNDLE_RE.search(source):
            return source
    if sources:
        return sources[0]
    raise MagisterLoginPageError("Login page contains no script bundle")


def _resolve_fragment(js: str, element: str, use: int) -> str | None:
    """Return the string value of one array element (literal or identifier).

    An identifier with several definitions resolves to the one nearest before
    ``use``, or else to the first one after it.
    """
    if element[0] in "\"'`":
        return element[1:-1]
    definition = re.compile(
        rf"""(?:^|(?<=[,;\s{{(])){re.escape(element)}\s*=\s*
            (?P<quote>["'`])(?P<value>[^"'`\n]*)(?P=quote)""",
        re.X,
    )
    value: str | None = None
    for match in definition.finditer(js):
        if match.start() < use:
            value = match.group("value")
        else:
            return match.group("value") if value is None else value
    return value


def _assemble(js: str, match: re.Match[str]) -> str:
    """Return the code built by one assembly, or ``""`` when it is unusable."""
    elements = _ELEMENT_RE.findall(match.group("parts"))
    code = ""
    for index in map(int, _DIGITS_RE.findall(match.group("order"))):
        if index >= len(elements):
            return ""
        fragment = _resolve_fragment(js, elements[index], match.start())
        if fragment is None:
            return ""
        code += fragment
    return code


def extract_auth_code(js: str) -> str:
    """Extract the current ``authCode`` from the login JavaScript bundle."""
    key = js.find("authCode")
    matches = list(_ASSEMBLED_RE.finditer(js))
    # Prefer the assembly closest after the "authCode" key name.
    match = next((m for m in matches if m.start() >= key >= 0), None) or (
        matches[0] if matches else None
    )
    if match and (code := _assemble(js, match)):
        return code
    literal = _LITERAL_RE.search(js)
    if literal:
        return str(literal.group(1))
    raise MagisterLoginPageError("Could not extract authCode from the login bundle")


def parse_oidc_scope(oidc_config_js: str) -> str:
    """Return the OIDC scope string from the tenant's ``oidc_config.js``."""
    match = _SCOPE_RE.search(oidc_config_js)
    if match:
        return " ".join(str(match.group("scope")).split())
    return DEFAULT_SCOPE


def parse_login_url(url: str) -> tuple[str, str] | None:
    """Return ``(sessionId, returnUrl)`` of a ``/account/login`` URL, else ``None``."""
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.netloc != "accounts.magister.net"
        or parts.path.lower() != "/account/login"
    ):
        return None
    query = parse_qs(parts.query)
    session_id = query.get("sessionId", [""])[0]
    return_url = query.get("returnUrl", [""])[0]
    if not session_id or not return_url:
        return None
    return session_id, return_url
