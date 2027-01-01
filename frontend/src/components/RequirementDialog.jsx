import {
  Alert,
  Autocomplete,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  TextField,
} from "@mui/material";
import { Form, Formik } from "formik";
import * as yup from "yup";
import { errorMessage } from "../api/client";
import { KINDS } from "../api/projects";
import FormikTextField from "./FormikTextField";

const schema = yup.object({
  title: yup.string().trim().required("Describe what the system must do"),
  code: yup.string().trim().max(255),
  depends_on: yup.array().of(yup.string()),
});

export default function RequirementDialog({ requirement, others, defaultKind, onSave, onClose }) {
  const titles = new Map(others.map((item) => [item.code, item.title]));

  const submit = async (values, { setStatus }) => {
    try {
      await onSave(schema.cast(values));
    } catch (error) {
      setStatus(errorMessage(error));
    }
  };

  return (
    <Dialog open onClose={onClose} disableRestoreFocus fullWidth maxWidth="sm">
      <Formik
        initialValues={{
          kind: requirement?.kind ?? defaultKind,
          code: requirement?.code ?? "",
          title: requirement?.title ?? "",
          priority: requirement?.priority ?? "Medium",
          depends_on: requirement?.depends_on ?? [],
        }}
        validationSchema={schema}
        onSubmit={submit}
      >
        {({ isSubmitting, status, values, setFieldValue }) => (
          <Form noValidate>
            <DialogTitle>
              {requirement ? `Edit ${requirement.code}` : "Add requirement"}
            </DialogTitle>
            <DialogContent>
              <Stack spacing={2.5} sx={{ pt: 1 }}>
                {status && <Alert severity="error">{status}</Alert>}
                {!requirement && (
                  <FormikTextField name="kind" label="Type" select>
                    {Object.entries(KINDS).map(([kind, { label }]) => (
                      <MenuItem key={kind} value={kind}>
                        {label}
                      </MenuItem>
                    ))}
                  </FormikTextField>
                )}
                <FormikTextField name="title" label="Requirement" multiline minRows={3} autoFocus />
                <Stack direction={{ xs: "column", sm: "row" }} spacing={2.5}>
                  <FormikTextField
                    name="code"
                    label="Code"
                    placeholder={KINDS[values.kind].codeExample}
                    helperText="Leave empty to number it automatically"
                  />
                  <FormikTextField name="priority" label="Priority" select>
                    {["High", "Medium", "Low"].map((priority) => (
                      <MenuItem key={priority} value={priority}>
                        {priority}
                      </MenuItem>
                    ))}
                  </FormikTextField>
                </Stack>
                <Autocomplete
                  multiple
                  disableCloseOnSelect
                  options={[...titles.keys()]}
                  getOptionLabel={(code) => code}
                  // Typing finds a requirement by its code or by its text.
                  filterOptions={(codes, { inputValue }) =>
                    codes.filter((code) =>
                      `${code} ${titles.get(code)}`.toLowerCase().includes(inputValue.toLowerCase()),
                    )
                  }
                  renderOption={({ key, ...props }, code) => (
                    <li key={key} {...props}>
                      {code}: {titles.get(code)}
                    </li>
                  )}
                  value={values.depends_on}
                  onChange={(_, codes) => setFieldValue("depends_on", codes)}
                  slotProps={{ paper: { elevation: 8 } }}
                  renderInput={(params) => <TextField {...params} label="Depends on (optional)" />}
                />
              </Stack>
            </DialogContent>
            <DialogActions sx={{ p: 2 }}>
              <Button onClick={onClose} color="inherit">
                Cancel
              </Button>
              <Button type="submit" variant="contained" disabled={isSubmitting}>
                {requirement ? "Save changes" : "Add requirement"}
              </Button>
            </DialogActions>
          </Form>
        )}
      </Formik>
    </Dialog>
  );
}
