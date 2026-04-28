"""Terminal reporter: outputs findings with rich formatting and ANSI colors."""

import io

from rich.console import Console

from promptredline.models import Finding, Report

_SNIPPET_CHARS = 100


def render(report: Report) -> str:
    """Render report with rich terminal formatting.

    Args:
        report: The Report object to render.

    Returns:
        String with ANSI color codes for terminal display.
    """
    buffer = io.StringIO()
    console = Console(file=buffer, force_terminal=True, width=120, record=True)

    # Summary line with colored counts
    summary_parts = []
    if report.high > 0:
        summary_parts.append(f"[bold red]HIGH: {report.high}[/bold red]")
    if report.medium > 0:
        summary_parts.append(f"[bold yellow]MEDIUM: {report.medium}[/bold yellow]")
    if report.low > 0:
        summary_parts.append(f"[bold blue]LOW: {report.low}[/bold blue]")

    if summary_parts:
        summary = " | ".join(summary_parts)
        console.print(f"[bold]Findings: {len(report.findings)}[/bold] | {summary}")
    else:
        console.print("[bold green]No findings[/bold green]")

    console.print()

    # Group findings by prompt_name
    findings_by_prompt: dict[str, list[Finding]] = {}
    for finding in report.findings:
        if finding.prompt_name not in findings_by_prompt:
            findings_by_prompt[finding.prompt_name] = []
        findings_by_prompt[finding.prompt_name].append(finding)

    # Render findings grouped by prompt
    for prompt_name in sorted(findings_by_prompt.keys()):
        console.print(f"[bold underline]{prompt_name}[/bold underline]")
        console.print()

        for finding in findings_by_prompt[prompt_name]:
            # Severity badge with color
            if finding.severity == "high":
                severity_badge = "[bold red]HIGH[/bold red]"
            elif finding.severity == "medium":
                severity_badge = "[bold yellow]MEDIUM[/bold yellow]"
            else:
                severity_badge = "[bold blue]LOW[/bold blue]"

            # Finding header
            console.print(
                f"{severity_badge} | {finding.rule_id} | {finding.message}"
            )

            # Before/after snippets if present
            if finding.before_text or finding.after_text:
                if finding.before_text:
                    console.print("[dim]Before:[/dim]")
                    console.print(f"  {_truncate(finding.before_text)}")
                if finding.after_text:
                    console.print("[dim]After:[/dim]")
                    console.print(f"  {_truncate(finding.after_text)}")

            # Line number if present
            if finding.line is not None:
                console.print(f"[dim]Line: {finding.line}[/dim]")

            console.print()

        console.print()

    # Return the captured text with ANSI codes
    return console.export_text(styles=True)


def _truncate(text: str) -> str:
    if len(text) <= _SNIPPET_CHARS:
        return text
    return f"{text[:_SNIPPET_CHARS]}..."
