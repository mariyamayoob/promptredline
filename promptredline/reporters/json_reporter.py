"""JSON reporter: outputs findings as pretty-printed JSON."""

from promptredline.models import Report


def render(report: Report) -> str:
    """Render report as indented JSON.

    Args:
        report: The Report object to render.

    Returns:
        Indented JSON string representation of the report.
    """
    return report.model_dump_json(indent=2)
