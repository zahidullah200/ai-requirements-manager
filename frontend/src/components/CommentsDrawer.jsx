import CloseIcon from "@mui/icons-material/Close";
import DeleteIcon from "@mui/icons-material/DeleteOutline";
import { Alert, Box, Button, Drawer, IconButton, Stack, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { errorMessage } from "../api/client";
import { addComment, deleteComment, listComments } from "../api/projects";
import { useAuth } from "../auth/context";
import { formatDateTime } from "../utils/format";
import Loading from "./Loading";

export default function CommentsDrawer({ requirement, isOwner, onCountChange, onClose }) {
  const { user } = useAuth();
  const [comments, setComments] = useState(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    listComments(requirement.id)
      .then(setComments)
      .catch((reason) => setError(errorMessage(reason)));
  }, [requirement.id]);

  const attempt = async (task) => {
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (reason) {
      setError(errorMessage(reason));
    }
    setBusy(false);
  };

  const submit = (event) => {
    event.preventDefault();
    attempt(async () => {
      const created = await addComment(requirement.id, text.trim());
      setComments((current) => [...(current ?? []), created]);
      setText("");
      onCountChange(1);
    });
  };

  const remove = (id) =>
    attempt(async () => {
      await deleteComment(requirement.id, id);
      setComments((current) => current.filter((comment) => comment.id !== id));
      onCountChange(-1);
    });

  return (
    <Drawer
      anchor="right"
      open
      onClose={onClose}
      sx={{ zIndex: "modal" }}
      slotProps={{
        paper: {
          role: "dialog",
          "aria-label": `Comments on ${requirement.code}`,
          sx: { width: "min(100vw, 420px)", p: 3, gap: 2 },
        },
      }}
    >
      <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <Typography variant="h2">Comments on {requirement.code}</Typography>
        <IconButton onClick={onClose} aria-label="Close" edge="end">
          <CloseIcon />
        </IconButton>
      </Box>
      <Typography color="text.secondary" sx={{ overflowWrap: "anywhere" }}>
        {requirement.title}
      </Typography>
      {error && <Alert severity="error">{error}</Alert>}

      <Stack spacing={2} sx={{ flex: 1, overflowY: "auto" }}>
        {!comments && !error && <Loading />}
        {comments?.length === 0 && (
          <Typography variant="body2" color="text.secondary">
            No comments yet.
          </Typography>
        )}
        {comments?.map((comment) => (
          <Box key={comment.id} sx={{ p: 2, borderRadius: "12px", bgcolor: "background.default" }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Typography variant="body2" sx={{ fontWeight: 650 }}>
                {comment.author}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ flex: 1 }}>
                {formatDateTime(comment.created_at)}
              </Typography>
              {(isOwner || comment.author === user.username) && (
                <IconButton
                  size="small"
                  disabled={busy}
                  onClick={() => remove(comment.id)}
                  aria-label={`Delete comment by ${comment.author}`}
                >
                  <DeleteIcon fontSize="small" />
                </IconButton>
              )}
            </Box>
            <Typography sx={{ whiteSpace: "pre-line", overflowWrap: "anywhere", mt: 0.5 }}>
              {comment.text}
            </Typography>
          </Box>
        ))}
      </Stack>

      <Stack component="form" spacing={1.5} onSubmit={submit}>
        <TextField
          label="Write a comment"
          multiline
          minRows={2}
          maxRows={6}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <Button type="submit" variant="contained" disabled={busy || !text.trim()}>
          Add comment
        </Button>
      </Stack>
    </Drawer>
  );
}
