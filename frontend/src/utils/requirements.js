/** Keep the requirements that match every filter that is set. */
export function filterRequirements(requirements, { search = "", kind, status, onlyIds }) {
  const query = search.trim().toLowerCase();
  return requirements.filter(
    (item) =>
      (!kind || item.kind === kind) &&
      (!status || item.status === status) &&
      (!onlyIds || onlyIds.has(item.id)) &&
      `${item.code} ${item.title}`.toLowerCase().includes(query),
  );
}

/** Group quality issues by requirement id: Map { 12 => [issue, issue] }. */
export function groupIssues(issues) {
  const groups = new Map();
  for (const issue of issues) {
    groups.set(issue.requirement, [...(groups.get(issue.requirement) ?? []), issue]);
  }
  return groups;
}
