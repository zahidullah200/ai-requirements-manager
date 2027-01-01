import { Alert, Box, Button, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { errorMessage } from "../api/client";
import { compareVersion, getVersion, listVersions, saveVersion } from "../api/projects";
import { describeChanges } from "../utils/activity";
import { formatDateTime } from "../utils/format";
import Loading from "./Loading";
import { useNotify } from "./notification";

export default function VersionsPanel({ project, canEdit }) {
  const notify = useNotify();
  const [versions, setVersions] = useState(null);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [open, setOpen] = useState(null); // { id, comparison } for the version being compared
  const [error, setError] = useState("");

  useEffect(() => {
    listVersions(project.id)
      .then(setVersions)
      .catch((reason) => setError(errorMessage(reason)));
  }, [project.id]);

  const attempt = async (task) => {
    setError("");
    try {
      await task();
    } catch (reason) {
      setError(errorMessage(reason));
    }
  };

  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    await attempt(async () => {
      const version = await saveVersion(project.id, note.trim());
      setVersions((current) => [version, ...current]);
      setNote("");
      setOpen(null);
      notify(`Version ${version.number} saved`);
    });
    setSaving(false);
  };

  const toggleComparison = (id) =>
    open?.id === id
      ? setOpen(null)
      : attempt(async () => setOpen({ id, comparison: await compareVersion(project.id, id) }));

  const downloadPdf = (id) =>
    attempt(async () => {
      const [{ snapshot, number, created_at: date }, { downloadProjectPdf }] = await Promise.all([
        getVersion(project.id, id),
        import("../utils/pdf"),
      ]);
      await downloadProjectPdf(snapshot, { version: number, date });
    });

  if (!versions && !error) return <Loading />;

  return (
    <Box sx={{ p: { xs: 2, sm: 3 } }}>
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      {canEdit && (
        <Box component="form" onSubmit={save} sx={{ mb: 3 }}>
          <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1.5 }}>
            <TextField
              size="small"
              label="Note (optional)"
              placeholder="Approved by the client"
              value={note}
              onChange={(event) => setNote(event.target.value)}
              sx={{ flex: "1 1 200px" }}
              slotProps={{ htmlInput: { maxLength: 255 } }}
            />
            <Button type="submit" variant="contained" disabled={!versions || saving}>
              Save version
            </Button>
          </Box>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            A version keeps the whole document as it is now. It cannot be changed later.
          </Typography>
        </Box>
      )}
      {versions?.length === 0 && (
        <Typography color="text.secondary">No version has been saved yet.</Typography>
      )}
      <Box component="ol" sx={{ listStyle: "none", m: 0, p: 0 }}>
        {versions?.map((version) => (
          <Box
            key={version.id}
            component="li"
            sx={{ py: 1.5, borderTop: 1, borderColor: "divider" }}
          >
            <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 1 }}>
              <Box sx={{ flex: "1 1 260px", minWidth: 0 }}>
                <Typography sx={{ overflowWrap: "anywhere" }}>
                  <strong>Version {version.number}</strong>
                  {version.note && `: ${version.note}`}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {formatDateTime(version.created_at)} by {version.created_by ?? "a deleted user"},{" "}
                  {version.accepted_count} of {version.requirement_count} accepted
                </Typography>
              </Box>
              <Button
                size="small"
                aria-expanded={open?.id === version.id}
                onClick={() => toggleComparison(version.id)}
              >
                {open?.id === version.id ? "Hide changes" : "Changes since then"}
              </Button>
              <Button size="small" onClick={() => downloadPdf(version.id)}>
                Download PDF
              </Button>
            </Box>
            {open?.id === version.id && <Comparison {...open.comparison} />}
          </Box>
        ))}
      </Box>
    </Box>
  );
}

function Comparison({ document, added, removed, changed }) {
  const lines = [
    ...document.map((field) => ["Document", `${field} was edited`]),
    ...added.map(({ code, title }) => [code, `added: ${title}`]),
    ...removed.map(({ code, title }) => [code, `deleted: ${title}`]),
    ...changed.map(({ code, changes }) => [code, describeChanges(changes)]),
  ];
  return (
    <Box
      component="ul"
      sx={{ listStyle: "none", m: 0, mt: 1.5, p: 2, bgcolor: "background.default", borderRadius: 2 }}
    >
      {!lines.length && <li>Nothing has changed since this version.</li>}
      {lines.map(([label, text]) => (
        <Typography
          key={label + text}
          component="li"
          variant="body2"
          sx={{ py: 0.5, overflowWrap: "anywhere" }}
        >
          <strong>{label}</strong> {text}
        </Typography>
      ))}
    </Box>
  );
}
