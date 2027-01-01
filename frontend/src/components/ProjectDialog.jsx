import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Stack } from "@mui/material";
import { Form, Formik } from "formik";
import * as yup from "yup";
import { errorMessage } from "../api/client";
import FormikTextField from "./FormikTextField";

const schema = yup.object({
  name: yup.string().trim().max(255).required("Enter a name"),
  introduction: yup.string().trim(),
  overview: yup.string().trim(),
});

export default function ProjectDialog({ project, onSave, onClose }) {
  const submit = async (values, { setStatus }) => {
    try {
      await onSave(schema.cast(values));
    } catch (error) {
      setStatus(errorMessage(error));
    }
  };

  return (
    <Dialog open onClose={onClose} disableRestoreFocus fullWidth maxWidth="md">
      <Formik
        initialValues={{
          name: project.name,
          introduction: project.introduction,
          overview: project.overview,
        }}
        validationSchema={schema}
        onSubmit={submit}
      >
        {({ isSubmitting, status }) => (
          <Form noValidate>
            <DialogTitle>Edit document</DialogTitle>
            <DialogContent>
              <Stack spacing={2.5} sx={{ pt: 1 }}>
                {status && <Alert severity="error">{status}</Alert>}
                <FormikTextField name="name" label="System name" />
                <FormikTextField name="introduction" label="Introduction" multiline minRows={4} maxRows={10} />
                <FormikTextField name="overview" label="Overall description" multiline minRows={4} maxRows={10} />
              </Stack>
            </DialogContent>
            <DialogActions sx={{ p: 2 }}>
              <Button onClick={onClose} color="inherit">
                Cancel
              </Button>
              <Button type="submit" variant="contained" disabled={isSubmitting}>
                Save changes
              </Button>
            </DialogActions>
          </Form>
        )}
      </Formik>
    </Dialog>
  );
}
