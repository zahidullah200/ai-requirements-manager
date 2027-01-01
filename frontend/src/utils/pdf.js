import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";
import { describeColumn } from "./tables";
import { architectureDiagram, databaseDiagram, flowDiagram, actorDiagram } from "./diagrams";
import { fileName, formatDate, plainText } from "./format";

const MARGIN = 18;
const INK = [21, 20, 94];
const BODY = [45, 47, 70];
const MUTED = [110, 113, 135];

/** Draw public/requirements-logo.svg, whose sides are 32 units long, as sharp PDF shapes. */
function drawLogo(pdf, left, top, size) {
  const unit = size / 32;
  const dot = (x, y, r) => pdf.circle(left + x * unit, top + y * unit, r * unit, "F");
  pdf.setFillColor(74, 72, 196).roundedRect(left, top, size, size, 8 * unit, 8 * unit, "F");
  pdf.setDrawColor(255).setLineWidth(3 * unit);
  pdf.line(left + 7.5 * unit, top + 16.5 * unit, left + 13.5 * unit, top + 23 * unit);
  pdf.line(left + 13.5 * unit, top + 23 * unit, left + 24 * unit, top + 10 * unit);
  pdf.setFillColor(255);
  dot(7.5, 16.5, 3);
  dot(13.5, 23, 3);
  pdf.setFillColor(255, 196, 92);
  dot(24, 10, 4.5);
}

/** Build an A4 document with selectable text and tables that continue across pages. */
export function buildProjectPdf(
  project,
  { acceptedOnly = false, version, date = new Date(), pictures = [] } = {},
) {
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

  const drawTable = (head, body, columnStyles) => {
    autoTable(pdf, {
      startY: y,
      margin: { left: MARGIN, right: MARGIN, top: MARGIN, bottom: MARGIN + 2 },
      head: [head],
      body,
      theme: "striped",
      rowPageBreak: "avoid",
      styles: { fontSize: 9, cellPadding: 2.4, textColor: BODY },
      headStyles: { fillColor: INK, textColor: 255 },
      columnStyles,
    });
    y = pdf.lastAutoTable.finalY + 12;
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
    drawTable(
      columns.map(([label]) => label),
      rows.map((item) => columns.map(([, read]) => read(item))),
      { 0: { cellWidth: 20 }, 1: { cellWidth: "auto" }, 2: { cellWidth: 20 } },
    );
  };

  drawLogo(pdf, MARGIN, MARGIN, 13);
  y += 20;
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

  if (project.design) {
    const { summary, tables } = project.design;
    pdf.addPage();
    y = MARGIN + 6;
    heading("5. System Design");
    if (project.design.is_sample) write("Sample content from demo mode", { color: MUTED });
    write(summary, { gap: 7 });
    for (const [title, picture] of pictures) {
      const maxWidth = width - MARGIN * 2;
      const maxHeight = height - MARGIN * 2 - 20;
      // 0.2 mm for each pixel keeps small diagrams from filling the page.
      const scale = Math.min(0.2, maxWidth / picture.width, maxHeight / picture.height);
      if (y + picture.height * scale + 12 > height - MARGIN) {
        pdf.addPage();
        y = MARGIN + 6;
      }
      write(title, { size: 11.5, color: INK, bold: true, gap: 1 });
      const size = [picture.width * scale, picture.height * scale];
      pdf.addImage(picture.png, "PNG", MARGIN, y, ...size, undefined, "FAST");
      y += size[1] + 10;
    }
    heading("6. Database Tables");
    for (const { name, description, columns } of tables) {
      if (y > height - 50) {
        pdf.addPage();
        y = MARGIN + 6;
      }
      write(name, { size: 11.5, color: INK, bold: true });
      write(description, { color: MUTED, gap: 1 });
      drawTable(
        ["Column", "Type", "Rules"],
        columns.map((column) => [column.name, column.type, describeColumn(column)]),
        { 0: { cellWidth: 55 }, 1: { cellWidth: 30 } },
      );
    }
  }

  const pages = pdf.getNumberOfPages();
  for (let page = 1; page <= pages; page += 1) {
    pdf.setPage(page).setFont("helvetica", "normal").setFontSize(8).setTextColor(...MUTED);
    pdf.text(`Page ${page} of ${pages}`, width - MARGIN, height - 10, { align: "right" });
  }
  return pdf;
}

/** Draw the diagrams of the design, then save the PDF. */
export async function downloadProjectPdf(project, options) {
  const pictures = project.design ? await drawPictures(project) : [];
  buildProjectPdf(project, { ...options, pictures }).save(
    fileName(options?.version ? `${project.name} version ${options.version}` : project.name, "pdf"),
  );
}

async function drawPictures({ design, name }) {
  const { drawDiagram, toPng } = await import("./mermaid");
  const pictures = [];
  for (const [title, text] of [
    ["Use cases", actorDiagram(design, name)],
    ["Architecture", architectureDiagram(design)],
    ["Main flow", flowDiagram(design)],
    ["Database", databaseDiagram(design)],
  ]) {
    const drawing = await drawDiagram(text);
    pictures.push([title, { ...drawing, png: await toPng(drawing) }]);
  }
  return pictures;
}
