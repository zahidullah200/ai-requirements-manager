const SENTENCES = {
  project_created: () => "created the project",
  project_updated: ({ changes }) => `edited the ${Object.keys(changes).join(", ")}`,
  requirement_added: ({ target }) => `added ${target}`,
  requirement_updated: ({ target, changes }) => `changed ${target}: ${describeChanges(changes)}`,
  requirement_deleted: ({ target }) => `deleted ${target}`,
  requirements_reviewed: ({ target, changes }) => `marked ${target} as ${changes.status[1]}`,
  commented: ({ target }) => `commented on ${target}`,
  version_saved: ({ target }) => `saved ${target}`,
  design_created: () => "created the system design",
  design_updated: ({ target }) => `changed the database tables ${target}`,
  member_added: ({ target }) => `added ${target} to the team`,
  member_updated: ({ target, changes }) => `made ${target} ${changes.role[1]}`,
  member_removed: ({ target }) => `removed ${target} from the team`,
};

const LABELS = { depends_on: "dependencies" };
const show = (value) => (value ? `“${value}”` : "nothing");

/** { priority: ["Low", "High"] } becomes “priority from “Low” to “High””. */
export function describeChanges(changes) {
  return Object.entries(changes)
    .map(([field, [before, after]]) => `${LABELS[field] ?? field} from ${show(before)} to ${show(after)}`)
    .join(", ");
}

/** Turn one history entry from the API into a sentence without its subject. */
export const describeActivity = (entry) => SENTENCES[entry.action]?.(entry) ?? entry.action;
