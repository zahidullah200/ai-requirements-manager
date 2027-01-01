import csv
from io import StringIO

COLUMNS = ["Code", "Type", "Requirement", "Priority", "Depends on", "Status"]


def safe_cell(value):
    """Stop spreadsheet programs from running a cell as a formula."""
    return f"'{value}" if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def requirements_csv(requirements):
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for item in requirements:
        row = [
            item.code,
            item.get_kind_display(),
            item.title,
            item.priority,
            ", ".join(item.dependency_codes()),
            item.get_status_display(),
        ]
        writer.writerow([safe_cell(cell) for cell in row])
    # The byte order mark makes Excel read accented letters correctly.
    return "\ufeff" + buffer.getvalue()
