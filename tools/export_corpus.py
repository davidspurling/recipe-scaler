"""Export every ingredient line from a family-recipes database.

Reads the database read-only and writes a tab-separated file with one
ingredient line per row: recipe id, recipe name, line number, text.

The output is real family data: keep it in local_data/ (git-ignored) and
never copy it into tests.

Usage:
    python tools/export_corpus.py <recipe.db> <output.tsv>
"""
import json
import sqlite3
import sys


def clean_cell(text):
    """Make text safe for one TSV cell (no tabs or line breaks)."""
    text = text.replace("\t", " ")
    text = text.replace("\r", " ")
    text = text.replace("\n", " ")
    return text


def main():
    if len(sys.argv) != 3:
        print("Usage: python tools/export_corpus.py <recipe.db> <output.tsv>")
        sys.exit(1)
    db_path = sys.argv[1]
    out_path = sys.argv[2]

    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    rows = con.execute("SELECT recipe_id, recipe_json FROM recipe_tbl ORDER BY recipe_id").fetchall()
    con.close()

    recipe_count = 0
    line_count = 0
    with open(out_path, "w", encoding="utf-8", newline="") as out:
        out.write("recipe_id\trecipe_name\tline_no\ttext\n")
        for recipe_id, recipe_text in rows:
            try:
                recipe = json.loads(recipe_text)
            except json.JSONDecodeError:
                print(f"Skipped recipe {recipe_id}: not valid JSON")
                continue
            recipe_count += 1
            name = clean_cell(str(recipe.get("name", "")))
            lines = recipe.get("recipeIngredient") or []
            if isinstance(lines, str):
                lines = [lines]
            line_no = 0
            for line in lines:
                line_no += 1
                out.write(f"{recipe_id}\t{name}\t{line_no}\t{clean_cell(str(line))}\n")
                line_count += 1

    print(f"{recipe_count} recipes, {line_count} ingredient lines -> {out_path}")


if __name__ == "__main__":
    main()
