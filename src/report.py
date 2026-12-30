import json


def to_records(frame):
    return json.loads(frame.to_json(orient="records"))


def write_results(path, results):
    path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def write_page(template_path, page_path, results):
    """Embed the results in the HTML template, so the page needs no server."""
    data = json.dumps(results).replace("<", "\\u003c")
    template = template_path.read_text(encoding="utf-8")
    page_path.write_text(template.replace("__RESULTS__", data), encoding="utf-8")
