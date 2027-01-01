import CheckIcon from "@mui/icons-material/Check";
import CloseIcon from "@mui/icons-material/Close";
import CommentIcon from "@mui/icons-material/ChatBubbleOutline";
import DeleteIcon from "@mui/icons-material/DeleteOutline";
import EditIcon from "@mui/icons-material/EditOutlined";
import WarningIcon from "@mui/icons-material/WarningAmber";
import {
  Badge,
  Box,
  Chip,
  IconButton,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
  Typography,
} from "@mui/material";

const PRIORITY_COLORS = { High: "error.main", Medium: "warning.main", Low: "text.secondary" };
const STATUS_CHIPS = {
  accepted: { label: "Accepted", color: "success" },
  rejected: { label: "Rejected", color: "error" },
  pending: { label: "Pending", color: "default" },
};

const reviewButton = (color) => ({
  px: 1.25,
  gap: 0.5,
  textTransform: "none",
  "&.Mui-selected, &.Mui-selected:hover": { bgcolor: `${color}.main`, color: "#fff" },
});

export default function RequirementRow({
  requirement,
  issues = [],
  canEdit,
  onStatus,
  onEdit,
  onDelete,
  onComments,
}) {
  const { code, title, priority, depends_on: dependsOn, status, comment_count: comments } = requirement;

  return (
    <Box
      component="li"
      sx={{
        display: "grid",
        gridTemplateColumns: { xs: "1fr auto", md: "76px 1fr auto auto" },
        columnGap: 2,
        rowGap: 1.5,
        alignItems: "center",
        px: { xs: 2, sm: 3 },
        py: 2,
        borderTop: 1,
        borderColor: "divider",
      }}
    >
      <Typography
        variant="body2"
        sx={{
          fontWeight: 650,
          color: "primary.main",
          fontVariantNumeric: "tabular-nums",
          overflowWrap: "anywhere",
          gridColumn: { xs: "1 / -1", md: "auto" },
        }}
      >
        {code}
      </Typography>
      <Box sx={{ minWidth: 0, gridColumn: { xs: "1 / -1", md: "auto" } }}>
        <Typography
          sx={{
            overflowWrap: "anywhere",
            ...(status === "rejected" && { color: "text.secondary", textDecoration: "line-through" }),
          }}
        >
          {title}
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
          <Box component="span" sx={{ color: PRIORITY_COLORS[priority], fontWeight: 600 }}>
            {priority} priority
          </Box>
          {dependsOn.length > 0 && `, depends on ${dependsOn.join(", ")}`}
        </Typography>
        {issues.map(({ rule, message }) => (
          <Typography
            key={rule + message}
            variant="body2"
            sx={{ display: "flex", gap: 0.75, mt: 0.75, color: "warning.main" }}
          >
            <WarningIcon sx={{ fontSize: 18, mt: "1px" }} /> {message}
          </Typography>
        ))}
      </Box>
      {canEdit ? (
        <ToggleButtonGroup
          exclusive
          size="small"
          value={status}
          // Pressing the selected button again returns the requirement to pending.
          onChange={(_, value) => onStatus(value ?? "pending")}
          aria-label={`Review ${code}`}
        >
          <ToggleButton value="accepted" sx={reviewButton("success")}>
            <CheckIcon fontSize="small" /> Accept
          </ToggleButton>
          <ToggleButton value="rejected" sx={reviewButton("error")}>
            <CloseIcon fontSize="small" /> Reject
          </ToggleButton>
        </ToggleButtonGroup>
      ) : (
        <Chip size="small" {...STATUS_CHIPS[status]} sx={{ justifySelf: "start" }} />
      )}
      <Box sx={{ whiteSpace: "nowrap" }}>
        <Tooltip title="Comments">
          <IconButton size="small" onClick={onComments} aria-label={`Comments on ${code}`}>
            <Badge badgeContent={comments} color="primary">
              <CommentIcon fontSize="small" />
            </Badge>
          </IconButton>
        </Tooltip>
        {canEdit && (
          <>
            <Tooltip title="Edit">
              <IconButton size="small" onClick={onEdit} aria-label={`Edit ${code}`}>
                <EditIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Delete">
              <IconButton size="small" onClick={onDelete} aria-label={`Delete ${code}`}>
                <DeleteIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </>
        )}
      </Box>
    </Box>
  );
}
