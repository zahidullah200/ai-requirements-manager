import DeleteIcon from "@mui/icons-material/DeleteOutline";
import {
  Alert,
  Box,
  Button,
  Checkbox,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  IconButton,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { useState } from "react";
import { errorMessage } from "../api/client";

const TYPES = [
  "integer",
  "varchar",
  "text",
  "boolean",
  "date",
  "time",
  "datetime",
  "decimal",
  "float",
  "json",
  "uuid",
];
const emptyColumn = () => ({
  name: "",
  type: "varchar",
  primary_key: false,
  unique: false,
  nullable: false,
  references: "",
});
const KEY = { ...emptyColumn(), name: "id", type: "integer", primary_key: true };

/** Adds a table or changes `table`. `tableNames` are the tables a column can refer to. */
export default function TableDialog({ table, tableNames, onSave, onDelete, onClose }) {
  const [name, setName] = useState(table?.name ?? "");
  const [description, setDescription] = useState(table?.description ?? "");
  const [columns, setColumns] = useState(() =>
    (table?.columns ?? [KEY, emptyColumn()]).map((column, key) => ({ ...column, key })),
  );
  const [nextKey, setNextKey] = useState(columns.length);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const change = (key, values) =>
    setColumns(columns.map((column) => (column.key === key ? { ...column, ...values } : column)));

  const attempt = async (task) => {
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (reason) {
      setError(errorMessage(reason));
      setBusy(false);
    }
  };

  const submit = (event) => {
    event.preventDefault();
    attempt(() =>
      onSave({
        name: name.trim(),
        description: description.trim(),
        // eslint-disable-next-line no-unused-vars
        columns: columns.map(({ key, ...column }) => column),
      }),
    );
  };

  return (
    <Dialog open onClose={onClose} disableRestoreFocus fullWidth maxWidth="md">
      <form onSubmit={submit}>
        <DialogTitle>{table ? `Edit ${table.name}` : "Add table"}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ pt: 1 }}>
            {error && <Alert severity="error">{error}</Alert>}
            <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2 }}>
              <TextField
                required
                autoFocus
                label="Table name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                sx={{ flex: "1 1 200px" }}
              />
              <TextField
                label="What one row is"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                sx={{ flex: "2 1 260px" }}
                slotProps={{ htmlInput: { maxLength: 255 } }}
              />
            </Box>
            <Typography variant="h3">Columns</Typography>
            {columns.map((column) => (
              <Box
                key={column.key}
                sx={{ display: "flex", flexWrap: "wrap", gap: 1.5, alignItems: "center" }}
              >
                <TextField
                  required
                  size="small"
                  label="Name"
                  value={column.name}
                  disabled={column.primary_key}
                  onChange={(event) => change(column.key, { name: event.target.value })}
                  sx={{ flex: "2 1 160px" }}
                />
                <TextField
                  select
                  size="small"
                  label="Type"
                  value={column.type}
                  // A reference always has the type of the key it points to.
                  disabled={column.primary_key || Boolean(column.references)}
                  onChange={(event) => change(column.key, { type: event.target.value })}
                  sx={{ flex: "1 1 110px" }}
                >
                  {TYPES.map((type) => (
                    <MenuItem key={type} value={type}>
                      {type}
                    </MenuItem>
                  ))}
                </TextField>
                {column.primary_key ? (
                  <Typography color="text.secondary" sx={{ flex: "3 1 330px" }}>
                    Primary key
                  </Typography>
                ) : (
                  <>
                    <TextField
                      select
                      size="small"
                      label="Refers to"
                      value={column.references}
                      onChange={(event) => change(column.key, { references: event.target.value })}
                      sx={{ flex: "1 1 130px" }}
                    >
                      <MenuItem value="">No table</MenuItem>
                      {tableNames.map((target) => (
                        <MenuItem key={target} value={target}>
                          {target}
                        </MenuItem>
                      ))}
                    </TextField>
                    <FormControlLabel
                      label="Unique"
                      control={
                        <Checkbox
                          size="small"
                          checked={column.unique}
                          onChange={(event) => change(column.key, { unique: event.target.checked })}
                        />
                      }
                      sx={{ mr: 0 }}
                    />
                    <FormControlLabel
                      label="Optional"
                      control={
                        <Checkbox
                          size="small"
                          checked={column.nullable}
                          onChange={(event) =>
                            change(column.key, { nullable: event.target.checked })
                          }
                        />
                      }
                      sx={{ mr: 0 }}
                    />
                    <IconButton
                      size="small"
                      aria-label={`Remove column ${column.name}`}
                      onClick={() => setColumns(columns.filter(({ key }) => key !== column.key))}
                    >
                      <DeleteIcon fontSize="small" />
                    </IconButton>
                  </>
                )}
              </Box>
            ))}
            <Button
              sx={{ alignSelf: "start" }}
              onClick={() => {
                setColumns([...columns, { ...emptyColumn(), key: nextKey }]);
                setNextKey(nextKey + 1);
              }}
            >
              Add column
            </Button>
          </Stack>
        </DialogContent>
        <DialogActions sx={{ p: 2 }}>
          {table && (
            <Button
              color="error"
              disabled={busy}
              onClick={() => attempt(onDelete)}
              sx={{ mr: "auto" }}
            >
              Delete table
            </Button>
          )}
          <Button onClick={onClose} color="inherit">
            Cancel
          </Button>
          <Button type="submit" variant="contained" disabled={busy}>
            {table ? "Save table" : "Add table"}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}
