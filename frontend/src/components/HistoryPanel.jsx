import { Alert, Box, Button, Typography } from "@mui/material";
import { useCallback, useEffect, useState } from "react";
import { errorMessage } from "../api/client";
import { getActivity } from "../api/projects";
import { describeActivity } from "../utils/activity";
import { formatDateTime } from "../utils/format";
import Loading from "./Loading";

export default function HistoryPanel({ projectId }) {
  const [entries, setEntries] = useState([]);
  const [nextPage, setNextPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(
    async (page) => {
      setLoading(true);
      setError("");
      try {
        const data = await getActivity(projectId, page);
        setEntries((current) => (page === 1 ? data.results : [...current, ...data.results]));
        setNextPage(data.next ? page + 1 : null);
      } catch (reason) {
        setError(errorMessage(reason));
      }
      setLoading(false);
    },
    [projectId],
  );

  useEffect(() => {
    load(1);
  }, [load]);

  return (
    <Box sx={{ p: { xs: 2, sm: 3 } }}>
      {error && <Alert severity="error">{error}</Alert>}
      {!entries.length && !loading && !error && (
        <Typography color="text.secondary">
          Nothing has been recorded yet. Changes from now on will appear here.
        </Typography>
      )}
      <Box component="ol" sx={{ listStyle: "none", m: 0, p: 0 }}>
        {entries.map((entry) => (
          <Box
            key={entry.id}
            component="li"
            sx={{
              py: 1.5,
              "&:not(:first-of-type)": { borderTop: 1, borderColor: "divider" },
            }}
          >
            <Typography sx={{ overflowWrap: "anywhere" }}>
              <strong>{entry.actor ?? "A deleted user"}</strong> {describeActivity(entry)}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {formatDateTime(entry.created_at)}
            </Typography>
          </Box>
        ))}
      </Box>
      {loading && <Loading />}
      {nextPage > 1 && !loading && <Button onClick={() => load(nextPage)}>Show older changes</Button>}
    </Box>
  );
}
