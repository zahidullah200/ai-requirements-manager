import CheckIcon from "@mui/icons-material/Check";
import CloseIcon from "@mui/icons-material/Close";
import { Alert, Box, Button, Link, Stack, Typography } from "@mui/material";
import { Form, Formik } from "formik";
import { Link as RouterLink } from "react-router";
import * as yup from "yup";
import { errorMessage } from "../api/client";
import { useAuth } from "../auth/context";
import FormikTextField from "../components/FormikTextField";
import Logo from "../components/Logo";
import { INK } from "../theme";

const EXAMPLES = [
  { code: "FR-01", text: "Parents can view their child's attendance.", accepted: true },
  { code: "FR-02", text: "Teachers can record grades for each class.", accepted: true },
  { code: "FR-03", text: "Visitors can edit the school timetable.", accepted: false },
];

const loginSchema = yup.object({
  username: yup.string().required("Enter your username"),
  password: yup.string().required("Enter your password"),
});
const registerSchema = loginSchema.shape({
  email: yup.string().email("Enter a valid email address"),
  password: yup.string().min(8, "Use at least 8 characters").required("Choose a password"),
});

export default function AuthPage({ mode }) {
  const auth = useAuth();
  const isLogin = mode === "login";

  const submit = async (values, { setStatus }) => {
    try {
      await (isLogin ? auth.login(values) : auth.register(values));
    } catch (error) {
      setStatus(errorMessage(error));
    }
  };

  return (
    <Box sx={{ display: "grid", gridTemplateColumns: { md: "1.1fr 1fr" }, gridTemplateRows: { xs: "auto 1fr", md: "1fr" }, minHeight: "100vh" }}>
      <Box
        sx={{
          bgcolor: INK,
          color: "#fff",
          p: { xs: 3, md: 7 },
          display: "flex",
          flexDirection: "column",
          gap: 5,
        }}
      >
        <Logo light />
        <Box sx={{ my: { md: "auto" }, maxWidth: 520 }}>
          <Typography variant="h1" sx={{ fontSize: { xs: "1.75rem", md: "2.75rem" } }}>
            From an idea to reviewed requirements
          </Typography>
          <Typography sx={{ mt: 2, color: "#c9cbf3", fontSize: "1.05rem" }}>
            Describe the system you want to build. The AI drafts the requirements, and you decide
            which ones stay.
          </Typography>
          <Stack
            component="ul"
            spacing={1.5}
            sx={{ listStyle: "none", p: 0, mt: 5, display: { xs: "none", md: "flex" } }}
          >
            {EXAMPLES.map(({ code, text, accepted }) => (
              <Box
                key={code}
                component="li"
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: 2,
                  p: 2,
                  borderRadius: "12px",
                  bgcolor: "#ffffff14",
                }}
              >
                <Typography variant="body2" sx={{ fontWeight: 650, color: "#aab0f5" }}>
                  {code}
                </Typography>
                <Typography
                  sx={{ flex: 1, ...(!accepted && { color: "#b4b6e0", textDecoration: "line-through" }) }}
                >
                  {text}
                </Typography>
                {accepted ? (
                  <CheckIcon titleAccess="Accepted" sx={{ color: "#7fdcab" }} />
                ) : (
                  <CloseIcon titleAccess="Rejected" sx={{ color: "#f5a3a3" }} />
                )}
              </Box>
            ))}
          </Stack>
        </Box>
      </Box>

      <Box component="main" sx={{ display: "grid", placeItems: { xs: "start center", md: "center" }, p: 3 }}>
        <Box sx={{ width: "100%", maxWidth: 380 }}>
          <Typography variant="h1" component="h2" sx={{ fontSize: "1.6rem", mb: 3 }}>
            {isLogin ? "Sign in" : "Create your account"}
          </Typography>
          <Formik
            initialValues={{ username: "", password: "", ...(!isLogin && { email: "" }) }}
            validationSchema={isLogin ? loginSchema : registerSchema}
            onSubmit={submit}
          >
            {({ isSubmitting, status }) => (
              <Form noValidate>
                <Stack spacing={2.5}>
                  {status && <Alert severity="error">{status}</Alert>}
                  <FormikTextField name="username" label="Username" autoComplete="username" autoFocus />
                  {!isLogin && (
                    <FormikTextField name="email" label="Email (optional)" type="email" autoComplete="email" />
                  )}
                  <FormikTextField
                    name="password"
                    label="Password"
                    type="password"
                    autoComplete={isLogin ? "current-password" : "new-password"}
                    helperText={isLogin ? undefined : "At least 8 characters, not only numbers"}
                  />
                  <Button type="submit" variant="contained" size="large" disabled={isSubmitting}>
                    {isLogin ? "Sign in" : "Create account"}
                  </Button>
                </Stack>
              </Form>
            )}
          </Formik>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 3 }}>
            {isLogin ? "New here? " : "Already have an account? "}
            <Link component={RouterLink} to={isLogin ? "/register" : "/login"}>
              {isLogin ? "Create an account" : "Sign in"}
            </Link>
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}
