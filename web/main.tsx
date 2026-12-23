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
  const [email, setEmail] = useState(""),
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
          await api("login", { email });
          set("Check your local inbox.");
        } catch {
          set("Access denied.");
        }
      }}
    >
      <small>PRIVATE WORKSPACE</small>
      <h1>Sign in</h1>
      <TextField
        aria-label="Email"
        type="email"
        placeholder="Email address"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <Button type="submit">Send magic link</Button>
      <p role="status">{status}</p>
    </form>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
