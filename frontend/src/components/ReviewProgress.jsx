import { Box, Typography } from "@mui/material";

/** A bar split into accepted, rejected and still-pending requirements. */
export default function ReviewProgress({ accepted, rejected, total }) {
  const share = (count) => `${total ? (count / total) * 100 : 0}%`;
  const reviewed = accepted + rejected;

  return (
    <Box>
      <Box
        aria-hidden
        sx={{
          display: "flex",
          height: 8,
          borderRadius: 4,
          overflow: "hidden",
          bgcolor: "divider",
          "& > span": { transition: "width .3s" },
        }}
      >
        <Box component="span" sx={{ width: share(accepted), bgcolor: "success.main" }} />
        <Box component="span" sx={{ width: share(rejected), bgcolor: "error.main" }} />
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
        {total ? `${reviewed} of ${total} reviewed, ${accepted} accepted` : "No requirements yet"}
      </Typography>
    </Box>
  );
}
