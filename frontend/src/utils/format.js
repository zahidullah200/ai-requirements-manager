export const formatDate = (value) =>
  new Date(value).toLocaleDateString("en", { day: "numeric", month: "short", year: "numeric" });

export const formatDateTime = (value) =>
  new Date(value).toLocaleString("en", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });

/** Remove the Markdown marks that older AI answers were saved with. */
export const plainText = (text) =>
  text
    .replaceAll("**", "")
    .replace(/^\s*-{3,}\s*$/gm, "")
    .replace(/\n{2,}/g, "\n")
    .trim();

export const fileName = (name, extension) => {
  const slug = name
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  return `${slug || "project"}-requirements.${extension}`;
};
