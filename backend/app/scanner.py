"""Scanner execution contract: bounded, cancellable, and evidence-oriented."""
import asyncio
import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit

from .outcomes import normalize_observation, reconcile_observations


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_source_url(value):
    """Keep only public-link components needed to inspect a source."""
    try:
        parts = urlsplit(str(value or ""))
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return ""
        host = parts.hostname.encode("idna").decode("ascii")
        if parts.port:
            host += f":{parts.port}"
        return urlunsplit((parts.scheme, host, parts.path[:1000], "", ""))
    except (ValueError, UnicodeError):
        return ""


def evidence_hash(value):
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class SiteSpec:
    name: str
    category: str
    destination: str = ""
    adapters: tuple = ()
    experimental: bool = False


@dataclass
class ScanBudget:
    seconds: float
    max_requests: int
    should_cancel: object = None
    started_at: float = field(default_factory=time.monotonic)
    requests: int = 0

    @property
    def remaining(self):
        return max(0, self.seconds - (time.monotonic() - self.started_at))

    @property
    def cancelled(self):
        return bool(self.should_cancel and self.should_cancel())

    def reserve_request(self):
        if self.requests >= self.max_requests:
            return False
        self.requests += 1
        return True


class ScanRunner:
    def __init__(self, adapters, concurrency=8, per_destination=2, max_retries=1):
        if not isinstance(adapters, dict):
            adapters = {adapters.name: adapters}
        if not adapters:
            raise ValueError("at least one scanner adapter is required")
        self.adapters = adapters
        self._semaphore = asyncio.Semaphore(concurrency)
        self._per_destination_limit = per_destination
        self._destination_semaphores = {}
        self._max_retries = max_retries
        self._failures = {}
        self._cooldown_until = {}

    async def run(self, sites, username, budget):
        tasks = [asyncio.create_task(self._one(site, username, budget)) for site in sites]
        try:
            return list(await asyncio.gather(*tasks))
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    def _unattempted(self, site, reason):
        return {
            "id": str(uuid.uuid4()), "site": site.name, "category": site.category,
            "outcome": "inconclusive", "reason": reason, "attempted": False,
            "skip_reason": reason, "requested_url": "", "final_url": "",
            "http_status": None, "evidence_excerpt": "", "collected_at": utc_now(),
            "review_status": "unreviewed", "observations": [], "experimental": site.experimental,
        }

    async def _one(self, site, username, budget):
        if budget.cancelled:
            return self._unattempted(site, "cancelled")
        if budget.remaining <= 0:
            return self._unattempted(site, "job_budget_exhausted")
        if self._cooldown_until.get(site.destination or site.name, 0) > time.monotonic():
            return self._unattempted(site, "site_circuit_open")
        async with self._semaphore:
            destination = site.destination or site.name
            semaphore = self._destination_semaphores.setdefault(
                destination, asyncio.Semaphore(self._per_destination_limit))
            async with semaphore:
                if budget.cancelled:
                    return self._unattempted(site, "cancelled")
                if budget.remaining <= 0 or budget.requests >= budget.max_requests:
                    return self._unattempted(site, "job_budget_exhausted")
                try:
                    return await asyncio.wait_for(
                        self._observe(site, username, budget), timeout=budget.remaining)
                except (asyncio.TimeoutError, asyncio.CancelledError):
                    return self._unattempted(site, "job_budget_exhausted")

    async def _observe(self, site, username, budget):
        selected = site.adapters or (next(iter(self.adapters)),)
        observations = []
        requested_url = ""
        final_url = ""
        for adapter_name in selected:
            adapter = self.adapters[adapter_name]
            observation = None
            for attempt in range(self._max_retries + 1):
                if budget.cancelled or not budget.reserve_request():
                    break
                try:
                    raw = await asyncio.wait_for(
                        adapter.check(site, username, budget.remaining),
                        timeout=budget.remaining)
                    observation = dict(raw)
                    normalized = normalize_observation(
                        observation.get("adapter_status", ""),
                        observation.get("reason", ""),
                        observation.get("http_status"),
                        observation.get("requested_url", ""),
                        observation.get("final_url", ""),
                        observation.get("evidence_excerpt", ""),
                        observation.get("positive_profile", False),
                        observation.get("response_format", "expected"),
                    )
                    observation.update(normalized)
                    requested_url = safe_source_url(observation.get("requested_url")) or requested_url
                    final_url = safe_source_url(observation.get("final_url")) or final_url
                    if observation["outcome"] != "error" or attempt == self._max_retries:
                        break
                    retry_after = min(float(observation.get("retry_after") or 0), 5)
                    if retry_after:
                        await asyncio.sleep(min(retry_after, budget.remaining))
                except asyncio.TimeoutError:
                    observation = {"outcome": "error", "reason": "The check timed out."}
                    break
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    observation = {"outcome": "error",
                                   "reason": f"Adapter {type(exc).__name__}; no account conclusion."}
            if observation is not None:
                observation.update({
                    "adapter": adapter.name, "adapter_version": adapter.version,
                    "rules_hash": adapter.rules_hash,
                })
                observations.append(observation)
        resolved = reconcile_observations(observations)
        destination = site.destination or site.name
        if resolved["outcome"] in ("blocked", "error"):
            self._failures[destination] = self._failures.get(destination, 0) + 1
            if self._failures[destination] >= 2:
                self._cooldown_until[destination] = time.monotonic() + 60
        else:
            self._failures[destination] = 0
            self._cooldown_until.pop(destination, None)
        collected_at = utc_now()
        excerpt = " ".join(str(observations[0].get("evidence_excerpt", "")).split())[:500] \
            if observations else ""
        check = {
            "id": str(uuid.uuid4()), "site": site.name, "category": site.category,
            "outcome": resolved["outcome"], "reason": resolved["reason"],
            "review_status": resolved["review_status"], "observations": observations,
            "attempted": bool(observations), "skip_reason": "" if observations else "no_observation",
            "requested_url": requested_url, "final_url": final_url,
            "http_status": observations[0].get("http_status") if observations else None,
            "evidence_excerpt": excerpt, "collected_at": collected_at,
            "experimental": site.experimental,
        }
        if observations:
            check.update({
                "adapter": observations[0]["adapter"],
                "adapter_version": observations[0]["adapter_version"],
                "rules_hash": observations[0]["rules_hash"],
            })
        check["evidence_hash"] = evidence_hash({
            "site": check["site"], "outcome": check["outcome"],
            "requested_url": requested_url, "final_url": final_url,
            "http_status": check["http_status"], "excerpt": excerpt,
            "observations": observations, "collected_at": collected_at,
        })
        return check
