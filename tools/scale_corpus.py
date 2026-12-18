"""Scale every corpus line at the family-recipes multipliers for review.

Writes a TSV with the original line, its category, and the result at each
multiplier (linear, and with the SUGGESTED exponents for seasonings), plus
the notes at 2x. Headings (***x***) and blank lines are skipped. Any line
that raises an error is reported, since scaling should never raise.

Usage:
    python tools/scale_corpus.py <corpus.tsv> <scaled.tsv>
"""
import csv
import sys
from fractions import Fraction

from recipe_scaler import SUGGESTED, format_ingredient, scale_ingredient
from recipe_scaler.adapters.ingredient_parser_nlp import parse

MULTIPLIERS = [Fraction(1, 2), Fraction(3, 2), Fraction(2), Fraction(3)]


def main():
    if len(sys.argv) != 3:
        print("Usage: python tools/scale_corpus.py <corpus.tsv> <scaled.tsv>")
        sys.exit(1)

    lines = []
    with open(sys.argv[1], encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            lines.append(row["text"])

    errors = 0
    categories = {}
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as out:
        header = ["text", "category"]
        for multiplier in MULTIPLIERS:
            header.append(f"x{float(multiplier):g}")
        header.append("x2 suggested")
        header.append("x3 suggested")
        header.append("notes at x2")
        out.write("\t".join(header) + "\n")

        for text in lines:
            stripped = text.strip()
            if stripped == "" or stripped.startswith("*"):
                continue
            try:
                ingredient = parse(text)
                row = [text]
                first = scale_ingredient(ingredient, 2)
                row.append(first.category)
                categories[first.category] = categories.get(first.category, 0) + 1
                for multiplier in MULTIPLIERS:
                    row.append(format_ingredient(scale_ingredient(ingredient, multiplier)))
                for multiplier in (2, 3):
                    scaled = scale_ingredient(ingredient, multiplier, exponents=SUGGESTED)
                    row.append(format_ingredient(scaled))
                row.append(" ".join(first.notes))
            except Exception as error:  # report every failure, keep going
                errors += 1
                print(f"ERROR on {text!r}: {error!r}")
                continue
            out.write("\t".join(row) + "\n")

    print(f"{len(lines)} lines, {errors} errors")
    for category in sorted(categories, key=categories.get, reverse=True):
        print(f"  {category}: {categories[category]}")


if __name__ == "__main__":
    main()
