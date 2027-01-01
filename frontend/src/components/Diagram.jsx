import { Alert, Box, Button, ButtonGroup } from "@mui/material";
import { useEffect, useRef, useState } from "react";
import { downloadFile } from "../utils/download";
import Loading from "./Loading";

const ZOOM_STEP = 1.25;

/** Draws Mermaid text, with zoom and download buttons. `fileName` has no extension. */
export default function Diagram({ text, title, fileName }) {
  const frame = useRef(null);
  const [drawing, setDrawing] = useState(null);
  const [zoom, setZoom] = useState(1);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let current = true;
    setFailed(false);
    // Loaded on demand because the diagram library is large.
    import("../utils/mermaid")
      .then(({ drawDiagram }) => drawDiagram(text))
      .then((result) => {
        if (!current) return;
        setDrawing(result);
        // Start with the whole width in view, unless the text would become too small to read.
        const fit = (frame.current.clientWidth - 32) / result.width;
        setZoom(Math.min(1, Math.max(0.6, fit)));
      })
      .catch(() => current && setFailed(true));
    return () => {
      current = false;
    };
  }, [text]);

  const savePng = async () => {
    const { toPng } = await import("../utils/mermaid");
    downloadFile(await toPng(drawing), `${fileName}.png`);
  };

  if (failed) return <Alert severity="error">This diagram could not be drawn.</Alert>;

  return (
    <Box>
      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1, mb: 1.5 }}>
        <ButtonGroup size="small" disabled={!drawing}>
          <Button onClick={() => setZoom(zoom / ZOOM_STEP)} aria-label="Zoom out">
            −
          </Button>
          <Button onClick={() => setZoom(1)}>{Math.round(zoom * 100)}%</Button>
          <Button onClick={() => setZoom(zoom * ZOOM_STEP)} aria-label="Zoom in">
            +
          </Button>
        </ButtonGroup>
        <Button
          size="small"
          disabled={!drawing}
          onClick={() =>
            downloadFile(new Blob([drawing.svg], { type: "image/svg+xml" }), `${fileName}.svg`)
          }
        >
          Download SVG
        </Button>
        <Button size="small" disabled={!drawing} onClick={savePng}>
          Download PNG
        </Button>
      </Box>
      <Box
        ref={frame}
        tabIndex={0}
        role="group"
        aria-label={title}
        sx={{ overflow: "auto", maxHeight: 640, p: 2, border: 1, borderColor: "divider", borderRadius: 1 }}
      >
        {drawing ? (
          <Box
            role="img"
            aria-label={title}
            sx={{
              width: drawing.width * zoom,
              height: drawing.height * zoom,
              mx: "auto",
              "& svg": { width: "100%", height: "100%", display: "block" },
            }}
            // Mermaid has already removed anything unsafe from this drawing.
            dangerouslySetInnerHTML={{ __html: drawing.svg }}
          />
        ) : (
          <Loading />
        )}
      </Box>
    </Box>
  );
}
