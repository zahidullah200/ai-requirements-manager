import DeleteIcon from "@mui/icons-material/DeleteOutline";
import {
  Alert,
  Box,
  Button,
  Card,
  CardActionArea,
  Chip,
  IconButton,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { errorMessage } from "../api/client";
import { deleteProject, listProjects } from "../api/projects";
import ConfirmDialog from "../components/ConfirmDialog";
import Loading from "../components/Loading";
import ReviewProgress from "../components/ReviewProgress";
import { useNotify } from "../components/notification";
import { formatDate } from "../utils/format";

export default function ProjectsPage() {
  const notify = useNotify();
  const [projects, setProjects] = useState(null);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [deleting, setDeleting] = useState(null);

  useEffect(() => {
    listProjects()
      .then(setProjects)
      .catch((reason) => setError(errorMessage(reason)));
  }, []);

  const remove = async () => {
    try {
      await deleteProject(deleting.id);
      setProjects((current) => current.filter((project) => project.id !== deleting.id));
      notify("Project deleted");
    } catch (reason) {
      notify(errorMessage(reason), "error");
    }
    setDeleting(null);
  };

  if (error) return <Alert severity="error">{error}</Alert>;
  if (!projects) return <Loading />;

  if (!projects.length) {
    return (
      <Stack spacing={2} sx={{ alignItems: "center", textAlign: "center", py: { xs: 8, md: 14 } }}>
        <Typography variant="h1">Start with an idea</Typography>
        <Typography color="text.secondary" sx={{ maxWidth: 440 }}>
          Name the system you want to build and describe it in a few sentences. You will get a draft
          of its requirements to review.
        </Typography>
        <Button component={Link} to="/projects/new" variant="contained" size="large">
          Create your first project
        </Button>
      </Stack>
    );
  }

  const query = search.trim().toLowerCase();
  const visible = projects.filter((project) => project.name.toLowerCase().includes(query));

  return (
    <>
      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, alignItems: "center", mb: 3 }}>
        <Typography variant="h1" sx={{ mr: "auto" }}>
          Projects
        </Typography>
        <TextField
          size="small"
          placeholder="Search projects"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          sx={{ width: { xs: "100%", sm: 260 } }}
          slotProps={{ htmlInput: { "aria-label": "Search projects" } }}
        />
      </Box>

      {!visible.length && (
        <Typography color="text.secondary">No project matches &ldquo;{search}&rdquo;.</Typography>
      )}

      <Box
        sx={{
          display: "grid",
          gap: 2.5,
          gridTemplateColumns: "repeat(auto-fill, minmax(min(100%, 320px), 1fr))",
        }}
      >
        {visible.map((project) => (
          <Card key={project.id} sx={{ position: "relative", "&:hover": { borderColor: "primary.main" } }}>
            <CardActionArea
              component={Link}
              to={`/projects/${project.id}`}
              sx={{ p: 2.5, height: "100%", display: "flex", flexDirection: "column", alignItems: "stretch" }}
            >
              <Typography variant="h2" sx={{ pr: 5, overflowWrap: "anywhere" }}>
                {project.name}
              </Typography>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1, mt: 0.5, minHeight: 24 }}>
                <Typography variant="body2" color="text.secondary">
                  {project.role === "owner"
                    ? `Created ${formatDate(project.created_at)}`
                    : `Shared by ${project.owner}`}
                </Typography>
                {project.is_sample && <Chip label="Sample content" size="small" />}
              </Box>
              <Typography
                variant="body2"
                color="text.secondary"
                sx={{
                  my: 2,
                  display: "-webkit-box",
                  WebkitBoxOrient: "vertical",
                  WebkitLineClamp: 3,
                  overflow: "hidden",
                }}
              >
                {project.brief || project.introduction || "No description yet."}
              </Typography>
              <Box sx={{ mt: "auto" }}>
                <ReviewProgress
                  accepted={project.accepted_count}
                  rejected={project.rejected_count}
                  total={project.requirement_count}
                />
              </Box>
            </CardActionArea>
            {project.role === "owner" && (
              <Tooltip title="Delete project">
                <IconButton
                  size="small"
                  onClick={() => setDeleting(project)}
                  aria-label={`Delete ${project.name}`}
                  sx={{ position: "absolute", top: 16, right: 14 }}
                >
                  <DeleteIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            )}
          </Card>
        ))}
      </Box>

      {deleting && (
        <ConfirmDialog
          title={`Delete ${deleting.name}?`}
          text="The document and all its requirements will be deleted. This cannot be undone."
          action="Delete project"
          onConfirm={remove}
          onClose={() => setDeleting(null)}
        />
      )}
    </>
  );
}
