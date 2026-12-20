"""
Draws db/schema.png from the real database (tables, columns, keys, links).

Optional helper - the project already includes db/schema.png.
Needs Graphviz (the "dot" program): https://graphviz.org/download/
Run from the project folder, after the notebook:   python db/draw_schema.py
"""
import shutil
import sqlite3
import subprocess

COLORS = {"countries": "#E8F1FB", "indicators": "#FFF4E0", "country_indicators": "#FFF4E0",
          "platforms": "#E9F7EF", "students": "#E9F7EF", "student_segments": "#F3EAFB"}

con = sqlite3.connect("db/scrolltrap.db")
tables = [row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]

lines = [
    "digraph schema {",
    'rankdir=LR; node [shape=plain fontname="Helvetica"]; edge [color="#555555" arrowhead=crow];',
    'labelloc=t; fontname="Helvetica"; fontsize=18;',
    'label="ScrollTrap schema  |  blue = bridge between sources, orange = World Bank (JSON), '
    'green = students (CSV), purple = mining results.  Views: country_latest, country_profile";',
]
for table in tables:
    foreign_keys = {row[3] for row in con.execute(f"PRAGMA foreign_key_list({table})")}
    rows = [f'<tr><td bgcolor="#333333"><font color="white"><b>{table}</b></font></td></tr>']
    for _, column, col_type, _, _, is_pk in con.execute(f"PRAGMA table_info({table})"):
        tag = " (PK)" if is_pk else (" (FK)" if column in foreign_keys else "")
        rows.append(f'<tr><td align="left" port="{column}">{column}: {col_type}{tag}</td></tr>')
    lines.append(f'{table} [label=<<table border="0" cellborder="1" cellspacing="0" '
                 f'bgcolor="{COLORS.get(table, "white")}">{"".join(rows)}</table>>];')
for table in tables:
    for fk in con.execute(f"PRAGMA foreign_key_list({table})"):
        lines.append(f"{fk[2]}:{fk[4]} -> {table}:{fk[3]};")
lines.append("}")

if shutil.which("dot"):
    subprocess.run(["dot", "-Tpng", "-Gdpi=130", "-o", "db/schema.png"], input="\n".join(lines).encode(), check=True)
    print("db/schema.png updated")
else:
    print("Graphviz is not installed - db/schema.png was not changed")
