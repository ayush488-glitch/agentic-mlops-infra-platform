type EventRow = Record<string, any>;
const date = (e: EventRow) => Date.parse(e.at);
const total = (rows: EventRow[], key: string) =>
  rows.reduce((sum, e) => sum + (e[key] || 0), 0);
const cost = (rows: EventRow[]) => total(rows, "cost") / 1e6;
const description = (e: EventRow) =>
  [
    e.step,
    e.phase,
    e.choice,
    e.paused,
    e.error,
    e.permission,
    e.receipt?.status,
  ]
    .filter(Boolean)
    .join(" · ");

export function activity(item: any, nodes: any[], finished: boolean) {
  const entries: EventRow[] = item.events;
  const zero = date(entries[0]);
  const offset = (e: EventRow) => Math.max(0, date(e) - zero);
  const elapsed = Math.max(1, offset(entries.at(-1)!));
  const model = "Haiku 4.5",
    maker = "anthropic";
  const status = finished
    ? "done"
    : item.approval && !entries.at(-1)?.paused
      ? "running"
      : "waiting";
  const agent = (
    id: string,
    name: string,
    role: string,
    task: string,
    rows: EventRow[],
    state: string,
    parent?: string,
  ) => {
    const usage = rows.filter((e) => e.input_tokens != null);
    return {
      id,
      name,
      role,
      task,
      model,
      maker,
      parent,
      status: state,
      start: rows.length ? offset(rows[0]) : undefined,
      end:
        state === "done" ? offset(rows.at(-1) ?? entries.at(-1)!) : undefined,
      cost: rows.length ? cost(rows) : undefined,
      tokensIn: usage.length ? total(usage, "input_tokens") : undefined,
      tokensOut: usage.length ? total(usage, "output_tokens") : undefined,
      context: { blocks: [], limit: 0 },
      tasks: rows.map((e, i) => ({
        task: description(e),
        result: JSON.stringify(
          e.receipt?.result ?? e.choice ?? e.permission ?? e.step,
        ),
        tokens: (e.input_tokens || 0) + (e.output_tokens || 0),
        ms: i ? offset(e) - offset(rows[i - 1]) : 0,
        status: e.error ? "failed" : "done",
      })),
    };
  };
  const root = agent(
    "root",
    "Orchestrator",
    "Orchestrator",
    "Coordinate churn prediction",
    entries.filter((e) => !nodes.some((n) => n.id === e.step)),
    status,
  );
  root.start = 0;
  if (finished) root.end = elapsed;
  const agents = [root];
  for (const [role, name] of [
    ["discovery", "Data discovery"],
    ["training", "Training"],
    ["evaluation", "Evaluation"],
  ]) {
    const group = nodes.filter((n) => n.owner === role + " agent");
    if (!group.length) continue;
    const nested = entries.filter((e) => group.some((n) => e.step === n.id));
    const parent = agent(
      role,
      name,
      role,
      group.map((n) => n.id).join(" · "),
      [],
      nested.length
        ? group.every((n) => n.status === "Done")
          ? "done"
          : status
        : "queued",
      "root",
    );
    if (nested.length) parent.start = offset(nested[0]);
    if (parent.status === "done") parent.end = offset(nested.at(-1)!);
    agents.push(parent);
    for (const node of group) {
      const rows = entries.filter((e) => e.step === node.id);
      agents.push(
        agent(
          node.id,
          node.id,
          role,
          node.description,
          rows,
          node.status === "Done"
            ? "done"
            : node.status === "Unknown"
              ? "failed"
              : rows.length
                ? status
                : "queued",
          role,
        ),
      );
    }
  }
  const events = entries.map((e, i) => ({
    id: String(i),
    at: offset(e),
    agent: nodes.some((n) => n.id === e.step) ? e.step : "root",
    type:
      e.error || e.paused
        ? "error"
        : e.receipt
          ? "done"
          : e.phase === "route"
            ? "handoff"
            : e.permission === "allowed"
              ? "approval"
              : e.attempt === 2
                ? "retry"
                : e.phase
                  ? "tool"
                  : "start",
    text: description(e),
  }));
  const spans = entries.flatMap((e, i) => {
    if (!(e.phase || e.receipt || e.step === "plan")) return [];
    return [
      {
        id: "span" + i,
        agent: events[i].agent,
        name: description(e),
        kind: e.receipt ? "tool" : "llm",
        start: i ? offset(entries[i - 1]) : 0,
        end: offset(e),
        status: e.error ? "failed" : "done",
        detail: description(e),
      },
    ];
  });
  return {
    agents,
    spans: [
      ...agents.filter(a => a.start != null).map(a => ({
        id: "agent-" + a.id, agent: a.id, name: a.name, kind: "agent",
        start: a.start, end: a.end, status: a.status, detail: a.task,
      })),
      ...spans,
    ],
    events,
    elapsed,
    live: status === "running",
    tools: [],
    runId: item.id.slice(0, 8),
  };
}
