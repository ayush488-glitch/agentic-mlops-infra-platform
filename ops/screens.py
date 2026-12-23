"""Bind the local licensed V2 source export to the workspace. Never publish the export."""

from pathlib import Path
import shutil

source = Path(".genesis/local/references/v2")
output = Path("web/pro")
output.mkdir(exist_ok=True)
for file in source.glob("*-clean.tsx"):
    shutil.copy(file, output)


def adapt(name, changes, replacements=()):
    lines = (source / (name + ".tsx")).read_text().splitlines()
    for start, end, text in sorted(changes, reverse=True):
        lines[start - 1 : end] = [text]
    body = "\n".join(lines)
    for old, new in replacements:
        if old not in body:
            raise ValueError((name, old))
        body = body.replace(old, new)
    (output / (name + ".tsx")).write_text(body + "\n")


adapt(
    "app-shell",
    [
        (n, n, 'title="Switch request" items={window.shell.requests}')
        for n in (610, 735)
    ],
    [
        (
            'label: "Log out", icon:',
            'label: "Log out", onSelect: () => window.shell.logout(), icon:',
        )
    ],
)
adapt(
    "assistant-home",
    [(155, 165, "const send = (text:string) => window.shell.send(text);")],
    [
        ('location.hash="Integrations"', 'window.shell.onNavigate("Integrations")'),
        ("Neon", "Tiger Data"),
        ("Sample subscriptions", "Synthetic subscriptions"),
    ],
)
adapt(
    "workflow-builder",
    [
        (189, 189, "const nodes=[]; const edges=[];"),
        (810, 813, "window.shell.step(id);"),
        (856, 862, "window.shell.review();"),
        (1922, 1922, '{node.status ?? "Planned"}'),
        (1498, 1518, ""),
        (749, 748, "return window.shell.review();"),
    ],
    [
        (
            "const remove = (id: string) => {",
            "const remove = (id: string) => {return window.shell.review();",
        ),
        (
            "const connect = (from: string, port: string, to: string) => {",
            "const connect = (from: string, port: string, to: string) => {return window.shell.review();",
        ),
        (
            "const disconnect = (id: string) => {",
            "const disconnect = (id: string) => {return window.shell.review();",
        ),
        ('location.hash="Clarifications"', "window.shell.review()"),
        ('location.hash="Agent activity"', 'window.shell.onNavigate("Agent activity")'),
        ("12 proposed steps", "{window.shell.progress}"),
        (
            "const [items, setItems] = useState(() => (empty ? [] : nodeList));",
            "const [items, setItems] = useState(nodeList); useEffect(()=>setItems(nodeList),[nodeList]);",
        ),
    ],
)
adapt(
    "agent-orchestration",
    [
        (1201, 1202, "return onRunControl?.(action);"),
        (
            1403,
            1403,
            '{window.shell.finished ? <button className="ui-ao-btn" onClick={()=>window.shell.onNavigate("Experiments")}>View experiments</button> : blank ? (',
        ),
        (
            1598,
            1612,
            """const projectItems = [{label:project,checked:true}];
    const live = window.shell.runStatus;
    const runItems = window.shell.requests;""",
        ),
        (626, 626, 'const tokens = (n:number) => { if(!n) return "–";'),
    ],
    [
        (
            "const [wasEmpty, setWasEmpty]",
            'useEffect(()=>{setAgents(agentList);setNow(elapsed);setState(live?"running":"paused")},[agentList,elapsed,live]); const [wasEmpty, setWasEmpty]',
        ),
        ("onResolve?.(a, answer);", "return onResolve?.(a, answer);"),
    ],
)
adapt(
    "evals",
    [
        (235, 237, "const stats=window.shell.stats;"),
        (348, 348, "footer={window.shell.summary}"),
        (376, 379, "{window.shell.comparison}"),
        (179, 179, "const [lastRun, setLastRun] = useState(window.shell.lastRun);"),
    ],
    [
        ("<span>{score}/5</span>", ""),
        (
            'score >= 4 ? "pass" : score >= 3 ? "partial" : "fail"',
            'score === 1 ? "pass" : "fail"',
        ),
        ("v12 · Candidate", "{window.shell.version} · Candidate"),
        ("onClick={run}", "onClick={window.shell.checks}"),
        ("onClick={() => setSelected(c.id)}", "onClick={() => window.shell.check(c)}"),
    ],
)
adapt(
    "integrations",
    [
        (121, 132, "window.shell.inspect(app.name);"),
        (
            155,
            155,
            '<p className="ui-as-page-sub">Choose data sources and tools for the synthetic subscription pipeline.</p>',
        ),
        (
            162,
            184,
            '<Button size="sm" onClick={()=>window.shell.inspect("Tiger Data")}>Check connections</Button>',
        ),
    ],
    [("const sections = [", "export const sections = [")],
)
adapt("inbox", [])
adapt(
    "analytics",
    [
        (301, 301, "s.bars.length > 0 &&"),
        (307, 307, "label={s.label}"),
        (251, 251, "<span>Deployment · MLflow</span>"),
        (253, 253, "<b>Churn {window.shell.version} · Private</b>"),
        (256, 262, "{window.shell.monitorActions}"),
        (233, 234, "const axis=window.shell.axis; const tips=axis;"),
        (408, 409, "value={window.shell.flagged}"),
        (
            413,
            414,
            'series={window.shell.highRisk} footer="Held-out and later periods"',
        ),
        (418, 419, "value={window.shell.latency}"),
        (
            421,
            424,
            'labels={window.shell.dates} series={window.shell.latencies} footer="Prometheus · recent scrapes"',
        ),
        (429, 428, "{window.shell.outcomes}"),
    ],
)
