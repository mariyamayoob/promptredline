"""Markdown reporter: outputs findings as formatted markdown with intent UX."""

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

from promptredline.models import Report


def render(report: Report) -> str:
    """Render report as markdown using Jinja2 template.

    Args:
        report: The Report object to render.

    Returns:
        Formatted markdown string with findings grouped by prompt name.
    """
    template_dir = Path(__file__).parent.parent / "templates"
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template("markdown.md.j2")

    # Group findings by prompt_name
    findings_by_prompt: dict[str, list[Any]] = {}
    for finding in report.findings:
        if finding.prompt_name not in findings_by_prompt:
            findings_by_prompt[finding.prompt_name] = []
        findings_by_prompt[finding.prompt_name].append(finding)

    sorted_prompts = sorted(findings_by_prompt.keys())

    context = {
        "total": len(report.findings),
        "high": report.high,
        "medium": report.medium,
        "low": report.low,
        "sorted_prompts": sorted_prompts,
        "findings_by_prompt": findings_by_prompt,
    }

    return template.render(context)
