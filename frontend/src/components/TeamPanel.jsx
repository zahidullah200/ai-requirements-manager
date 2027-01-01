import { Alert, Box, Button, MenuItem, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { errorMessage } from "../api/client";
import { addMember, listMembers, removeMember, updateMember } from "../api/projects";
import { useAuth } from "../auth/context";
import Loading from "./Loading";
import { useNotify } from "./notification";

const ROLES = { editor: "Editor", viewer: "Viewer" };

const roleOptions = Object.entries(ROLES).map(([role, label]) => (
  <MenuItem key={role} value={role}>
    {label}
  </MenuItem>
));

const row = {
  display: "flex",
  alignItems: "center",
  flexWrap: "wrap",
  gap: 1.5,
  py: 1.5,
  borderTop: 1,
  borderColor: "divider",
};

export default function TeamPanel({ project }) {
  const { user } = useAuth();
  const notify = useNotify();
  const navigate = useNavigate();
  const [members, setMembers] = useState(null);
  const [username, setUsername] = useState("");
  const [role, setRole] = useState("viewer");
  const [error, setError] = useState("");
  const isOwner = project.role === "owner";

  useEffect(() => {
    listMembers(project.id)
      .then(setMembers)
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

  const add = (event) => {
    event.preventDefault();
    attempt(async () => {
      const member = await addMember(project.id, { username: username.trim(), role });
      setMembers((current) => [...current, member]);
      setUsername("");
      notify(`${member.username} can now open this project`);
    });
  };

  const changeRole = (member, newRole) =>
    attempt(async () => {
      const saved = await updateMember(project.id, member.id, newRole);
      setMembers((current) => current.map((item) => (item.id === saved.id ? saved : item)));
    });

  const remove = (member) =>
    attempt(async () => {
      await removeMember(project.id, member.id);
      if (member.username === user.username) {
        notify("You left the project");
        navigate("/");
        return;
      }
      setMembers((current) => current.filter((item) => item.id !== member.id));
    });

  if (!members && !error) return <Loading />;

  return (
    <Box sx={{ p: { xs: 2, sm: 3 } }}>
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      {isOwner && (
        <Box component="form" onSubmit={add} sx={{ mb: 3 }}>
          <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1.5 }}>
            <TextField
              size="small"
              label="Username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              sx={{ flex: "1 1 200px" }}
            />
            <TextField
              select
              size="small"
              label="Role"
              value={role}
              onChange={(event) => setRole(event.target.value)}
              sx={{ minWidth: 120 }}
            >
              {roleOptions}
            </TextField>
            <Button type="submit" variant="contained" disabled={!members || !username.trim()}>
              Add to team
            </Button>
          </Box>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Viewers can read and comment. Editors can also change and review requirements.
          </Typography>
        </Box>
      )}
      <Box component="ul" sx={{ listStyle: "none", m: 0, p: 0 }}>
        <Box component="li" sx={row}>
          <Typography sx={{ flex: 1, fontWeight: 600 }}>{project.owner}</Typography>
          <Typography color="text.secondary">Owner</Typography>
        </Box>
        {members?.map((member) => (
          <Box key={member.id} component="li" sx={row}>
            <Typography sx={{ flex: 1, fontWeight: 600, overflowWrap: "anywhere" }}>
              {member.username}
            </Typography>
            {isOwner ? (
              <TextField
                select
                size="small"
                value={member.role}
                onChange={(event) => changeRole(member, event.target.value)}
                slotProps={{ htmlInput: { "aria-label": `Role of ${member.username}` } }}
              >
                {roleOptions}
              </TextField>
            ) : (
              <Typography color="text.secondary">{ROLES[member.role]}</Typography>
            )}
            {(isOwner || member.username === user.username) && (
              <Button color="error" onClick={() => remove(member)}>
                {isOwner ? "Remove" : "Leave project"}
              </Button>
            )}
          </Box>
        ))}
      </Box>
    </Box>
  );
}
