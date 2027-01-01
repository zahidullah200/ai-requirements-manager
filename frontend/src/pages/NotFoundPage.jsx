import { Button, Stack, Typography } from "@mui/material";
import { Link } from "react-router";

export default function NotFoundPage({ text = "This page does not exist." }) {
  return (
    <Stack spacing={2} sx={{ alignItems: "center", py: 12, textAlign: "center" }}>
      <Typography variant="h1">Not found</Typography>
      <Typography color="text.secondary">{text}</Typography>
      <Button component={Link} to="/" variant="contained">
        Back to projects
      </Button>
    </Stack>
  );
}
