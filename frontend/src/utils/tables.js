/** Add a table, or replace the one called `oldName` and keep references to it working. */
export function putTable(tables, oldName, table) {
  if (!oldName) return [...tables, table];
  return tables
    .map((item) => (item.name === oldName ? table : item))
    .map((item) => changeReferences(item, oldName, table.name));
}

/** Remove a table. Columns that referred to it stay as plain columns. */
export const removeTable = (tables, name) =>
  tables.filter((item) => item.name !== name).map((item) => changeReferences(item, name, ""));

const changeReferences = (table, from, to) => ({
  ...table,
  columns: table.columns.map((column) =>
    column.references === from ? { ...column, references: to } : column,
  ),
});

/** The rules of a column in words, such as “Refers to users, Optional”. */
export const describeColumn = (column) =>
  [
    column.primary_key && "Primary key",
    column.references && `Refers to ${column.references}`,
    column.unique && "Unique",
    column.nullable && "Optional",
  ]
    .filter(Boolean)
    .join(", ");
