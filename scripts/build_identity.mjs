import {createHash} from "node:crypto";

export function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

// Only allowlisted CI identifiers enter public metadata; never serialise the environment.
export function buildIdentity({env = {}, attemptedAt, generatedAt, policyBytes, scheduleBytes}) {
  const valid = (value, pattern) => typeof value === "string" && pattern.test(value) ? value : null;
  const sourceCommit = valid(env.GITHUB_SHA, /^[a-f0-9]{40}$/i);
  const workflowRunId = valid(env.GITHUB_RUN_ID, /^\d+$/);
  const workflowRunAttempt = valid(env.GITHUB_RUN_ATTEMPT, /^\d+$/);
  if (env.GITHUB_ACTIONS === "true" && (!sourceCommit || !workflowRunId || !workflowRunAttempt))
    throw new Error("Missing GitHub build identity");
  if (![attemptedAt, generatedAt].every(value => typeof value === "string" && Number.isFinite(Date.parse(value))))
    throw new Error("Invalid build timestamps");
  return {schema: 1, sourceCommit, workflowRunId, workflowRunAttempt, generatedAt,
    sourceCheckedAt: attemptedAt, publicationPolicySha256: sha256(policyBytes),
    scheduleSha256: sha256(scheduleBytes)};
}

export function editionManifest(identity, asset, html) {
  if (!/^ireland-guide-\d+-\d+\.html$/.test(asset)) throw new Error("Invalid edition asset name");
  return {...identity, downloadableEdition: {name: asset, sha256: sha256(html)}};
}
