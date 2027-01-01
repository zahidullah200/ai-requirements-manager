import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";
import { fileName, formatDate, plainText } from "./format";

const MARGIN = 18;
const INK = [21, 20, 94];
const BODY = [45, 47, 70];
const MUTED = [110, 113, 135];

/** Build an A4 document with selectable text and tables that continue across pages. */
export function buildProjectPdf(project, { acceptedOnly = false, version, date = new Date() } = {}) {
  const pdf = new jsPDF();
  const width = pdf.internal.pageSize.getWidth();
  const height = pdf.internal.pageSize.getHeight();
  let y = MARGIN + 6;

  const ofKind = (kind) => project.requirements.filter((item) => item.kind === kind);

  const write = (text, { size = 10.5, color = BODY, bold = false, gap = 0 } = {}) => {
    pdf.setFont("helvetica", bold ? "bold" : "normal").setFontSize(size).setTextColor(...color);
    const lineHeight = size * 0.5;
    for (const line of pdf.splitTextToSize(text, width - MARGIN * 2)) {
      if (y > height - MARGIN - 6) {
        pdf.addPage();
        y = MARGIN + 6;
      }
      pdf.text(line, MARGIN, y);
      y += lineHeight;
    }
    y += gap;
  };

  const heading = (text) => {
    if (y > height - 45) {
      pdf.addPage();
      y = MARGIN + 6;
    }
    write(text, { size: 14, color: INK, bold: true, gap: 1.5 });
  };

  const table = (title, requirements, withDependency) => {
    const rows = requirements.filter((item) => !acceptedOnly || item.status === "accepted");
    heading(title);
    if (!rows.length) {
      write("No requirements.", { color: MUTED, gap: 8 });
      return;
    }
    const columns = [
      ["Code", (item) => item.code],
      ["Requirement", (item) => item.title],
      ["Priority", (item) => item.priority],
      ...(withDependency ? [["Depends on", (item) => item.depends_on.join(", ") || "-"]] : []),
      ...(acceptedOnly ? [] : [["Status", (item) => item.status]]),
    ];
    autoTable(pdf, {
      startY: y,
      margin: { left: MARGIN, right: MARGIN, top: MARGIN, bottom: MARGIN + 2 },
      head: [columns.map(([label]) => label)],
      body: rows.map((item) => columns.map(([, read]) => read(item))),
      theme: "striped",
      rowPageBreak: "avoid",
      styles: { fontSize: 9, cellPadding: 2.4, textColor: BODY },
      headStyles: { fillColor: INK, textColor: 255 },
      columnStyles: { 0: { cellWidth: 20 }, 1: { cellWidth: "auto" }, 2: { cellWidth: 20 } },
    });
    y = pdf.lastAutoTable.finalY + 12;
  };

  const scope = acceptedOnly ? "Accepted requirements" : "All requirements";
  write("Software Requirements Specification", { size: 11, color: MUTED, gap: 3 });
  write(project.name, { size: 22, color: INK, bold: true, gap: 1 });
  write(
    [version && `Version ${version}`, scope, formatDate(date)].filter(Boolean).join(", "),
    { color: MUTED, gap: project.is_sample ? 0 : 7 },
  );
  if (project.is_sample) write("Sample content from demo mode", { color: MUTED, gap: 7 });

  heading("1. Introduction");
  write(plainText(project.introduction) || "Not written yet.", { gap: 7 });
  heading("2. Overall Description");
  write(plainText(project.overview) || "Not written yet.", { gap: 7 });
  table("3. Functional Requirements", ofKind("functional"), true);
  table("4. Non-Functional Requirements", ofKind("non_functional"), false);

  const pages = pdf.getNumberOfPages();
  for (let page = 1; page <= pages; page += 1) {
    pdf.setPage(page).setFont("helvetica", "normal").setFontSize(8).setTextColor(...MUTED);
    pdf.text(`Page ${page} of ${pages}`, width - MARGIN, height - 10, { align: "right" });
  }
  return pdf;
}

export function downloadProjectPdf(project, options) {
  buildProjectPdf(project, options).save(
    fileName(options?.version ? `${project.name} version ${options.version}` : project.name, "pdf"),
  );
}
