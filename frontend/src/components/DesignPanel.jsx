import {
  Alert,
  Box,
  Button,
  CircularProgress,
  Tab,
  Tabs,
  Typography,
} from "@mui/material";
import { useEffect, useState } from "react";
import { errorMessage } from "../api/client";
import { createDesign, getDesign, updateTables } from "../api/projects";
import { architectureDiagram, flowDiagram, actorDiagram } from "../utils/diagrams";
import { slug } from "../utils/format";
import ConfirmDialog from "./ConfirmDialog";
import DatabaseDesign from "./DatabaseDesign";
import Diagram from "./Diagram";
import Loading from "./Loading";
import { useNotify } from "./notification";

/** The system that the requirements ask for: diagrams, tables and code. */
export default function DesignPanel({ project, canEdit }) {
  const notify = useNotify();
  const [design, setDesign] = useState(null);
  const [view, setView] = useState("use-cases");
  const [creating, setCreating] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getDesign(project.id)
      .then(setDesign)
      .catch((reason) => setError(errorMessage(reason)));
  }, [project.id]);

  const create = async () => {
    setConfirming(false);
    setCreating(true);
    setError("");
    try {
      setDesign(await createDesign(project.id));
    } catch (reason) {
      setError(errorMessage(reason));
    }
    setCreating(false);
  };

  const saveTables = async (tables) => {
    setDesign(await updateTables(project.id, tables));
    notify("Tables saved");
  };

  if (!design && !error) return <Loading />;

  const content = design?.content;
  const filePrefix = slug(project.name);

  return (
    <Box sx={{ p: { xs: 2, sm: 3 } }}>
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      {creating && (
        <Box role="status" sx={{ display: "flex", alignItems: "center", gap: 2, mb: 2 }}>
          <CircularProgress size={22} />
          <Typography>Analysing the requirements. This can take a few minutes.</Typography>
        </Box>
      )}
      {design && !content && !creating && (
        <Box sx={{ maxWidth: 620 }}>
          <Typography variant="h2" gutterBottom>
            Design the system
          </Typography>
          <Typography color="text.secondary" sx={{ mb: 2 }}>
            {canEdit
              ? "Turn the requirements into use cases, an architecture, the main flow, and a database with tables and relationships. Rejected requirements are left out."
              : "An editor has not created a design for this project yet."}
          </Typography>
          {canEdit && (
            <Button variant="contained" onClick={create} disabled={!project.requirements.length}>
              Create design
            </Button>
          )}
        </Box>
      )}
      {content && !creating && (
        <>
          {design.is_sample && (
            <Alert severity="info" sx={{ mb: 2 }}>
              This design is sample content from demo mode. It was not made from your requirements.
            </Alert>
          )}
          {design.is_outdated && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              The requirements changed after this design was created.
            </Alert>
          )}
          <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, alignItems: "start" }}>
            <Box sx={{ flex: "1 1 420px" }}>
              <Typography variant="h2" gutterBottom>
                Analysis
              </Typography>
              <Typography sx={{ maxWidth: "75ch" }}>{content.summary}</Typography>
              {design.uncovered && (
                <Typography color="text.secondary" sx={{ mt: 1 }}>
                  {design.uncovered.length
                    ? `No use case covers ${design.uncovered.join(", ")}.`
                    : "Every functional requirement belongs to a use case."}
                </Typography>
              )}
            </Box>
            {canEdit && (
              <Button variant="outlined" onClick={() => setConfirming(true)}>
                Create again
              </Button>
            )}
          </Box>
          <Tabs
            value={view}
            onChange={(_, value) => setView(value)}
            variant="scrollable"
            allowScrollButtonsMobile
            aria-label="Parts of the design"
            sx={{ mt: 2, mb: 3, borderBottom: 1, borderColor: "divider" }}
          >
            <Tab value="use-cases" label="Use cases" />
            <Tab value="architecture" label="Architecture" />
            <Tab value="flow" label="Main flow" />
            <Tab value="database" label="Database" />
          </Tabs>
          {view === "use-cases" && (
            <>
              <Diagram
                text={actorDiagram(content, project.name)}
                title="Use case diagram"
                fileName={`${filePrefix}-use-cases`}
              />
              <NamedList
                title="Actors"
                items={content.actors.map(({ name, description }) => [name, description])}
              />
              <NamedList
                title="Use cases"
                items={content.use_cases.map(({ name, actors, requirements }) => [
                  name,
                  [actors.join(", "), requirements.join(", ")].filter(Boolean).join(": "),
                ])}
              />
            </>
          )}
          {view === "architecture" && (
            <>
              <Diagram
                text={architectureDiagram(content)}
                title="Architecture diagram"
                fileName={`${filePrefix}-architecture`}
              />
              <NamedList
                title="Parts of the system"
                items={content.components.map(({ name, description }) => [name, description])}
              />
            </>
          )}
          {view === "flow" && (
            <Diagram
              text={flowDiagram(content)}
              title="Main flow diagram"
              fileName={`${filePrefix}-flow`}
            />
          )}
          {view === "database" && (
            <DatabaseDesign
              design={design}
              filePrefix={filePrefix}
              canEdit={canEdit}
              onSave={saveTables}
            />
          )}
        </>
      )}
      {confirming && (
        <ConfirmDialog
          title="Create the design again?"
          text="This replaces the current design, including your changes to the tables. Save a version first if you want to keep it."
          action="Create again"
          onConfirm={create}
          onClose={() => setConfirming(false)}
        />
      )}
    </Box>
  );
}

function NamedList({ title, items }) {
  return (
    <>
      <Typography variant="h2" component="h3" sx={{ mt: 4, mb: 1 }}>
        {title} ({items.length})
      </Typography>
      <Box component="dl" sx={{ m: 0 }}>
        {items.map(([name, text]) => (
          <Box
            key={name}
            sx={{
              display: "grid",
              gridTemplateColumns: { sm: "minmax(0, 1fr) minmax(0, 2fr)" },
              columnGap: 3,
              py: 1,
              borderTop: 1,
              borderColor: "divider",
            }}
          >
            <Typography component="dt" sx={{ fontWeight: 600 }}>
              {name}
            </Typography>
            <Typography component="dd" color="text.secondary" sx={{ m: 0 }}>
              {text}
            </Typography>
          </Box>
        ))}
      </Box>
    </>
  );
}
