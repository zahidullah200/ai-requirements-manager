import { createContext, useContext } from "react";

export const NotificationContext = createContext(() => {});

/** Returns notify(message, severity = "success"). */
export const useNotify = () => useContext(NotificationContext);
