"""Render an investigation report for human readers."""


def _line(text: str) -> str:
    """Keep untrusted text on one line so it cannot forge headings or list items."""
    return " ".join(str(text).split())


def to_markdown(report: dict) -> str:
    root = report["root_cause"]
    lines = [f"# Incident {report['incident_id']}", "", report["summary"], "",
             f"- Status: {report['status']}",
             f"- Probable root cause: {root['component'] if root else 'undetermined'}",
             f"- Evidence score: {report['confidence_score']}/100, {report['confidence_band']} (not a probability)",
             f"- Causal chain: {' -> '.join(report['causal_chain']) or 'not established'}",
             "", "## Timeline", ""]
    lines += [f"- {row['at']} {row['component']} (`{row['evidence_id']}`)" for row in report["timeline"]]
    lines += ["", "## Evidence", ""]
    lines += [f"- `{e['id']}` ({e['type']}, {e['component']}): {_line(e['finding'])}" for e in report["evidence"]]
    lines += ["", "## Contradicting evidence", ""]
    lines += [f"- `{e['id']}`: {_line(e['finding'])}" for e in report["evidence"] if e["stance"] == "contradicts"] or ["- None recorded"]
    lines += ["", "## Alternatives considered", ""]
    lines += [f"- {c['component']}: {c['score']}/100" for c in report["alternatives_considered"]] or ["- None"]
    lines += ["", "## Missing information", ""]
    lines += [f"- {item}" for item in report["missing_information"]]
    return "\n".join(lines) + "\n"
