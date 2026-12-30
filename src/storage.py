import json
import sqlite3


def save_database(path, tables):
    connection = sqlite3.connect(path)
    for name, df in tables.items():
        df.to_sql(name, connection, if_exists="replace", index=False)
    connection.close()


def save_json(path, results):
    path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def save_page(template_path, page_path, results):
    data = json.dumps(results).replace("<", "\\u003c")
    html = template_path.read_text(encoding="utf-8").replace("__RESULTS__", data)
    page_path.write_text(html, encoding="utf-8")
