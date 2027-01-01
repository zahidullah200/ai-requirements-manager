import { Alert, Snackbar } from "@mui/material";
import { useCallback, useState } from "react";
import { NotificationContext } from "./notification";

export default function NotificationProvider({ children }) {
  const [notice, setNotice] = useState({ open: false, message: "", severity: "success" });

  const notify = useCallback(
    (message, severity = "success") => setNotice({ open: true, message, severity }),
    [],
  );
  const close = (_, reason) => {
    if (reason !== "clickaway") setNotice((current) => ({ ...current, open: false }));
  };

  return (
    <NotificationContext.Provider value={notify}>
      {children}
      <Snackbar open={notice.open} autoHideDuration={5000} onClose={close}>
        <Alert severity={notice.severity} variant="filled" onClose={close}>
          {notice.message}
        </Alert>
      </Snackbar>
    </NotificationContext.Provider>
  );
}
