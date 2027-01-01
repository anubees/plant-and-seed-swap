// App-wide state: the API config, who is signed in, and one error banner.
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { getConfig, signedInMe } from "./api";
import { startFirebase, watchUser } from "./auth";
import type { Config, Me } from "./types";

interface Session {
  config: Config;
  me: Me | null;
  authReady: boolean;
  error: string;
  setError: (message: string) => void;
}

const SessionContext = createContext<Session | null>(null);

export function useSession(): Session {
  const s = useContext(SessionContext);
  if (!s) throw new Error("useSession outside SessionProvider");
  return s;
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<Config | null>(null);
  const [me, setMe] = useState<Me | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getConfig().then(setConfig).catch((e: Error) => setError("Can't reach the server: " + e.message));
  }, []);

  useEffect(() => {
    if (!config) return;
    if (!startFirebase(config.firebase)) {
      setError("Sign-in isn't set up yet (FIREBASE_API_KEY is missing on the server).");
      setAuthReady(true);
      return;
    }
    return watchUser(async (user) => {
      setMe(null);
      if (user) {
        try {
          setMe(await signedInMe());
        } catch (e) {
          setError("The server couldn't verify your sign-in: " + (e as Error).message);
        }
      }
      setAuthReady(true);
    });
  }, [config]);

  if (!config) return <main className="page">{error ? <p className="flash">{error}</p> : <p className="meta">Loading…</p>}</main>;
  return (
    <SessionContext.Provider value={{ config, me, authReady, error, setError }}>{children}</SessionContext.Provider>
  );
}
