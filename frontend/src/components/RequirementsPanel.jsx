import AddIcon from "@mui/icons-material/Add";
import SearchIcon from "@mui/icons-material/Search";
import { Box, Button, InputAdornment, Menu, MenuItem, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorMessage } from "../api/client";
import {
  KINDS,
  createRequirement,
  deleteRequirement,
  setStatuses,
  updateRequirement,
} from "../api/projects";
import { filterRequirements } from "../utils/requirements";
import CommentsDrawer from "./CommentsDrawer";
import ConfirmDialog from "./ConfirmDialog";
import RequirementDialog from "./RequirementDialog";
import RequirementRow from "./RequirementRow";
import { useNotify } from "./notification";

/**
 * The requirement list with its filters and dialogs.
 * `issues` maps a requirement id to its quality findings.
 * `onChange(update)` replaces the list, where `update` gets the current one.
 * `onReload()` loads the project again, for changes that affect other requirements too.
 */
export default function RequirementsPanel({ project, issues, canEdit, onChange, onReload }) {
  const notify = useNotify();
  const [search, setSearch] = useState("");
  const [kind, setKind] = useState("all");
  const [view, setView] = useState("all");
  const [editing, setEditing] = useState(null); // { requirement? } while the form is open
  const [deleting, setDeleting] = useState(null);
  const [commenting, setCommenting] = useState(null);
  const [reviewAnchor, setReviewAnchor] = useState(null);

  const visible = filterRequirements(project.requirements, {
    search,
    kind: kind === "all" ? undefined : kind,
    status: ["pending", "accepted", "rejected"].includes(view) ? view : undefined,
    onlyIds: view === "issues" ? new Set(issues.keys()) : undefined,
  });
  const pending = visible.filter((item) => item.status === "pending");

  const replace = (saved) => {
    const byId = new Map(saved.map((item) => [item.id, item]));
    onChange((items) => items.map((item) => byId.get(item.id) ?? item));
  };

  const attempt = async (task) => {
    try {
      await task();
    } catch (error) {
      notify(errorMessage(error), "error");
    }
  };

  const changeStatus = (requirement, status) =>
    attempt(async () => replace([await updateRequirement(requirement.id, { status })]));

  const reviewAll = (status) => {
    setReviewAnchor(null);
    return attempt(async () => {
      const ids = pending.map((item) => item.id);
      replace(await setStatuses(project.id, ids, status));
      notify(`${ids.length} requirements ${status}`);
    });
  };

  const save = async (values) => {
    if (editing.requirement) {
      const saved = await updateRequirement(editing.requirement.id, values);
      replace([saved]);
      if (saved.code !== editing.requirement.code) await onReload();
      notify("Requirement saved");
    } else {
      const created = await createRequirement({ ...values, project: project.id });
      onChange((items) => [...items, created]);
      notify(`${created.code} added`);
    }
    setEditing(null);
  };

  const remove = async () => {
    await attempt(async () => {
      await deleteRequirement(deleting.id);
      onChange((items) => items.filter((item) => item.id !== deleting.id));
      notify(`${deleting.code} deleted`);
      if (dependents.length) await onReload();
    });
    setDeleting(null);
  };

  const dependents = project.requirements
    .filter((item) => deleting && item.depends_on.includes(deleting.code))
    .map((item) => item.code);

  const changeCommentCount = (id, difference) =>
    onChange((items) =>
      items.map((item) =>
        item.id === id ? { ...item, comment_count: item.comment_count + difference } : item,
      ),
    );

  return (
    <>
      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1.5, px: { xs: 2, sm: 3 }, py: 2 }}>
        <TextField
          size="small"
          placeholder="Search requirements"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          sx={{ flex: "1 1 200px" }}
          slotProps={{
            htmlInput: { "aria-label": "Search requirements" },
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon fontSize="small" />
                </InputAdornment>
              ),
            },
          }}
        />
        <TextField
          select
          size="small"
          value={kind}
          onChange={(event) => setKind(event.target.value)}
          sx={{ flex: { xs: "1 1 140px", sm: "0 0 auto" } }}
          slotProps={{ htmlInput: { "aria-label": "Filter by type" } }}
        >
          <MenuItem value="all">Both types</MenuItem>
          {Object.entries(KINDS).map(([value, { label }]) => (
            <MenuItem key={value} value={value}>
              {label}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          size="small"
          value={view}
          onChange={(event) => setView(event.target.value)}
          sx={{ flex: { xs: "1 1 140px", sm: "0 0 auto" } }}
          slotProps={{ htmlInput: { "aria-label": "Filter by status" } }}
        >
          <MenuItem value="all">All statuses</MenuItem>
          <MenuItem value="pending">Pending</MenuItem>
          <MenuItem value="accepted">Accepted</MenuItem>
          <MenuItem value="rejected">Rejected</MenuItem>
          <MenuItem value="issues">Needs attention</MenuItem>
        </TextField>
        {canEdit && (
          <>
            <Button
              color="inherit"
              disabled={!pending.length}
              aria-haspopup="menu"
              onClick={(event) => setReviewAnchor(event.currentTarget)}
            >
              Review {pending.length} pending
            </Button>
            <Menu
              anchorEl={reviewAnchor}
              open={Boolean(reviewAnchor)}
              onClose={() => setReviewAnchor(null)}
            >
              <MenuItem onClick={() => reviewAll("accepted")}>Accept all {pending.length}</MenuItem>
              <MenuItem onClick={() => reviewAll("rejected")}>Reject all {pending.length}</MenuItem>
            </Menu>
            <Button variant="outlined" startIcon={<AddIcon />} onClick={() => setEditing({})}>
              Add requirement
            </Button>
          </>
        )}
      </Box>

      {Object.entries(KINDS).map(([value, { label }]) => {
        const items = visible.filter((item) => item.kind === value);
        if (!items.length) return null;
        return (
          <Box key={value} component="section">
            <Typography
              variant="h3"
              sx={{
                px: { xs: 2, sm: 3 },
                py: 1.25,
                bgcolor: "background.default",
                borderTop: 1,
                borderColor: "divider",
              }}
            >
              {label} ({items.length})
            </Typography>
            <Box component="ul" sx={{ listStyle: "none", m: 0, p: 0 }}>
              {items.map((requirement) => (
                <RequirementRow
                  key={requirement.id}
                  requirement={requirement}
                  issues={issues.get(requirement.id)}
                  canEdit={canEdit}
                  onStatus={(status) => changeStatus(requirement, status)}
                  onEdit={() => setEditing({ requirement })}
                  onDelete={() => setDeleting(requirement)}
                  onComments={() => setCommenting(requirement)}
                />
              ))}
            </Box>
          </Box>
        );
      })}
      {!visible.length && (
        <Typography
          color="text.secondary"
          sx={{ textAlign: "center", py: 6, px: 2, borderTop: 1, borderColor: "divider" }}
        >
          {project.requirements.length
            ? "No requirements match these filters."
            : "There are no requirements here yet."}
        </Typography>
      )}

      {editing && (
        <RequirementDialog
          requirement={editing.requirement}
          others={project.requirements.filter((item) => item !== editing.requirement)}
          defaultKind={kind === "all" ? "functional" : kind}
          onSave={save}
          onClose={() => setEditing(null)}
        />
      )}
      {deleting && (
        <ConfirmDialog
          title={`Delete ${deleting.code}?`}
          text={[
            deleting.title,
            "Its comments will be deleted too.",
            dependents.length > 0 && `These requirements depend on it: ${dependents.join(", ")}.`,
          ]
            .filter(Boolean)
            .join(" ")}
          action="Delete requirement"
          onConfirm={remove}
          onClose={() => setDeleting(null)}
        />
      )}
      {commenting && (
        <CommentsDrawer
          requirement={commenting}
          isOwner={project.role === "owner"}
          onCountChange={(difference) => changeCommentCount(commenting.id, difference)}
          onClose={() => setCommenting(null)}
        />
      )}
    </>
  );
}
