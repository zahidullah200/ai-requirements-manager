import { createTheme } from "@mui/material/styles";

export const INK = "#15145e";

const theme = createTheme({
  palette: {
    primary: { main: "#3a39a8", dark: INK, light: "#eeeefb" },
    success: { main: "#1b7a4b", light: "#e3f4eb" },
    error: { main: "#b83232", light: "#fbe9e9" },
    warning: { main: "#8f5b00", light: "#fdf1d8" },
    background: { default: "#f6f7fb", paper: "#ffffff" },
    text: { primary: "#1b1c33", secondary: "#5b5e78" },
    divider: "#e3e5ef",
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: '"Inter Variable", system-ui, sans-serif',
    h1: { fontSize: "2rem", fontWeight: 700, letterSpacing: "-0.025em", lineHeight: 1.2 },
    h2: { fontSize: "1.25rem", fontWeight: 650, letterSpacing: "-0.01em" },
    h3: { fontSize: "1rem", fontWeight: 650 },
    button: { textTransform: "none", fontWeight: 600 },
  },
  components: {
    MuiButton: { defaultProps: { disableElevation: true } },
    MuiPaper: {
      defaultProps: { elevation: 0 },
      styleOverrides: { root: { backgroundImage: "none" } },
    },
    MuiCard: {
      defaultProps: { variant: "outlined" },
      styleOverrides: { root: { borderRadius: 14 } },
    },
    MuiDialog: { styleOverrides: { paper: { borderRadius: 16 } } },
    MuiOutlinedInput: { styleOverrides: { root: { backgroundColor: "#fff" } } },
  },
});

export default theme;
