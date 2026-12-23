import { Workspace } from "./workspace";
import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import { Button } from "./pro/button-clean";
import { TextField } from "./pro/text-field-clean";
import "./style.css";

export async function api(path: string, body?: unknown) {
  const r = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  if (!r.ok) throw Error((await r.json()).detail || "Request denied");
  return r.json();
}
function App() {
  const [password, setPassword] = useState(""),
    [status, set] = useState(""),
    [signed, sign] = useState(false);
  useEffect(() => {
    api("me")
      .then(() => sign(true))
      .catch(() => {});
  }, []);
  if (signed) return <Workspace />;
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        try {
          await api("login", { password });
          setPassword("");
          sign(true);
        } catch (error) {
          set(error instanceof Error && error.message.includes("one minute") ? error.message : "Sign-in failed. Check the workspace password.");
        }
      }}
    >
      <small>PRIVATE WORKSPACE</small>
      <h1>Sign in</h1>
      <TextField
        aria-label="Workspace password" autoComplete="current-password" required
        type="password"
        placeholder="Workspace password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
      />
      <Button type="submit">Sign in</Button>
      <p role="status">{status}</p>
    </form>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
