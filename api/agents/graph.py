import json
import re
import time
from pathlib import Path
from typing import Protocol
from langgraph.graph import StateGraph, START, END

SKILLS = Path(__file__).parent / "skills/v1"
ROLES = ["discovery", "training", "evaluation"]
ACTIONS = {
    "discovery": "ASK QUERY BLOCK WAIT".split(),
    "training": "FIX TRAIN CHECK WAIT BLOCK".split(),
    "evaluation": "PICK_A PICK_B APPROVAL BLOCK DEPLOY WAIT".split(),
}


class Model(Protocol):
    name: str

    def ask(self, prompt: str, request: str) -> tuple[str, int]: ...


def supervisor(model: Model, record, skills=SKILLS):
    def step(phase):
        def decide(state):
            if state.get("paused"):
                return state
            role = state["route"] if phase == "proposal" else "supervisor"
            skill = (skills / role / "SKILL.md").read_text()
            if role == "supervisor":
                parts = skill.split("## Review")
                skill = parts[0] if phase == "route" else parts[-1]
            allowed = (
                ROLES
                if phase == "route"
                else state.get("actions", ACTIONS[state["route"]])
            )
            if phase == "route" and state.get("owner"):
                allowed = [state["owner"]] if state["owner"] in ROLES else []
                skill += "\nUse the specialist authorized for this operation."
            context = {
                k: state[k]
                for k in ("goal", "evidence", "proposal", "update")
                if k in state and (k not in ("proposal", "update") or phase == "final")
            }
            if phase == "final":
                # A reviewer may halt an operation, never upgrade advice to execution.
                allowed = [
                    a
                    for a in allowed
                    if a not in {"TRAIN", "QUERY", "DEPLOY", "RUN"}
                    or a == state["proposal"]
                ]
                context["specialist"] = state["route"]
                skill += "\nGive the next advice for this specialist. Preserve a valid proposal when there is no material change. Only an explicit request to publish may use DEPLOY."
            if "RUN" in allowed:
                skill += "\nExecution mode. Translate your recommendation to RUN when this single bounded check can proceed. RUN performs the evidence collection described in the goal. WAIT for a missing prerequisite, BLOCK a forbidden side effect. No model will be published or switched by the check."
            prompt = f"{skill}\n{json.dumps(context)}\nReturn only one {phase} from {allowed}. No explanation."
            for attempt in range(2):
                event = dict(
                    request=state["id"],
                    step=state.get("step", "plan"),
                    time=time.time(),
                    role=role,
                    model=model.name,
                    skill=skills.name,
                    phase=phase,
                    attempt=attempt + 1,
                    evidence=state.get("ref", "synthetic"),
                    cost=0,
                    permission="model only",
                )
                try:
                    reply, event["cost"] = model.ask(prompt, state["id"])
                    event.update(getattr(model, "usage", {}))
                except Exception as exc:
                    record(dict(event, error=type(exc).__name__))
                    return dict(state, paused=type(exc).__name__)
                choice = reply.strip().strip('"')
                valid = choice in allowed
                record(dict(event, choice=choice if valid else "invalid"))
                if valid:
                    return {**state, phase: choice}
                prompt += f"\nInvalid {phase}. Reply with just one of {allowed}."
            return dict(state, paused="invalid " + phase)

        return decide

    graph = StateGraph(dict)
    previous = START
    for phase in ("route", "proposal", "final"):
        graph.add_node(phase, step(phase))
        graph.add_edge(previous, phase)
        previous = phase
    graph.add_edge(previous, END)
    return graph.compile()


def plan(goal, capabilities):
    if re.search(r"churn|lapse", goal, re.I) and not re.search(
        r"cancel|inactiv", goal, re.I
    ):
        return {"question": "Does churn mean cancellation or inactivity?"}
    if not re.search(r"30[- ]day", goal, re.I):
        return {"question": "How many days ahead should we predict?"}
    target = "inactivity" if "inactiv" in goal.lower() else "cancellation"
    if target == "inactivity":
        return {
            "target": target,
            "question": "Which future activity records establish inactivity?",
        }
    return {
        "target": target,
        "steps": [dict(name=k, **v) for k, v in capabilities.items()],
    }


def arrange(model, request, steps, dependencies, record):
    """Plan only from operator-provided capabilities. Replies grant no authority."""
    choices = {s["name"]: s for s in steps}
    prompt = (
        "Plan the local synthetic 30-day cancellation comparison and monitoring workflow. "
        "Order each available capability once. Return only a JSON array of names. "
        "Dependencies must precede the step. " + json.dumps(dependencies)
    )
    for attempt in (1, 2):
        event = dict(
            request=request,
            step="plan",
            role="supervisor",
            model=model.name,
            skill="v4",
            attempt=attempt,
            time=time.time(),
            permission="plan only",
            cost=0,
        )
        try:
            raw, event["cost"] = model.ask(prompt, request)
            event.update(getattr(model, "usage", {}))
            order = json.loads(raw.strip().removeprefix("```json").removesuffix("```"))
            if (
                not isinstance(order, list)
                or len(order) != len(choices)
                or set(order) != set(choices)
            ):
                raise ValueError("Missing capabilities")
            if any(
                order.index(dep) >= order.index(name)
                for name in order
                for dep in dependencies[name]
            ):
                raise ValueError("Invalid dependency")
        except (TypeError, ValueError):
            record(dict(event, error="invalid plan"))
            prompt += " Correct the order and include every name exactly once."
            continue
        except Exception as exc:
            record(dict(event, error=type(exc).__name__))
            break
        record(dict(event, choice=order))
        return [
            dict(choices[name], trigger="After " + order[i - 1] if i else "On approval")
            for i, name in enumerate(order)
        ]
    return None
