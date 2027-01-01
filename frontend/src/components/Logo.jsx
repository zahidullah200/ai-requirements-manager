import { Box, Typography } from "@mui/material";

export default function Logo({ light = false, compact = false }) {
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 1.25 }}>
      <Box
        component="img"
        src="/favicon.svg"
        alt=""
        sx={{ width: 32, height: 32, borderRadius: "8px", outline: light ? "1px solid #ffffff40" : 0 }}
      />
      <Typography
        component="span"
        noWrap
        sx={{
          fontWeight: 700,
          letterSpacing: "-0.01em",
          display: { xs: compact ? "none" : "inline", sm: "inline" },
        }}
      >
        AI Requirements
      </Typography>
    </Box>
  );
}
