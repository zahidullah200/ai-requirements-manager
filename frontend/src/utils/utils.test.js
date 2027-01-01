import { describe, expect, it } from "vitest";
import { errorMessage } from "../api/client";
import { describeActivity } from "./activity";
import { fileName, plainText } from "./format";
import { buildProjectPdf } from "./pdf";
import { filterRequirements, groupIssues } from "./requirements";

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
