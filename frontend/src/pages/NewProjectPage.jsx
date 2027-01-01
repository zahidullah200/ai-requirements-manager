import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  LinearProgress,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { Form, Formik } from "formik";
import { useNavigate } from "react-router";
import * as yup from "yup";
import { errorMessage } from "../api/client";
import { createProject, generateProject } from "../api/projects";
import FormikTextField from "../components/FormikTextField";
import { useNotify } from "../components/notification";

const EXAMPLES = [
  {
    name: "School management system",
    brief:
      "Teachers record attendance and grades. Parents follow their child's progress. The office manages enrolment and fees.",
  },
  {
    name: "Clinic appointment system",
    brief:
      "Patients book and cancel appointments online. Doctors see their daily schedule. Reception sends reminders.",
  },
  {
    name: "Gym membership system",
    brief:
      "Members buy plans and book classes. Trainers manage their timetable. The owner tracks payments and attendance.",
  },
];

const DETAIL_LEVELS = [
  { value: "short", label: "Short", count: 20 },
  { value: "standard", label: "Standard", count: 40 },
  { value: "detailed", label: "Detailed", count: 65 },
];

const schema = yup.object({
  name: yup.string().trim().max(255).required("Enter a name for the system"),
  brief: yup.string().trim().max(4000, "Use at most 4000 characters"),
});

export default function NewProjectPage() {
  const navigate = useNavigate();
  const notify = useNotify();

  const submit = async (values, { setStatus }) => {
    setStatus(null);
    try {
      const { mode, ...data } = values;
      const project = await (mode === "blank" ? createProject : generateProject)(schema.cast(data));
      notify(mode === "blank" ? "Project created" : `${project.requirement_count} requirements drafted`);
      navigate(`/projects/${project.id}`);
    } catch (error) {
      setStatus(errorMessage(error));
    }
  };

  return (
    <Box sx={{ maxWidth: 720, mx: "auto" }}>
      <Typography variant="h1">New project</Typography>
      <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
        The more you say about the users and what they need to do, the more specific the
        requirements will be.
      </Typography>

      <Formik
        initialValues={{ name: "", brief: "", detail: "standard", mode: "ai" }}
        validationSchema={schema}
        onSubmit={submit}
      >
        {({ isSubmitting, status, values, setValues, setFieldValue, submitForm }) => {
          const start = async (mode) => {
            await setFieldValue("mode", mode);
            await submitForm();
          };
          const generating = isSubmitting && values.mode === "ai";

          return (
            <Form
              noValidate
              onSubmit={(event) => {
                event.preventDefault();
                start("ai");
              }}
            >
              <Card sx={{ p: { xs: 2, sm: 3 } }}>
                <Stack spacing={2.5}>
                  {status && <Alert severity="error">{status}</Alert>}
                  <Box>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      Try an example
                    </Typography>
                    <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1 }}>
                      {EXAMPLES.map((example) => (
                        <Chip
                          key={example.name}
                          label={example.name}
                          variant="outlined"
                          disabled={isSubmitting}
                          onClick={() => setValues({ ...values, ...example })}
                        />
                      ))}
                    </Box>
                  </Box>
                  <FormikTextField name="name" label="System name" disabled={isSubmitting} />
                  <FormikTextField
                    name="brief"
                    label="What should it do, and who uses it?"
                    multiline
                    minRows={6}
                    disabled={isSubmitting}
                  />
                  <Box>
                    <Typography id="detail-label" sx={{ fontWeight: 600, mb: 1 }}>
                      How detailed should it be?
                    </Typography>
                    <ToggleButtonGroup
                      exclusive
                      size="small"
                      value={values.detail}
                      onChange={(_, value) => value && setFieldValue("detail", value)}
                      disabled={isSubmitting}
                      aria-labelledby="detail-label"
                    >
                      {DETAIL_LEVELS.map(({ value, label }) => (
                        <ToggleButton key={value} value={value} sx={{ textTransform: "none", px: 2 }}>
                          {label}
                        </ToggleButton>
                      ))}
                    </ToggleButtonGroup>
                    <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                      About {DETAIL_LEVELS.find(({ value }) => value === values.detail).count}{" "}
                      requirements. More detail takes longer.
                    </Typography>
                  </Box>
                  {generating && (
                    <Box role="status">
                      <LinearProgress />
                      <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                        Writing the requirements. This can take a few minutes, so keep this page open.
                      </Typography>
                    </Box>
                  )}
                  <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1.5 }}>
                    <Button type="submit" variant="contained" size="large" disabled={isSubmitting}>
                      Generate requirements
                    </Button>
                    <Button size="large" disabled={isSubmitting} onClick={() => start("blank")}>
                      Start with an empty document
                    </Button>
                  </Box>
                </Stack>
              </Card>
            </Form>
          );
        }}
      </Formik>
    </Box>
  );
}
