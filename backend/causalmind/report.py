"""Render an investigation report for human readers."""


def to_markdown(report: dict) -> str:
    root = report["root_cause"]
    lines = [f"# Incident {report['incident_id']}", "", report["summary"], "",
             f"- Status: {report['status']}",
             f"- Probable root cause: {root['component'] if root else 'undetermined'}",
             f"- Evidence score: {report['confidence_score']}/100 (not a probability)",
             f"- Causal chain: {' -> '.join(report['causal_chain']) or 'not established'}",
             "", "## Evidence", ""]
    lines += [f"- `{e['id']}` ({e['type']}, {e['component']}): {e['finding']}" for e in report["evidence"]]
    lines += ["", "## Contradicting evidence", ""]
    lines += [f"- `{e['id']}`: {e['finding']}" for e in report["evidence"] if e["stance"] == "contradicts"] or ["- None recorded"]
    lines += ["", "## Missing information", ""]
    lines += [f"- {item}" for item in report["missing_information"]]
    return "\n".join(lines) + "\n"
