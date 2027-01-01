import DownloadIcon from "@mui/icons-material/FileDownloadOutlined";
import EditIcon from "@mui/icons-material/EditOutlined";
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  Link,
  Menu,
  MenuItem,
  Stack,
  Tab,
  Tabs,
  Typography,
} from "@mui/material";
import { useEffect, useMemo, useState } from "react";
import { Link as RouterLink, useParams } from "react-router";
import { errorMessage } from "../api/client";
import { exportCsv, getDesign, getProject, getQuality, updateProject } from "../api/projects";
import DesignPanel from "../components/DesignPanel";
import HistoryPanel from "../components/HistoryPanel";
import Loading from "../components/Loading";
import ProjectDialog from "../components/ProjectDialog";
import QualityPanel from "../components/QualityPanel";
import RequirementsPanel from "../components/RequirementsPanel";
import ReviewProgress from "../components/ReviewProgress";
import TeamPanel from "../components/TeamPanel";
import VersionsPanel from "../components/VersionsPanel";
import { useNotify } from "../components/notification";
import { downloadFile } from "../utils/download";
import { fileName, formatDate, plainText } from "../utils/format";
import { groupIssues } from "../utils/requirements";
import NotFoundPage from "./NotFoundPage";

const EMPTY_REPORT = { score: null, checked: 0, issues: [] };

export default function ProjectPage() {
  const { id } = useParams();
  const notify = useNotify();
  const [project, setProject] = useState(null);
  const [report, setReport] = useState(EMPTY_REPORT);
  const [error, setError] = useState(null);
  const [tab, setTab] = useState("requirements");
  const [editing, setEditing] = useState(false);
  const [exportAnchor, setExportAnchor] = useState(null);

  useEffect(() => {
    let current = true;
    setProject(null);
    setError(null);
    setTab("requirements");
    getProject(id)
      .then((data) => current && setProject(data))
      .catch((reason) => current && setError(reason));
    return () => {
      current = false;
    };
  }, [id]);

  // Check again whenever something that the rules look at has changed.
  const checkedText = project && JSON.stringify(
    project.requirements.map(({ id, code, title, depends_on, status }) => [
      id, code, title, depends_on, status,
    ]),
  );
  useEffect(() => {
    if (!checkedText) return undefined;
    let current = true;
    getQuality(id)
      .then((data) => current && setReport(data))
      .catch(() => {}); // The page still works without the quality hints.
    return () => {
      current = false;
    };
  }, [id, checkedText]);

  const issues = useMemo(() => groupIssues(report.issues), [report]);

  if (error?.response?.status === 404) return <NotFoundPage text="This project does not exist." />;
  if (error) return <Alert severity="error">{errorMessage(error)}</Alert>;
  if (!project) return <Loading />;

  const { requirements } = project;
  const count = (status) => requirements.filter((item) => item.status === status).length;
  const accepted = count("accepted");
  const canEdit = project.role !== "viewer";

  const changeRequirements = (update) =>
    setProject((current) => ({ ...current, requirements: update(current.requirements) }));

  const saveDocument = async (values) => {
    const { name, introduction, overview } = await updateProject(project.id, values);
    setProject((current) => ({ ...current, name, introduction, overview }));
    setEditing(false);
    notify("Document saved");
  };

  const download = async (task) => {
    setExportAnchor(null);
    try {
      await task();
    } catch {
      notify("The file could not be created.", "error");
    }
  };

  const downloadPdf = (acceptedOnly) =>
    download(async () => {
      // Loaded on demand because the PDF library is large.
      const [{ downloadProjectPdf }, design] = await Promise.all([
        import("../utils/pdf"),
        getDesign(project.id),
      ]);
      const content = design.content && { ...design.content, is_sample: design.is_sample };
      await downloadProjectPdf({ ...project, design: content }, { acceptedOnly });
    });

  const downloadCsv = () =>
    download(async () => {
      downloadFile(await exportCsv(project.id), fileName(project.name, "csv"));
    });

  return (
    <Stack spacing={3}>
      <Link component={RouterLink} to="/" underline="hover" variant="body2">
        All projects
      </Link>

      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, alignItems: "flex-start" }}>
        <Box sx={{ flex: "1 1 320px", minWidth: 0 }}>
          <Typography variant="h1" sx={{ overflowWrap: "anywhere" }}>
            {project.name}
          </Typography>
          <Box sx={{ display: "flex", alignItems: "center", gap: 1, mt: 0.5 }}>
            <Typography variant="body2" color="text.secondary">
              Created {formatDate(project.created_at)}
              {project.role !== "owner" && ` by ${project.owner}`}
            </Typography>
            {project.role !== "owner" && (
              <Chip size="small" label={canEdit ? "You can edit" : "You can view"} />
            )}
          </Box>
        </Box>
        <Box sx={{ display: "flex", gap: 1.5 }}>
          {canEdit && (
            <Button variant="outlined" startIcon={<EditIcon />} onClick={() => setEditing(true)}>
              Edit document
            </Button>
          )}
          <Button
            variant="contained"
            startIcon={<DownloadIcon />}
            aria-haspopup="menu"
            onClick={(event) => setExportAnchor(event.currentTarget)}
          >
            Export
          </Button>
          <Menu
            anchorEl={exportAnchor}
            open={Boolean(exportAnchor)}
            onClose={() => setExportAnchor(null)}
          >
            <MenuItem onClick={() => downloadPdf(true)} disabled={!accepted}>
              PDF, accepted requirements ({accepted})
            </MenuItem>
            <MenuItem onClick={() => downloadPdf(false)}>
              PDF, all requirements ({requirements.length})
            </MenuItem>
            <MenuItem onClick={downloadCsv}>CSV, all requirements</MenuItem>
          </Menu>
        </Box>
      </Box>

      {project.is_sample && (
        <Alert severity="info">
          This document is sample content from demo mode. It was not written by the AI.
        </Alert>
      )}

      <Card sx={{ p: { xs: 2, sm: 3 } }}>
        <ReviewProgress
          accepted={accepted}
          rejected={count("rejected")}
          total={requirements.length}
        />
        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: { md: "1fr 1fr" },
            gap: { xs: 3, md: 5 },
            mt: 3,
          }}
        >
          <DocumentSection title="Introduction" text={project.introduction} />
          <DocumentSection title="Overall description" text={project.overview} />
        </Box>
      </Card>

      <Card>
        <Tabs
          value={tab}
          onChange={(_, value) => setTab(value)}
          variant="scrollable"
          allowScrollButtonsMobile
          sx={{ px: { sm: 1.5 }, borderBottom: 1, borderColor: "divider" }}
        >
          <Tab value="requirements" label={`Requirements (${requirements.length})`} />
          <Tab
            value="quality"
            label={report.score === null ? "Quality" : `Quality (${report.score}%)`}
          />
          <Tab value="design" label="Design" />
          <Tab value="versions" label="Versions" />
          <Tab value="history" label="History" />
          <Tab value="team" label="Team" />
        </Tabs>
        {tab === "requirements" && (
          <RequirementsPanel
            project={project}
            issues={issues}
            canEdit={canEdit}
            onChange={changeRequirements}
            onReload={() => getProject(id).then(setProject)}
          />
        )}
        {tab === "quality" && <QualityPanel report={report} />}
        {tab === "design" && <DesignPanel project={project} canEdit={canEdit} />}
        {tab === "versions" && <VersionsPanel project={project} canEdit={canEdit} />}
        {tab === "history" && <HistoryPanel projectId={project.id} />}
        {tab === "team" && <TeamPanel project={project} />}
      </Card>

      {editing && (
        <ProjectDialog project={project} onSave={saveDocument} onClose={() => setEditing(false)} />
      )}
    </Stack>
  );
}

function DocumentSection({ title, text }) {
  return (
    <Box>
      <Typography variant="h3" component="h2" gutterBottom>
        {title}
      </Typography>
      <Typography color="text.secondary" sx={{ whiteSpace: "pre-line", overflowWrap: "anywhere" }}>
        {plainText(text) || "Not written yet."}
      </Typography>
    </Box>
  );
}
