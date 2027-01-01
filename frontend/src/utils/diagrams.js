/**
 * Turn a system design into Mermaid text, which Mermaid then draws.
 * Nodes get short ids such as a0, so a name can contain any character.
 */

/** Write characters that mean something in Mermaid as codes, such as #quot;. */
const label = (text) =>
  text.replace(/["#<>&;`\\]/g, (character) => `#${character.charCodeAt(0)};`).replace(/\s+/g, " ");

const STYLES = [
  "classDef actor fill:#fdf1d8,stroke:#8f5b00,color:#1b1c33",
  "classDef client fill:#eeeefb,stroke:#3a39a8,color:#1b1c33",
  "classDef service fill:#3a39a8,stroke:#15145e,color:#ffffff",
  "classDef database fill:#e3f4eb,stroke:#1b7a4b,color:#1b1c33",
  "classDef storage fill:#e3f4eb,stroke:#1b7a4b,color:#1b1c33",
  "classDef external fill:#ffffff,stroke:#5b5e78,color:#1b1c33,stroke-dasharray:5 4",
].map((line) => `  ${line}`);

const SHAPES = {
  client: ["(", ")"],
  service: ["[", "]"],
  database: ["[(", ")]"],
  storage: ["[(", ")]"],
  external: ["[", "]"],
};

const position = (items) => new Map(items.map(({ name }, index) => [name, index]));

export function actorDiagram({ actors, use_cases: useCases }, systemName) {
  const actorAt = position(actors);
  return [
    "flowchart LR",
    ...actors.map(({ name }, index) => `  a${index}["${label(name)}"]:::actor`),
    `  subgraph system["${label(systemName)}"]`,
    "    direction TB",
    ...useCases.map(({ name }, index) => `    u${index}(["${label(name)}"]):::client`),
    "  end",
    ...useCases.flatMap((item, index) =>
      item.actors.map((actor) => `  a${actorAt.get(actor)} --- u${index}`),
    ),
    ...STYLES,
  ].join("\n");
}

export function architectureDiagram({ components }) {
  const componentAt = position(components);
  return [
    "flowchart LR",
    ...components.map(({ name, kind }, index) => {
      const [open, close] = SHAPES[kind];
      return `  c${index}${open}"${label(name)}"${close}:::${kind}`;
    }),
    ...components.flatMap(({ uses }, index) =>
      uses.map((name) => `  c${index} --> c${componentAt.get(name)}`),
    ),
    ...STYLES,
  ].join("\n");
}

export function flowDiagram({ flow, actors }) {
  const names = [...new Set(flow.flatMap(({ source, target }) => [source, target]))];
  const isActor = new Set(actors.map(({ name }) => name));
  const id = (name) => `p${names.indexOf(name)}`;
  return [
    "sequenceDiagram",
    "  autonumber",
    ...names.map(
      (name) => `  ${isActor.has(name) ? "actor" : "participant"} ${id(name)} as ${label(name)}`,
    ),
    ...flow.map(
      ({ source, target, message }) => `  ${id(source)}->>${id(target)}: ${label(message)}`,
    ),
  ].join("\n");
}

export function databaseDiagram({ tables }) {
  const keys = (column) =>
    [column.primary_key && "PK", column.references && "FK", column.unique && "UK"]
      .filter(Boolean)
      .join(", ");
  return [
    "erDiagram",
    ...tables.flatMap(({ name, columns }) => [
      `  "${name}" {`,
      ...columns.map((column) => `    ${column.type} ${column.name} ${keys(column)}`.trimEnd()),
      "  }",
    ]),
    ...listRelationships(tables).map(
      ({ table, column, target, oneToOne, optional }) =>
        `  "${target}" ${optional ? "|o" : "||"}--${oneToOne ? "o|" : "o{"} "${table}" : "${column}"`,
    ),
  ].join("\n");
}

/** Every reference between two tables, in a form that both people and diagrams can use. */
export const listRelationships = (tables) =>
  tables.flatMap(({ name, columns }) =>
    columns
      .filter((column) => column.references)
      .map((column) => ({
        table: name,
        column: column.name,
        target: column.references,
        oneToOne: column.unique,
        optional: column.nullable,
      })),
  );
