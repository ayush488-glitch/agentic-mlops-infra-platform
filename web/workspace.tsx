import { useState, useEffect, useRef, ReactNode } from "react";
import {
  PencilEdit02Icon,
  Plug01Icon,
  Message01Icon,
  WorkflowSquare01Icon,
  AiBrain01Icon,
  CheckmarkBadge01Icon,
  Analytics01Icon,
  Folder01Icon,
} from "@hugeicons/core-free-icons";
import {
  Home,
  Connect,
  Inbox,
  Flow,
  Agents,
  Evals,
  Monitor,
  AppShell,
  sections,
} from "./screens";
import { Button } from "./pro/button-clean";
import { activity } from "./activity";
import { api } from "./main";

const pages = [
  "New request",
  "Integrations",
  "Clarifications",
  "Pipeline",
  "Agent activity",
  "Experiments",
  "Monitoring",
];
const nav = [
  PencilEdit02Icon,
  Plug01Icon,
  Message01Icon,
  WorkflowSquare01Icon,
  AiBrain01Icon,
  CheckmarkBadge01Icon,
  Analytics01Icon,
].map((icon, i) => ({ icon, label: pages[i] }));
const project = "Customer churn";
const goal = "Predict which subscribers will cancel in the next 30 days.";
const percent = (v: number) => (v == null ? "—" : +(100 * v).toFixed(1) + "%");
const types = [
  "schedule",
  "validate",
  "calc",
  "database",
  "agent",
  "validate",
  "database",
  "http",
  "http",
  "agent",
  "validate",
  "agent",
];
const titles: Record<string, string> = {
  Prepare: "Prepare features",
  Version: "Version data",
  Experiment: "Train",
  "Detect change": "Check drift",
  Retrain: "Retrain and compare",
};
function Detail({ value }: { value: any }) {
  return <pre>{JSON.stringify(value, null, 2)}</pre>;
}

export function Workspace() {
  const [page, go] = useState(0),
    [item, set] = useState<any>(),
    [ids, list] = useState<string[]>([]);
  const [report, measure] = useState<any>({}),
    [link, connect] = useState<any>(),
    [notice, say] = useState("");
  const [panel, open] = useState<ReactNode>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const id = item?.id,
    plan = item?.plan,
    ops = item?.operations || {},
    last = item?.events.at(-1);
  const result = (name: string) => ops[name]?.receipt?.result;
  const done = Object.values(ops).filter(
      (o: any) => o.status === "done",
    ).length,
    finished = done === 12;
  const paused = last?.paused || last?.receipt?.status === "unknown";
  const version = result("Register")?.version.split(":").at(-1) ?? "Local";
  const active = !!item?.approval && !finished && !paused;
  function close() {
    open(null);
  }
  useEffect(() => {
    if (panel) dialog.current?.showModal();
    else dialog.current?.close();
  }, [panel]);
  async function act(fn: () => Promise<void>, msg = "") {
    say(msg);
    try {
      await fn();
      say("");
    } catch (e) {
      say(String(e));
    }
  }
  function navigate(label: string) {
    const n = pages.indexOf(label);
    if (n >= 0) {
      close();
      go(n);
    } else if (label === "Tasks") go(3);
  }
  function choose(r: any) {
    set(r);
    measure({});
    localStorage.setItem("request", r.id);
    go(r.plan.question ? 2 : 3);
    close();
  }
  async function select(k: string) {
    choose(await api("requests/" + k));
  }
  useEffect(() => {
    act(async () => {
      const keys = await api("requests");
      list(keys);
      const k = localStorage.getItem("request");
      if (k && keys.includes(k)) await select(k);
    });
  }, []);
  useEffect(() => {
    if (!active) return;
    let ok = true;
    const timer = setInterval(
      () =>
        api("requests/" + id)
          .then((r) => {
            if (ok) set(r);
          })
          .catch(() => say("Connection interrupted. Refresh to reconcile.")),
      2000,
    );
    return () => {
      ok = false;
      clearInterval(timer);
    };
  }, [id, active]);
  useEffect(() => {
    if (!id || !result("Evaluate") || ![5, 6].includes(page)) return;
    let ok = true;
    act(async () => {
      const data = await api("requests/" + id + "/report");
      if (ok) measure(data);
    }, "Checking the saved results…");
    return () => {
      ok = false;
    };
  }, [id, page, done]);
  const submit = (text: string) =>
    act(async () => {
      const r = await api("requests", { goal: text });
      list([r.id, ...ids]);
      choose(r);
    }, "Reading the request…");
  function send(text: string) {
    const shortcuts: Record<string, number> = {
      "Connect data": 1,
      "Review pipeline": 3,
      "Compare models": 5,
      "View monitoring": 6,
      "Watch agents": 4,
      "Choose tools": 1,
    };
    if (text in shortcuts) go(shortcuts[text]);
    else submit(text === "Predict churn" ? goal : text);
  }
  function permission(revoke = false) {
    act(async () => {
      set(
        await api("requests/" + id, {
          consent: true,
          digest: item.digest,
          revoke,
        }),
      );
      close();
      go(3);
    });
  }
  const review = () => {
    if (!id || plan.question) {
      go(id ? 2 : 0);
      return;
    }
    open(
      <>
        <h2>Review approvals</h2>
        <p>
          Request {id.slice(0, 8)} · {done}/12 verified
        </p>
        <p>
          Read 9,000 synthetic subscriptions from Tiger Data. Compare two
          classifiers locally, check the pinned W&amp;B artifact and private
          MLflow service, and compare one retrained candidate.
        </p>
        <p>
          Demo only · 150 contacts per 1,000. Estimated benefit 10 units per
          cancellation caught and cost 2 per contact. Haiku calls count against
          the shared $5 limit. No publication or promotion.
        </p>
        {paused && (
          <p>
            Paused · {last.paused || last.receipt?.error || "Unknown outcome"}
          </p>
        )}
        <footer>
          {!finished && !active && (
            <Button onClick={() => permission()}>
              {item.approval ? "Resume checks" : "Approve and run"}
            </Button>
          )}
          {active && (
            <Button onClick={() => permission(true)}>Revoke permission</Button>
          )}
          {finished && (
            <Button onClick={() => navigate("Experiments")}>
              View experiments
            </Button>
          )}
          <Button variant="secondary" onClick={() => navigate("New request")}>
            Revise goal
          </Button>
        </footer>
      </>,
    );
  };
  function inspect(name: string) {
    open(
      <>
        <h2>{name}</h2>
        <p>
          Read schema and up to five rows from rehearsal.subscriptions. Verify
          W&amp;B sign-in, tracking and registry access separately. No
          provisioning or upload.
        </p>
        {link && <Detail value={link} />}
        <Button
          onClick={() =>
            act(async () => {
              const r = await api("connect", {
                table: "rehearsal.subscriptions",
                consent: true,
              });
              connect(r);
              open(
                <>
                  <h2>Connection checks</h2>
                  <Detail value={r} />
                </>,
              );
            }, "Checking both services…")
          }
        >
          Allow sample and check connections
        </Button>
      </>,
    );
  }
  const nodes = (plan?.steps || []).map((s: any, i: number) => {
    const row = Math.floor(i / 3),
      state = ops[s.name]?.status;
    const role =
      item.events.findLast(
        (e: any) =>
          e.step === s.name && e.phase === "route" && e.choice !== "invalid",
      )?.choice || s.role;
    return {
      id: s.name,
      type: types[i],
      title: i + 1 + ". " + (titles[s.name] || s.name),
      owner: role + " agent",
      status:
        state === "done"
          ? "Done"
          : state === "pending"
            ? "Running"
            : state === "unknown"
              ? "Unknown"
              : last.step === s.name && paused
                ? "Paused"
                : "Planned",
      description:
        s.tool +
        " · " +
        (s.name === "Ingest"
          ? "9,000 rows"
          : s.name === "Serve"
            ? "Private API"
            : s.name === "Version"
              ? "Dated splits"
              : s.trigger),
      why: s.result,
      x: (row % 2 ? 2 - (i % 3) : i % 3) * 315,
      y: row * 185,
      config: { source: s.trigger, instructions: s.result },
    };
  });
  const edges = nodes
    .slice(1)
    .map((n: any, i: number) => ({
      id: "e" + i,
      from: nodes[i].id,
      to: n.id,
      port: "out",
    }));
  function step(name: string) {
    const s = plan.steps.find((x: any) => x.name === name);
    if (!s) return;
    const logs = item.events.filter((e: any) => e.step === name);
    open(
      <>
        <h2>
          {name} · {s.tool}
        </h2>
        <p>
          {s.trigger} · {s.result}
        </p>
        <p>
          Input ·{" "}
          {s.trigger === "On approval"
            ? plan.source
            : s.trigger.replace("After ", "")}{" "}
          · Model usage $
          {(
            logs.reduce((a: number, e: any) => a + (e.cost || 0), 0) / 1e6
          ).toFixed(5)}
        </p>
        {logs.map((e: any, i: number) => (
          <details key={i}>
            <summary>
              {e.at.slice(11, 19)} · {e.phase || e.role || "Tool"} ·{" "}
              {e.choice ||
                e.receipt?.status ||
                e.paused ||
                e.permission ||
                "Attempt"}
            </summary>
            <Detail value={e} />
          </details>
        ))}
        <footer>
          <Button onClick={() => navigate("Agent activity")}>
            View agent activity
          </Button>
        </footer>
      </>,
    );
  }
  const shell: any = {
    nav: nav.slice(0, 2),
    groups: [{ label: "Project · Synthetic", items: nav.slice(2) }],
    active: pages[page],
    workspace: project,
    workspaceMeta: "Private · Synthetic data",
    user: { name: "Ayush Singh" },
    sideCards: false,
    chats: undefined,
    onNavigate: navigate,
    logout: () => act(async () => {
      await api("logout", {});
      location.reload();
    }),
    send,
    step,
    review,
    inspect,
    finished,
    version,
    runStatus: finished
      ? "Done"
      : active
        ? "Live"
        : paused
          ? "Paused"
          : "Awaiting approval",
    progress: finished
      ? "12 verified steps"
      : active
        ? done + "/12 verified"
        : "12 proposed steps",
    requests: ids.map((k) => ({
      label: "Request · " + k.slice(0, 8),
      icon: Folder01Icon,
      checked: k === id,
      onSelect: () => act(() => select(k)),
    })),
  };
  (window as any).shell = shell;
  function render() {
    if (page === 0) return <Home title="What would you like to predict?" />;
    if (page === 1) {
      const included = [
        "Tiger Data",
        "DVC",
        "MLflow",
        "Weights & Biases",
        "Evidently",
      ];
      const catalogs = sections.map((g: any) => ({
        ...g,
        items: g.items
          .filter((a: any) => included.includes(a.name))
          .map((a: any) => ({
            ...a,
            connected:
              a.name === "Tiger Data"
                ? link?.read === "verified" || !!result("Ingest")
                : a.name === "Weights & Biases"
                  ? link?.tracking?.login === true || !!result("Register")
                  : true,
            description:
              a.name === "MLflow"
                ? "Serve the pinned candidate privately."
                : a.name === "Tiger Data"
                  ? "Read synthetic subscription records."
                  : a.description,
          })),
      }));
      return <Connect key={JSON.stringify(link)} sections={catalogs} />;
    }
    if (!id)
      return (
        <AppShell>
          <div className="message">
            Select a request to inspect its evidence.
            <Button onClick={() => go(0)}>New request</Button>
          </div>
        </AppShell>
      );
    if (page === 2 || plan.question) {
      const question = plan.question;
      const options = [
        {
          id: "cancel",
          title: "Subscription cancellation",
          summary: "Predict who will cancel a paid plan.",
          pros: ["Billing event"],
          cons: ["Excludes inactivity"],
        },
        {
          id: "idle",
          title: "30 days without activity",
          summary: "Predict who will stop using the product.",
          pros: ["Captures disengagement"],
          cons: ["Requires later activity records"],
        },
      ];
      const entry = {
        id: "review",
        kind: question ? "decision" : "approval",
        question: question || "Review the training plan",
        context: question
          ? "Choose the event to predict over the next 30 days. Inactivity requires future usage records."
          : "Review the exact source, model allowance and local scope before starting.",
        task: project,
        at: Date.parse(item.events[0].at),
        unread: true,
        options: question ? options : undefined,
        facts: question
          ? undefined
          : [
              { label: "Source", value: "Tiger Data · 9,000 synthetic rows" },
              { label: "Scope", value: "Local checks only" },
            ],
      };
      return (
        <Inbox defaultOpenArtifacts={[]} suggested={[]} artifacts={{}}
          key={id}
          items={finished ? [] : [entry]}
          running={active ? 1 : 0}
          tasks={{
            [project]: {
              goal,
              project: "Retention",
              status: finished ? "done" : "paused",
              started: new Date(entry.at).toLocaleDateString(),
              steps: [
                { label: "Confirm the target", done: !question },
                { label: "Review the plan", done: !!item.approval },
                { label: "Verify all steps", done: finished },
              ],
              artifacts: [],
            },
          }}
          onDecide={(_: string, a: any) => {
            if (!question) {
              if (a === "decline") permission(true);
              else review();
            } else
              submit(
                a.text ||
                  (a.option === "idle" ? "Predict 30-day inactivity" : goal),
              );
          }}
          onNavigate={navigate}
        />
      );
    }
    if (page === 3)
      return <Flow project={project} nodes={nodes} edges={edges} />;
    if (page === 4)
      return (
        <Agents
          project={project}
          {...activity(item, nodes, finished)}
          onRunControl={(a: string) =>
            a === "stop" || a === "pause" ? permission(true) : review()
          }
          onResolve={review}
        />
      );
    const scores = result("Experiment"),
      test = result("Evaluate"),
      health = result("Monitor"),
      change = result("Detect change");
    if (!report.models || (page === 6 && (!health || !report.by_plan)))
      return (
        <AppShell>
          <div className="message">
            Waiting for verified {pages[page].toLowerCase()} results.
            <Button onClick={() => go(3)}>Review pipeline</Button>
          </div>
        </AppShell>
      );
    const { baseline, challenger } = report.models;
    if (page === 5) {
      const cases = report.checks.map(
        ([input, ok]: [string, boolean], i: number) => ({
          id: "C–" + (i + 1),
          input,
          expected: "Pass",
          output: ok ? "Pass" : "Fail",
          score: Number(ok),
          prevScore: NaN,
          prev: "—",
          ms: NaN,
        }),
      );
      shell.stats = ["recall", "precision", "f1", "auc"].map((k, i) => {
        const diff = 100 * (challenger[k] - baseline[k]);
        return {
          label: ["Recall", "Precision", "F1 score", "ROC AUC"][i],
          value: percent(challenger[k]),
          delta: (diff > 0 ? "+" : "") + diff.toFixed(1) + " pts",
          good: diff >= 0,
          note: "vs baseline · " + percent(baseline[k]),
        };
      });
      shell.lastRun = new Date(
        item.events.find((e: any) => e.step === "Evaluate" && e.receipt).at,
      ).toLocaleString();
      shell.summary =
        test.caught +
        " of " +
        (test.caught + test.missed) +
        " cancellations found · " +
        test.missed +
        " missed · " +
        test.false_alarms +
        " false alarms";
      shell.comparison = (
        <>
          <b>What changed in {version}?</b>
          <div>
            Baseline · Logistic regression
            <div>
              Cutoff {baseline.cutoff} · {baseline.caught} caught ·{" "}
              {baseline.false_alarms} false alarms
            </div>
          </div>
          <div>
            Challenger · Boosted trees
            <div>
              Cutoff {challenger.cutoff} · {challenger.caught} caught ·{" "}
              {challenger.false_alarms} false alarms
            </div>
          </div>
          <div>
            Both models used the same five features and 1,000 held-out
            subscribers. Validation selected the {scores.winner.name} under the
            150-contact limit.
          </div>
          <Button variant="ghost" onClick={() => step("Experiment")}>
            Compare all cutoffs
          </Button>
        </>
      );
      shell.checks = () =>
        act(async () => {
          const r = await api("requests/" + id + "/report");
          measure(r);
          open(
            <>
              <h2>Validation checks</h2>
              {r.checks.map(([n, ok]: any) => (
                <p key={n}>
                  {ok ? "✓" : "×"} {n}
                </p>
              ))}
            </>,
          );
        }, "Rechecking frozen data…");
      shell.check = (c: any) =>
        open(
          <>
            <h2>{c.input}</h2>
            <p>
              Expected {c.expected} · Observed {c.output}
            </p>
            <Button onClick={() => step("Validate")}>Inspect validation</Button>
          </>,
        );
      return (
        <Evals
          title="Churn · W&B"
          model="Boosted trees"
          versions={[
            {
              label: "Baseline",
              rate: +(baseline.recall * 100).toFixed(1),
              edited: "Logistic regression",
            },
            {
              label: version,
              rate: +(challenger.recall * 100).toFixed(1),
              edited: "Boosted trees",
            },
          ]}
          cases={cases}
          change={{
            original: "Logistic regression",
            suggested: "Boosted trees",
          }}
        />
      );
    }
    const latency = report.latency || [],
      values = latency.map((r: any) => r[1]),
      flagged = report.flagged,
      success = health.success,
      errors = health.errors;
    const stats = [
      ["Scrape availability", health.availability == null ? "—" : percent(health.availability)],
      ["Flagged later", change.outcomes.metrics.contacts],
      ["Input drift", percent(change.drift.share)],
      [
        "Error rate",
        success != null && errors != null && success + errors ? percent(errors / (success + errors)) : "—",
      ],
    ].map(([label, value]) => ({ label, value: String(value), bars: label === "Flagged later" ? flagged.slice(4) : [] }));
    const breakdown = [
      ["Successful requests", success],
      ["Failed requests", errors],
      ["Scrapes", health.samples],
      ["Known outcomes", change.outcomes.known],
      ["Unknown outcomes", change.outcomes.unknown],
      ["Later F1", percent(change.outcomes.metrics.f1)],
    ].map(([label, value]) => ({ label, value: String(value ?? "—"), spark: [] }));
    const products = Object.entries(change.drift.p_values).map(
      ([label, p]: any) => ({
        label,
        value: "p " + p.toPrecision(2),
        share: 100 * (1 - p),
      }),
    );
    shell.monitorActions = (
      <>
        <Button variant="secondary" onClick={() => step("Monitor")}>
          Service details
        </Button>
        <Button
          onClick={() =>
            act(async () =>
              open(
                <>
                  <h2>Test prediction</h2>
                  <Detail
                    value={await api("predict", [
                      {
                        tenure: 30,
                        plan: "pro",
                        sessions_14d: 8,
                        support_30d: 0,
                        late_payment: 0,
                      },
                    ])}
                  />
                </>,
              ),
            )
          }
        >
          Test prediction
        </Button>
      </>
    );
    shell.axis = flagged.map(
      (_: any, i: number) =>
        "P" + (6 + Math.floor(i / 4)) + " · " + ((i % 4) + 1),
    );
    shell.flagged = flagged.reduce((a: number, b: number) => a + b, 0);
    shell.highRisk = [{ label: "Flagged", values: flagged, color: "#4fb0fe" }];
    shell.latency =
      values.at(-1) ?? (health.p95 == null ? NaN : health.p95 * 1000);
    shell.dates = latency.map((r: any) =>
      new Date(r[0] * 1000).toLocaleTimeString(),
    );
    shell.latencies = values.length
      ? [{ label: "p95", values, color: "#4fb0fe" }]
      : [];
    shell.outcomes = (
      <div className="outcomes">
        Each batch contains 250 held-out or later subscribers. Drift checks use
        p &lt; 0.05. F1 changed from {percent(test.f1)} to{" "}
        {percent(change.outcomes.metrics.f1)}.{" "}
        <Button variant="ghost" onClick={() => step("Retrain")}>
          Retraining · {result("Retrain")?.decision || "Pending"}
        </Button>
      </div>
    );
    return (
      <Monitor
        stats={stats}
        breakdown={breakdown}
        products={products}
        channels={Object.entries(report.by_plan).map(([label, values], i) => ({
          label,
          values,
          color: ["#4fb0fe", "#fd3999", "#9443ee"][i],
        }))}
      />
    );
  }
  return (
    <>
      {render()}
      {notice && (
        <button className="notice" onClick={() => say("")}>
          {notice}
        </button>
      )}
      <dialog ref={dialog} onClose={close}>
        {panel}
        <footer>
          <Button variant="secondary" onClick={close}>
            Close
          </Button>
        </footer>
      </dialog>
    </>
  );
}
