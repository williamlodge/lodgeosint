"""Normalized public-profile outcomes, kept separate from identity and review."""
from urllib.parse import urlparse

OUTCOMES = ("found", "not_found", "blocked", "error", "inconclusive")

_CHALLENGE_MARKERS = (
    "cf-chl", "cf_challenge", "challenge-platform", "g-recaptcha",
    "h-captcha", "captcha-form", "complete the captcha",
    "verify you are human", "checking your browser", "<title>just a moment",
)
_ABSENCE_MARKERS = (
    "page isn't available", "page not found", "user not found",
    "profile not found", "account not found", "user may not exist",
    "this account doesn't exist", "this user doesn't exist",
)
_LOGIN_PARTS = ("/login", "/signin", "/sign-in", "/accounts/login", "/auth/login")


def _contains_any(value, markers):
    text = (value or "").lower()
    return any(marker in text for marker in markers)


def _same_registrable_domain(first, second):
    def registered(host):
        labels = host.split(".")
        suffixes = ("co.uk", "org.uk", "com.au", "net.au", "co.nz")
        size = 3 if len(labels) >= 3 and ".".join(labels[-2:]) in suffixes else 2
        return ".".join(labels[-size:])
    return bool(first and second and registered(first) == registered(second))


def normalize_observation(adapter_status="", reason="", http_status=None,
                          requested_url="", final_url="", body_excerpt="",
                          positive_profile=False, response_format="expected",
                          absence_signatures=None):
    """Convert one adapter observation without turning weak signals into negatives."""
    body = str(body_excerpt or "")
    status = str(adapter_status or "").strip().lower()
    requested_host = urlparse(requested_url).hostname or ""
    final_host = urlparse(final_url).hostname or ""
    requested_host = requested_host.lower()
    final_host = final_host.lower()
    final_path = urlparse(final_url).path.lower() if final_url else ""
    auth_subdomain = final_host.startswith(("login.", "accounts.", "auth."))
    login_wall = bool(final_url and _same_registrable_domain(requested_host, final_host)
                      and (auth_subdomain or any(part in final_path for part in _LOGIN_PARTS)))

    if http_status == 429 or _contains_any(body, _CHALLENGE_MARKERS):
        return {"outcome": "blocked", "reason": "Rate limit or anti-bot challenge observed."}
    if status in ("blocked", "rate limited", "rate_limited"):
        return {"outcome": "blocked", "reason": reason or "The destination blocked the check."}
    absence_markers = _ABSENCE_MARKERS if absence_signatures is None else absence_signatures
    if _contains_any(body, absence_markers):
        if positive_profile:
            return {"outcome": "inconclusive",
                    "reason": "Missing-account text conflicts with positive profile indicators."}
        return {"outcome": "not_found", "reason": "Explicit missing-account signature observed."}
    if login_wall:
        return {"outcome": "inconclusive", "reason": "Request redirected to an authentication wall."}
    if http_status in (401, 403, 407, 451):
        return {"outcome": "blocked", "reason": f"Access blocked by HTTP {http_status}."}
    if http_status in (408, 504) or _contains_any(reason, ("timeout", "timed out")):
        return {"outcome": "error", "reason": "The check timed out; no account conclusion."}
    if http_status is not None and http_status >= 500:
        return {"outcome": "error", "reason": f"Destination returned HTTP {http_status}."}
    if response_format != "expected":
        return {"outcome": "inconclusive", "reason": "Response format was not recognized."}
    if status in ("not found", "not_found") or http_status == 404:
        return {"outcome": "not_found", "reason": reason or "Explicit not-found response."}
    if status in ("blocked", "rate limited", "rate_limited"):
        return {"outcome": "blocked", "reason": reason or "The destination blocked the check."}
    if status in ("error", "crash"):
        return {"outcome": "error", "reason": reason or "The adapter reported an error."}
    if status == "found":
        if positive_profile:
            return {"outcome": "found", "reason": reason or "Positive profile indicators observed."}
        return {"outcome": "inconclusive",
                "reason": "HTTP success without positive profile indicators is not proof."}
    return {"outcome": "inconclusive", "reason": reason or "The adapter returned an ambiguous result."}


def reconcile_observations(observations):
    """Retain every observation and resolve disagreement conservatively."""
    retained = [dict(observation) for observation in observations]
    if not retained:
        return {"outcome": "inconclusive", "reason": "No observation was returned.",
                "review_status": "needs_review", "observations": []}
    outcomes = {observation["outcome"] for observation in retained}
    if "found" in outcomes and "not_found" in outcomes:
        outcome, reason, review = (
            "inconclusive", "Scanner observations disagree; human review is required.", "needs_review")
    elif "found" in outcomes:
        outcome, reason, review = (
            "found", "Profile indicators observed; unresolved secondary checks are retained.", "unreviewed")
    elif "not_found" in outcomes:
        outcome, reason, review = (
            "not_found", "Explicit not-found response observed; unresolved checks are retained.", "unreviewed")
    elif "blocked" in outcomes:
        outcome, reason, review = "blocked", "At least one check was blocked or rate limited.", "unreviewed"
    elif "error" in outcomes:
        outcome, reason, review = "error", "No resolved observation; at least one check errored.", "unreviewed"
    else:
        outcome, reason, review = "inconclusive", "Available observations are ambiguous.", "needs_review"
    return {"outcome": outcome, "reason": reason, "review_status": review,
            "observations": retained}
