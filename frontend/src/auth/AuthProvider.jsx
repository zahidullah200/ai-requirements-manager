import { useCallback, useEffect, useMemo, useState } from "react";
import client, { onSessionExpired, tokenStore } from "../api/client";
import { AuthContext } from "./context";

export default function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(tokenStore.get()));

  const clearSession = useCallback(() => {
    tokenStore.clear();
    setUser(null);
  }, []);

  useEffect(() => onSessionExpired(clearSession), [clearSession]);

  useEffect(() => {
    if (!tokenStore.get()) return;
    client
      .get("auth/me/")
      .then((response) => setUser(response.data))
      .catch(() => {}) // An expired token is cleared by onSessionExpired.
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo(() => {
    const signIn = async (path, values) => {
      const { data } = await client.post(path, values);
      tokenStore.set(data.token);
      setUser(data.user);
    };
    return {
      user,
      loading,
      login: (values) => signIn("auth/login/", values),
      register: (values) => signIn("auth/register/", values),
      logout: async () => {
        await client.post("auth/logout/").catch(() => {});
        clearSession();
      },
    };
  }, [user, loading, clearSession]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
