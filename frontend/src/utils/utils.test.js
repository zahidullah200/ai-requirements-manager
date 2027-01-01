import { describe, expect, it } from "vitest";
import { errorMessage } from "../api/client";
import { describeActivity } from "./activity";
import {
  actorDiagram,
  architectureDiagram,
  databaseDiagram,
  flowDiagram,
  listRelationships,
} from "./diagrams";
import { fileName, plainText } from "./format";
import { buildProjectPdf } from "./pdf";
import { filterRequirements, groupIssues } from "./requirements";
import { putTable, removeTable } from "./tables";

const requirements = [
  { id: 1, code: "FR-01", title: "Borrow a book", kind: "functional", status: "accepted", depends_on: [] },
  { id: 2, code: "FR-02", title: "Return a book", kind: "functional", status: "pending", depends_on: ["FR-01"] },
  { id: 3, code: "NFR-01", title: "Uses HTTPS", kind: "non_functional", status: "pending", depends_on: [] },
];
const ids = (filters) => filterRequirements(requirements, filters).map((item) => item.id);

describe("filterRequirements", () => {
  it("returns everything without filters", () => expect(ids({})).toEqual([1, 2, 3]));
  it("searches code and title", () => {
    expect(ids({ search: " RETURN " })).toEqual([2]);
    expect(ids({ search: "nfr" })).toEqual([3]);
  });
  it("combines filters", () =>
    expect(ids({ kind: "functional", status: "pending" })).toEqual([2]));
  it("limits to the given ids", () => expect(ids({ onlyIds: new Set([3]) })).toEqual([3]));
});

it("groups issues by requirement", () => {
  const groups = groupIssues([
    { requirement: 1, rule: "vague" },
    { requirement: 2, rule: "short" },
    { requirement: 1, rule: "cycle" },
  ]);
  expect(groups.get(1).map((issue) => issue.rule)).toEqual(["vague", "cycle"]);
});

describe("describeActivity", () => {
  it("shows old and new values", () => {
    const entry = {
      action: "requirement_updated",
      target: "FR-01",
      changes: { status: ["pending", "accepted"], depends_on: ["", "FR-02"] },
    };
    expect(describeActivity(entry)).toBe(
      "changed FR-01: status from “pending” to “accepted”, dependencies from nothing to “FR-02”",
    );
  });
});

describe("errorMessage", () => {
  it("uses the first message from the API", () => {
    const error = { response: { status: 400, data: { code: ["Already used."] } } };
    expect(errorMessage(error)).toBe("Already used.");
  });
  it("explains a server that is not running", () => {
    expect(errorMessage({})).toMatch(/cannot be reached/);
  });
});

it("cleans old Markdown marks", () => {
  expect(plainText("**Bold** text\n---\n\nNext")).toBe("Bold text\nNext");
});

it("builds safe file names", () => {
  expect(fileName("School: 2nd / new!", "pdf")).toBe("school-2nd-new-requirements.pdf");
  expect(fileName("مکتب", "pdf")).toBe("project-requirements.pdf");
});

describe("buildProjectPdf", () => {
  const project = { name: "Library", introduction: "", overview: "", is_sample: false };

  it("continues a long list on new pages", () => {
    const many = Array.from({ length: 80 }, (_, id) => ({ ...requirements[0], id }));
    const pdf = buildProjectPdf({ ...project, requirements: many });
    expect(pdf.getNumberOfPages()).toBeGreaterThan(1);
  });
  it("names the saved version and its date", () => {
    const options = { version: 3, date: "2027-01-01T12:00:00Z" };
    const text = buildProjectPdf({ ...project, requirements }, options).output();
    expect(text).toContain("Version 3, All requirements, Jan 1, 2027");
  });
  it("can leave out requirements that are not accepted", () => {
    const text = buildProjectPdf({ ...project, requirements }, { acceptedOnly: true }).output();
    expect(text).toContain("FR-01");
    expect(text).not.toContain("FR-02");
  });
});

const column = (name, values = {}) => ({
  name,
  type: "integer",
  primary_key: false,
  unique: false,
  nullable: false,
  references: "",
  ...values,
});
const id = column("id", { primary_key: true });
const design = {
  summary: "People borrow books.",
  actors: [{ name: 'The "boss"; end', description: "" }],
  use_cases: [{ name: "Lend <b>books</b>", actors: ['The "boss"; end'], requirements: [] }],
  components: [
    { name: "API", kind: "service", description: "", uses: ["Database"] },
    { name: "Database", kind: "database", description: "", uses: [] },
  ],
  flow: [{ source: 'The "boss"; end', target: "API", message: "Asks; #1" }],
  tables: [
    { name: "users", description: "People", columns: [id] },
    {
      name: "loans",
      description: "",
      columns: [
        id,
        column("user_id", { references: "users" }),
        column("fine_id", { references: "users", unique: true, nullable: true }),
      ],
    },
  ],
};

describe("diagrams", () => {
  it("connects actors with use cases and escapes their names", () => {
    const text = actorDiagram(design, "Library");
    expect(text).toContain('a0["The #34;boss#34;#59; end"]:::actor');
    expect(text).toContain("a0 --- u0");
    expect(text).not.toContain("<b>");
  });
  it("connects components and the steps of the flow", () => {
    expect(architectureDiagram(design)).toContain("c0 --> c1");
    expect(flowDiagram(design)).toContain("p0->>p1: Asks#59; #35;1");
  });
  it("draws keys and the kind of each relationship", () => {
    const text = databaseDiagram(design);
    expect(text).toContain("integer id PK");
    expect(text).toContain("integer fine_id FK, UK");
    expect(text).toContain('"users" ||--o{ "loans" : "user_id"');
    expect(text).toContain('"users" |o--o| "loans" : "fine_id"');
    expect(listRelationships(design.tables)).toHaveLength(2);
  });
});

describe("editing tables", () => {
  const references = (tables) => tables.at(-1).columns.map((item) => item.references);

  it("keeps references when a table gets a new name", () => {
    const people = { ...design.tables[0], name: "people" };
    const tables = putTable(design.tables, "users", people);
    expect(tables.map(({ name }) => name)).toEqual(["people", "loans"]);
    expect(references(tables)).toEqual(["", "people", "people"]);
  });
  it("clears references to a deleted table", () => {
    const tables = removeTable(design.tables, "users");
    expect(tables).toHaveLength(1);
    expect(references(tables)).toEqual(["", "", ""]);
  });
});

it("adds the design to the PDF", () => {
  const project = { name: "Library", introduction: "", overview: "", requirements };
  const text = buildProjectPdf({ ...project, design: { ...design, is_sample: true } }).output();
  expect(text).toContain("People borrow books.");
  expect(text).toContain("Refers to users, Unique");
  expect(text).toContain("Sample content from demo mode");
});
