import EditIcon from "@mui/icons-material/EditOutlined";
import {
  Box,
  Button,
  Card,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { useState } from "react";
import { databaseDiagram, listRelationships } from "../utils/diagrams";
import { downloadFile } from "../utils/download";
import { describeColumn, putTable, removeTable } from "../utils/tables";
import Diagram from "./Diagram";
import TableDialog from "./TableDialog";
import { useNotify } from "./notification";

/** The database part of a design. `onSave(tables)` stores a changed list of tables. */
export default function DatabaseDesign({ design, filePrefix, canEdit, onSave }) {
  const { tables } = design.content;
  const [editing, setEditing] = useState(null); // { table? } while the form is open
  const relationships = listRelationships(tables);

  const save = async (newTables) => {
    await onSave(newTables);
    setEditing(null);
  };

  return (
    <>
      <Diagram
        text={databaseDiagram(design.content)}
        title="Database diagram"
        fileName={`${filePrefix}-database`}
      />
      <Box sx={{ display: "flex", alignItems: "center", mt: 4, mb: 2 }}>
        <Typography variant="h2" component="h3" sx={{ flex: 1 }}>
          Tables ({tables.length})
        </Typography>
        {canEdit && (
          <Button variant="outlined" onClick={() => setEditing({})}>
            Add table
          </Button>
        )}
      </Box>
      <Box
        sx={{
          display: "grid",
          gap: 2,
          gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "repeat(2, minmax(0, 1fr))" },
        }}
      >
        {tables.map((table) => (
          <Card key={table.name} sx={{ overflowX: "auto" }}>
            <Box sx={{ display: "flex", alignItems: "start", p: 2, pb: 1 }}>
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography variant="h3" component="h4" sx={{ overflowWrap: "anywhere" }}>
                  {table.name}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {table.description}
                </Typography>
              </Box>
              {canEdit && (
                <IconButton
                  size="small"
                  aria-label={`Edit table ${table.name}`}
                  onClick={() => setEditing({ table })}
                >
                  <EditIcon fontSize="small" />
                </IconButton>
              )}
            </Box>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Column</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>Rules</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {table.columns.map((column) => (
                  <TableRow key={column.name} sx={{ "&:last-child td": { border: 0 } }}>
                    <TableCell sx={{ fontWeight: column.primary_key ? 700 : 400 }}>
                      {column.name}
                    </TableCell>
                    <TableCell>{column.type}</TableCell>
                    <TableCell>{describeColumn(column)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        ))}
      </Box>

      <Typography variant="h2" component="h3" sx={{ mt: 4, mb: 1 }}>
        Relationships ({relationships.length})
      </Typography>
      <Box component="ul" sx={{ listStyle: "none", m: 0, p: 0 }}>
        {relationships.map((item) => (
          <Typography
            key={`${item.table}.${item.column}`}
            component="li"
            sx={{ py: 1, borderTop: 1, borderColor: "divider", overflowWrap: "anywhere" }}
          >
            {describeRelationship(item)}
          </Typography>
        ))}
      </Box>

      <DatabaseCode design={design} filePrefix={filePrefix} />

      {editing && (
        <TableDialog
          table={editing.table}
          tableNames={tables.map(({ name }) => name)}
          onSave={(table) => save(putTable(tables, editing.table?.name, table))}
          onDelete={() => save(removeTable(tables, editing.table.name))}
          onClose={() => setEditing(null)}
        />
      )}
    </>
  );
}

function describeRelationship({ table, column, target, oneToOne, optional }) {
  const kind = oneToOne ? "One to one" : "One to many";
  const many = oneToOne ? `at most one row in ${table}` : `many rows in ${table}`;
  const end = optional ? ` ${column} can be empty.` : "";
  return (
    <>
      <strong>{kind}:</strong> one row in {target} can have {many}, through {column}.{end}
    </>
  );
}

function DatabaseCode({ design, filePrefix }) {
  const notify = useNotify();
  const [language, setLanguage] = useState("django");
  const [code, file] =
    language === "django"
      ? [design.django_models, "models.py"]
      : [design.sql, `${filePrefix}-database.sql`];

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      notify("Code copied");
    } catch {
      notify("The browser did not allow copying. Download the file instead.", "error");
    }
  };

  return (
    <>
      <Typography variant="h2" component="h3" sx={{ mt: 4, mb: 1.5 }}>
        Code for these tables
      </Typography>
      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1, mb: 1.5 }}>
        <ToggleButtonGroup
          exclusive
          size="small"
          value={language}
          onChange={(_, value) => value && setLanguage(value)}
          aria-label="Language"
        >
          <ToggleButton value="django" sx={{ textTransform: "none", px: 2 }}>
            Django models
          </ToggleButton>
          <ToggleButton value="sql" sx={{ textTransform: "none", px: 2 }}>
            PostgreSQL
          </ToggleButton>
        </ToggleButtonGroup>
        <Button onClick={copy}>Copy</Button>
        <Button onClick={() => downloadFile(new Blob([code], { type: "text/plain" }), file)}>
          Download {language === "django" ? "models.py" : "SQL"}
        </Button>
      </Box>
      <Box
        component="pre"
        tabIndex={0}
        sx={{
          m: 0,
          p: 2,
          maxHeight: 420,
          overflow: "auto",
          bgcolor: "#15145e",
          color: "#eeeefb",
          borderRadius: 1,
          fontSize: "0.85rem",
          lineHeight: 1.6,
        }}
      >
        {code}
      </Box>
    </>
  );
}
