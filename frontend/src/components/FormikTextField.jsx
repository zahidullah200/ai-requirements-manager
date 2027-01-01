import { TextField } from "@mui/material";
import { useField } from "formik";

/** A MUI text field connected to the surrounding Formik form. */
export default function FormikTextField({ name, helperText, ...props }) {
  const [field, meta] = useField(name);
  const error = meta.touched && meta.error;
  return (
    <TextField
      fullWidth
      id={name}
      {...field}
      {...props}
      error={Boolean(error)}
      helperText={error || helperText}
    />
  );
}
