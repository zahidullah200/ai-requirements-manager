import AddIcon from "@mui/icons-material/Add";
import LogoutIcon from "@mui/icons-material/Logout";
import { AppBar, Box, Button, Container, IconButton, Toolbar, Tooltip, Typography } from "@mui/material";
import { Link, Outlet, useLocation } from "react-router";
import { useAuth } from "../auth/context";
import Logo from "./Logo";

export default function AppLayout() {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();

  return (
    <>
      <AppBar
        position="sticky"
        color="inherit"
        elevation={0}
        sx={{ borderBottom: 1, borderColor: "divider" }}
      >
        <Container maxWidth="lg">
          <Toolbar disableGutters sx={{ gap: { xs: 1, sm: 2 } }}>
            <Box
              component={Link}
              to="/"
              aria-label="All projects"
              sx={{ color: "primary.dark", textDecoration: "none", mr: "auto" }}
            >
              <Logo compact />
            </Box>
            {pathname !== "/projects/new" && (
              <Button component={Link} to="/projects/new" variant="contained" startIcon={<AddIcon />}>
                New project
              </Button>
            )}
            <Typography
              variant="body2"
              color="text.secondary"
              noWrap
              sx={{ display: { xs: "none", sm: "block" }, maxWidth: 180 }}
            >
              {user.username}
            </Typography>
            <Tooltip title="Sign out">
              <IconButton onClick={logout} aria-label="Sign out" edge="end">
                <LogoutIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Toolbar>
        </Container>
      </AppBar>
      <Container component="main" maxWidth="lg" sx={{ py: { xs: 3, md: 5 } }}>
        <Outlet />
      </Container>
    </>
  );
}
