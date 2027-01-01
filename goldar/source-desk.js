"use strict";

const view = Object.fromEntries([
  "refresh", "freshness", "last-success", "last-attempt", "retry", "notice",
  "record-count", "origin", "empty", "empty-title", "empty-detail",
  "intake-command", "releases", "more",
].map(id => [id, document.getElementById(id)]));

const freshnessLabels = {
  fresh: ["Up to date", "ok"],
  stale: ["Stale", "warning"],
  unchecked: ["Unchecked", "neutral"],
  clock_check: ["Check system clock", "warning"],
};
const attemptLabels = {
  running: "In progress",
  succeeded: "Succeeded",
  failed: "Failed",
  interrupted: "Interrupted",
};
const failedReasons = {
  source_timeout: "The Fed request timed out.",
  source_unavailable: "The Fed feed was unavailable.",
  upstream_http: "The Fed feed returned an unsuccessful response.",
  storage_unavailable: "The batch could not be saved.",
  source_denied: "Source permission needs review.",
  lease_expired: "The last intake stopped before completing.",
};

let nextCursor = null;
let busy = false;
let rendered = false;

function utc(value) {
  return value ? value.replace("T", " ").replace(/(?:\.\d+)?Z$/, " UTC") : "Unknown";
}

function retryLabel(retry) {
  const labels = {
    ready: "Ready for manual intake",
    cooldown: "After " + utc(retry.next_at),
    running: "Wait for current intake",
    grant_review: "Source permission needs review",
    unknown: "Retry timing unavailable",
  };
  return labels[retry.state] || labels.unknown;
}

function reportSource(source) {
  const [label, tone] = freshnessLabels[source.freshness];
  view.freshness.textContent = label;
  view.freshness.dataset.tone = tone;
  view["last-success"].textContent = source.last_success_at ? utc(source.last_success_at) : "No saved check";
  const attempt = source.last_attempt;
  view["last-attempt"].textContent = attemptLabels[attempt?.state] || "Never run";
  view.retry.textContent = retryLabel(source.retry);
  view.origin.textContent = source.mode === "saved_live" ? "Saved live data" : "Empty store";
  view["record-count"].textContent = new Intl.NumberFormat().format(source.item_count) +
    (source.item_count === 1 ? " unique release" : " unique releases");
  let notice = "";
  if (attempt?.code === "local_quota" || attempt?.code === "upstream_quota") {
    view["last-attempt"].textContent = "Rate limited";
    notice = "Intake is paused by the source request limit.";
  } else if (attempt?.state === "failed" || attempt?.state === "interrupted") {
    notice = failedReasons[attempt.code] || "The last intake did not complete.";
  }
  if (source.freshness === "stale") {
    notice += (notice ? " " : "") + "The last successful feed check was at least one hour ago.";
  }
  view.notice.textContent = notice;
}

function releaseRow(record) {
  const row = document.createElement("li");
  row.className = "release";
  const heading = document.createElement("h3");
  const link = document.createElement("a");
  link.href = record.canonical_url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = record.title;
  heading.append(link);
  const meta = document.createElement("p");
  meta.className = "release-meta";
  const published = document.createElement("span");
  published.textContent = "Published " + utc(record.published_at);
  const received = document.createElement("span");
  received.textContent = "Received " + utc(record.received_at);
  const revision = document.createElement("span");
  revision.textContent = "Revision " + record.revision;
  meta.append(published, received, revision);
  row.append(heading, meta);
  return row;
}

async function load(append) {
  if (busy) return;
  busy = true;
  view.refresh.disabled = true;
  view.more.disabled = true;
  try {
    const url = new URL("/sources", window.location.origin);
    if (append && nextCursor) url.searchParams.set("cursor", nextCursor);
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) throw new Error("Source desk request failed");
    const page = await response.json();
    const rows = page.records.map(releaseRow);
    reportSource(page.source);
    if (!append) view.releases.replaceChildren();
    view.releases.append(...rows);
    view.empty.hidden = view.releases.childElementCount !== 0;
    view["empty-title"].textContent = "No saved releases";
    view["empty-detail"].textContent = page.source.last_success_at
      ? "No releases are currently within the local retention window."
      : "Run one intake from PowerShell, then refresh this view.";
    view["intake-command"].hidden = page.source.retry.state === "grant_review";
    nextCursor = page.next_cursor;
    if (append && rows.length) rows[0].querySelector("a").focus();
    view.more.hidden = !nextCursor;
    rendered = true;
  } catch {
    view.notice.textContent = "Saved Fed records are temporarily unavailable. Try refreshing the view.";
    view.freshness.textContent = "Unavailable";
    view.freshness.dataset.tone = "danger";
    view.retry.textContent = "Unavailable";
    if (!rendered) {
      view["record-count"].textContent = "Store unavailable";
      view["empty-title"].textContent = "Saved releases could not be loaded";
      view["empty-detail"].textContent = "Refresh after the local store is available.";
      view["intake-command"].hidden = true;
      view.empty.hidden = false;
    }
  } finally {
    busy = false;
    view.refresh.disabled = false;
    view.more.disabled = false;
  }
}

view.refresh.addEventListener("click", () => load(false));
view.more.addEventListener("click", () => load(true));
load(false);
