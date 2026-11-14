"use strict";

const $ = id => document.getElementById(id);
const text = (tag, className, value) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.textContent = value == null ? "" : String(value);
  return node;
};
const clear = node => node.replaceChildren();
const formatDate = value => value ? new Intl.DateTimeFormat(undefined, {dateStyle:"medium", timeStyle:"short"}).format(new Date(value)) : "Not recorded";
const outcomeLabel = value => ({found:"Profile observed",not_found:"Not found",blocked:"Blocked",error:"Error",inconclusive:"Inconclusive"}[value] || value);
let latestReport = null;
let shownReport = null;
let versions = [];

async function api(path) {
  const response = await fetch(path, {credentials:"same-origin", headers:{"Accept":"application/json"}});
  if (!response.ok) {
    const error = new Error(`Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

function showError(error) {
  $("loading").hidden = true;
  $("report").hidden = true;
  $("error").hidden = false;
  const unavailable = error.status === 401 || error.status === 410;
  $("error-title").textContent = unavailable ? "Access expired, revoked, or missing." : "The case file could not be loaded.";
  $("error-detail").textContent = unavailable
    ? "Request a new private link from the person who delivered this report. Revocation and deletion are separate operations."
    : "No report content was displayed. Check your connection and try again; repeated failures can be sent to support without sharing evidence.";
}

function sourceLink(url) {
  if (!url) return null;
  try {
    const parsed = new URL(url);
    if (!["https:", "http:"].includes(parsed.protocol)) return null;
    const anchor = text("a", "source", "Inspect public source ↗");
    anchor.href = parsed.href;
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer nofollow";
    return anchor;
  } catch (_) { return null; }
}

function renderOverview(report) {
  $("case-reference").textContent = report.case.reference;
  $("case-title").textContent = report.case.submitted_query;
  $("scan-state").textContent = report.scan_run.state.toUpperCase();
  $("query-context").textContent = report.scan_run.query === report.case.submitted_query
    ? "A dated public-account snapshot for the submitted query."
    : `Submitted as ${report.case.query_type}; the username check used the derived candidate ${report.scan_run.query}.`;
  $("report-version").textContent = `v${report.report_version.version} / ${report.schema_version}`;
  $("scan-date").textContent = formatDate(report.scan_run.completed_at || report.scan_run.started_at);
  $("scan-profile").textContent = report.scan_run.profile;
  $("query-type").textContent = report.case.query_type;
  $("count-found").textContent = report.summary.found_profiles;
  $("count-resolved").textContent = `${report.summary.resolved_checks} / ${report.summary.selected_checks}`;
  $("count-unresolved").textContent = report.summary.unresolved_checks;
  $("count-attempted").textContent = `${report.summary.attempted_checks} / ${report.summary.selected_checks}`;
  $("partial-banner").hidden = !["partial", "cancelled", "failed"].includes(report.scan_run.state);
  $("partial-banner").textContent = `This report is ${report.scan_run.state}: ${report.summary.skipped_checks} selected checks were not attempted. Unresolved coverage is listed explicitly and is not presented as complete.`;
  clear($("limitations"));
  report.limitations.forEach(value => $("limitations").append(text("li", "", value)));
  $("download-version").textContent = `v${report.report_version.version}`;
  $("footer-version").textContent = `REPORT ${report.report_version.id} / VERSION ${report.report_version.version}`;
  document.querySelectorAll(".download").forEach(anchor => {
    const path = anchor.getAttribute("href").split("?")[0];
    anchor.href = `${path}?version=${encodeURIComponent(report.report_version.id)}`;
  });
}

function renderLeads(report) {
  clear($("leads"));
  report.leads.forEach(lead => {
    const node = text("div", "lead");
    node.append(text("strong", "", lead.value), text("p", "", lead.label));
    $("leads").append(node);
  });
}

function findingCard(finding, check) {
  const card = text("details", "finding");
  const summary = document.createElement("summary");
  const heading = document.createElement("div");
  heading.append(text("div", "finding-title", finding.site));
  const meta = text("div", "finding-meta");
  meta.append(text("span", "tag tag-found", finding.evidence_label), text("span", "", finding.category), text("span", "", finding.review_status.replaceAll("_", " ")));
  heading.append(meta);
  summary.append(heading);
  card.append(summary);
  const body = text("div", "evidence-body");
  const details = document.createElement("dl");
  const fields = [
    ["Evidence ID", check.id], ["Collected (UTC)", check.collected_at],
    ["Outcome", outcomeLabel(check.outcome)], ["Detection reason", check.reason],
    ["HTTP status", check.http_status || "Not recorded"], ["Evidence SHA-256", check.evidence_hash || "Not recorded"],
  ];
  fields.forEach(([label, value]) => { details.append(text("dt", "", label), text("dd", "", value)); });
  body.append(details);
  if (check.evidence_excerpt) body.append(text("p", "", check.evidence_excerpt));
  const link = sourceLink(finding.profile_url);
  if (link) body.append(link);
  check.observations.forEach(observation => {
    const item = text("div", "observation");
    item.append(text("p", "", `${observation.adapter || "scanner"} ${observation.adapter_version || ""}: ${outcomeLabel(observation.outcome)}`), text("p", "record-meta", observation.reason || "No reason recorded"));
    body.append(item);
  });
  card.append(body);
  return card;
}

function renderFindings() {
  const query = $("filter-search").value.trim().toLowerCase();
  const category = $("filter-category").value;
  const review = $("filter-review").value;
  const sort = $("filter-sort").value;
  const byId = new Map(shownReport.checks.map(check => [check.id, check]));
  const findings = shownReport.findings.filter(finding => {
    const check = byId.get(finding.evidence_ids[0]);
    const haystack = `${finding.site} ${finding.category} ${check.reason} ${check.evidence_excerpt}`.toLowerCase();
    return (!query || haystack.includes(query)) && (!category || finding.category === category) && (!review || finding.review_status === review);
  });
  findings.sort((a, b) => {
    if (sort === "date") return (byId.get(b.evidence_ids[0]).collected_at || "").localeCompare(byId.get(a.evidence_ids[0]).collected_at || "");
    if (sort === "category") return a.category.localeCompare(b.category) || a.site.localeCompare(b.site);
    return a.site.localeCompare(b.site);
  });
  clear($("findings-list"));
  findings.forEach(finding => $("findings-list").append(findingCard(finding, byId.get(finding.evidence_ids[0]))));
  $("findings-empty").hidden = findings.length > 0;
}

function renderConnections(report) {
  const byId = new Map(report.checks.map(check => [check.id, check]));
  clear($("relationships"));
  report.relationships.forEach(relationship => {
    const source = byId.get(relationship.source_check_id);
    const target = byId.get(relationship.target_check_id);
    const node = text("article", "record");
    node.append(text("p", "", `${source ? source.site : relationship.source_check_id} ↔ ${target ? target.site : relationship.target_check_id}`));
    const meta = text("div", "record-meta");
    meta.append(text("span", relationship.tentative ? "tag tag-tentative" : "tag", relationship.tentative ? "TENTATIVE SIMILARITY" : "EXPLICIT LINK"), text("span", "", relationship.type.replaceAll("_", " ")));
    node.append(meta, text("p", "", relationship.label), text("p", "record-meta", `Evidence: ${relationship.evidence_ids.join(", ")}`));
    $("relationships").append(node);
  });
  $("relationships-empty").hidden = report.relationships.length > 0;
}

function renderUnresolved(report) {
  clear($("unresolved-list"));
  report.unresolved_checks.forEach(check => {
    const node = text("article", "record");
    node.append(text("strong", "", check.site));
    const meta = text("div", "record-meta");
    meta.append(text("span", "tag", outcomeLabel(check.outcome)), text("span", "", check.attempted ? "Attempted" : `Skipped: ${check.skip_reason}`));
    node.append(meta, text("p", "", check.reason || "No resolved account outcome was available."), text("p", "record-meta", `Evidence ID: ${check.id}`));
    $("unresolved-list").append(node);
  });
  $("unresolved-empty").hidden = report.unresolved_checks.length > 0;
}

function renderCoverage(report) {
  $("coverage-summary").textContent = `${report.summary.attempted_checks} of ${report.summary.selected_checks} selected checks were attempted. Counts refer to site checks; ${report.summary.found_profiles} found outcomes correspond to observed public profiles.`;
  clear($("outcome-definitions"));
  Object.entries(report.methodology.outcome_definitions).forEach(([name, definition]) => $("outcome-definitions").append(text("dt", "", outcomeLabel(name)), text("dd", "", definition)));
  $("hash-explainer").textContent = report.limitations.find(value => value.includes("Evidence hashes")) || "Evidence hashes detect stored-content changes only.";
  clear($("adapters"));
  $("adapters").append(text("div", "", `Site selection SHA-256: ${report.scan_run.site_definition_sha256 || "Not recorded"}`));
  Object.entries(report.scan_run.adapters).forEach(([name, adapter]) => $("adapters").append(text("div", "", `${name} ${adapter.version} / rules ${adapter.rules_hash || "not recorded"}`)));
  clear($("coverage-rows"));
  report.checks.forEach(check => {
    const row = document.createElement("tr");
    [check.site + (check.experimental ? " (experimental)" : ""), outcomeLabel(check.outcome), check.attempted ? "Yes" : `No — ${check.skip_reason}`, check.collected_at, check.reason].forEach(value => row.append(text("td", "", value)));
    $("coverage-rows").append(row);
  });
}

function renderComparison(comparison) {
  clear($("comparison"));
  const labels = {newly_observed_profile:"Newly observed profile",still_observed:"Still observed",public_field_changed:"Public field changed",previously_observed_now_unresolved:"Previously observed; now unresolved",profile_now_explicitly_reported_absent:"Now explicitly reported absent",outcome_changed:"Outcome changed",not_checked_in_current_version:"Not checked in latest version"};
  comparison.changes.forEach(change => {
    const node = text("article", "record");
    node.append(text("strong", "", change.site), text("p", "", labels[change.type] || change.type), text("p", "record-meta", `${change.previous_outcome || "not checked"} → ${change.current_outcome || "not checked"}`));
    $("comparison").append(node);
  });
  $("comparison").append(text("p", "record-meta", comparison.identity_notice));
}

function render(report) {
  shownReport = report;
  const selectedCategory = $("filter-category").value;
  const categories = [...new Set(report.findings.map(finding => finding.category))].sort();
  clear($("filter-category"));
  $("filter-category").append(text("option", "", "All categories"));
  categories.forEach(category => $("filter-category").append(text("option", "", category)));
  $("filter-category").value = selectedCategory;
  renderOverview(report);
  renderLeads(report);
  renderFindings();
  renderConnections(report);
  renderUnresolved(report);
  renderCoverage(report);
  clear($("comparison"));
  $("loading").hidden = true;
  $("error").hidden = true;
  $("report").hidden = false;
}

async function loadLatest() {
  $("loading").hidden = false;
  $("error").hidden = true;
  try {
    latestReport = await api("/api/case");
    const history = await api("/api/case/history");
    versions = history.versions;
    const select = $("version-select");
    clear(select);
    versions.slice().reverse().forEach(version => {
      const option = text("option", "", `v${version.version} — ${formatDate(version.created_at)} — ${version.state}`);
      option.value = version.id;
      select.append(option);
    });
    select.value = latestReport.report_version.id;
    $("history-controls").hidden = versions.length < 2;
    $("history-empty").hidden = versions.length > 1;
    $("compare").hidden = versions.length < 2;
    render(latestReport);
  } catch (error) { showError(error); }
}

["filter-search", "filter-category", "filter-review", "filter-sort"].forEach(id => $(id).addEventListener("input", renderFindings));
$("filter-category").addEventListener("change", renderFindings);
$("retry").addEventListener("click", loadLatest);
$("version-select").addEventListener("change", async event => {
  try { render(await api(`/api/case/versions/${encodeURIComponent(event.target.value)}`)); }
  catch (error) { showError(error); }
});
$("compare").addEventListener("click", async () => {
  try { renderComparison(await api(`/api/case/compare/${encodeURIComponent($("version-select").value)}`)); }
  catch (error) { showError(error); }
});
$("logout").addEventListener("click", async () => {
  try { await fetch("/api/case/logout", {method:"POST", credentials:"same-origin"}); }
  finally { location.href = "https://lodgeosint.com/"; }
});

loadLatest();
