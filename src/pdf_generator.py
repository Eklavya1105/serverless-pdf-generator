import os
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

TEMPLATES_DIR = os.environ.get("TEMPLATES_DIR", "/var/task/templates")


def generate_pdf(template_name: str, data: dict) -> bytes:
    """Render HTML template with data and convert to PDF bytes."""
    template_path = os.path.join(TEMPLATES_DIR, f"{template_name}.html")

    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template not found: {template_path}")

    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))
    template = env.get_template(f"{template_name}.html")
    html_content = template.render(**data)

    pdf_bytes = HTML(string=html_content).write_pdf()
    return pdf_bytes
