import mermaid from "mermaid";

mermaid.initialize({
  startOnLoad: false,
  // Strict mode removes scripts and links from the text that people and the AI write.
  securityLevel: "strict",
  theme: "base",
  htmlLabels: false,
  flowchart: { htmlLabels: false, useMaxWidth: false },
  sequence: { useMaxWidth: false },
  er: { useMaxWidth: false },
  fontFamily: "Inter Variable, system-ui, sans-serif",
  themeVariables: {
    fontSize: "15px",
    primaryColor: "#eeeefb",
    primaryBorderColor: "#3a39a8",
    primaryTextColor: "#1b1c33",
    lineColor: "#5b5e78",
    clusterBkg: "#f6f7fb",
    clusterBorder: "#c9cbe0",
    actorBkg: "#eeeefb",
    actorBorder: "#3a39a8",
    signalColor: "#1b1c33",
    sequenceNumberColor: "#ffffff",
  },
});

let counter = 0;

/** Draw Mermaid text. Returns the SVG with its size in pixels. */
export async function drawDiagram(text) {
  counter += 1;
  const { svg } = await mermaid.render(`diagram-${counter}`, text);
  const element = new DOMParser().parseFromString(svg, "image/svg+xml").documentElement;
  const [, , width, height] = element.getAttribute("viewBox").split(/\s+/).map(Number);
  element.setAttribute("width", width);
  element.setAttribute("height", height);
  element.style.maxWidth = "none";
  return { svg: new XMLSerializer().serializeToString(element), width, height };
}

/** Turn a drawn diagram into a PNG picture, for the PDF and for downloads. */
export async function toPng({ svg, width, height }) {
  const image = new Image();
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  await image.decode();
  // Twice the size is sharp in print, but browsers limit how large a canvas can be.
  const scale = Math.min(2, 8000 / Math.max(width, height));
  const canvas = document.createElement("canvas");
  canvas.width = width * scale;
  canvas.height = height * scale;
  const context = canvas.getContext("2d");
  context.fillStyle = "#ffffff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/png");
}
