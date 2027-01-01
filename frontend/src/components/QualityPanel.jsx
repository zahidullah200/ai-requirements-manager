import { Box, Typography } from "@mui/material";

const RULES = {
  vague: "Vague words",
  unmeasured: "No number to test against",
  combined: "Several requirements in one",
  short: "Too short to understand",
  rejected_dependency: "Depends on something rejected",
  cycle: "Circular dependencies",
};

/** The score and findings from the quality check, grouped by rule. */
export default function QualityPanel({ report }) {
  if (report.score === null) {
    return (
      <Typography color="text.secondary" sx={{ p: 3 }}>
        Add a requirement to check its quality.
      </Typography>
    );
  }
  const flagged = new Set(report.issues.map((issue) => issue.requirement)).size;
  const groups = Object.entries(RULES)
    .map(([rule, label]) => ({
      rule,
      label,
      issues: report.issues.filter((issue) => issue.rule === rule),
    }))
    .filter(({ issues }) => issues.length);

  return (
    <Box sx={{ p: { xs: 2, sm: 3 } }}>
      <Box sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", columnGap: 2.5 }}>
        <Typography
          component="p"
          sx={{ fontSize: "2.75rem", fontWeight: 700, letterSpacing: "-0.03em" }}
        >
          {report.score}%
        </Typography>
        <Typography color="text.secondary" sx={{ flex: "1 1 260px" }}>
          {flagged
            ? `${report.checked - flagged} of ${report.checked} requirements have no findings. Rejected ones are not checked.`
            : `All ${report.checked} requirements passed the check.`}
        </Typography>
      </Box>
      {groups.map(({ rule, label, issues }) => (
        <Box key={rule} component="section" sx={{ mt: 3 }}>
          <Typography variant="h3" gutterBottom>
            {label} ({issues.length})
          </Typography>
          <Box component="ul" sx={{ listStyle: "none", m: 0, p: 0 }}>
            {issues.map(({ code, message }) => (
              <Box
                key={code + message}
                component="li"
                sx={{ display: "flex", gap: 2, py: 1, borderTop: 1, borderColor: "divider" }}
              >
                <Typography sx={{ minWidth: 64, fontWeight: 650, color: "primary.main" }}>
                  {code}
                </Typography>
                <Typography>{message}</Typography>
              </Box>
            ))}
          </Box>
        </Box>
      ))}
      <Typography variant="body2" color="text.secondary" sx={{ mt: 3 }}>
        The check uses fixed rules for wording and dependencies. It does not judge whether a
        requirement is the right one.
      </Typography>
    </Box>
  );
}
