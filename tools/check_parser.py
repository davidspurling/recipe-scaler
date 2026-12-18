"""Run every corpus line through ingredient-parser-nlp and report problems.

Writes one row per line to a TSV (amounts, name, comment, flags) and prints
counts of suspect results with examples.

Usage:
    python tools/check_parser.py <corpus.tsv> <parsed.tsv>
"""
import csv
import re
import sys
import time

from ingredient_parser import parse_ingredient

LOW_CONFIDENCE = 0.8
EXAMPLES_PER_FLAG = 8


def amount_text(amount):
    """One amount as 'qty[-max] unit [FLAGS]'."""
    if hasattr(amount, "amounts"):
        # CompositeIngredientAmount, e.g. "1 lb 2 oz"
        parts = []
        for part in amount.amounts:
            parts.append(amount_text(part))
        return "COMPOSITE(" + " + ".join(parts) + ")"
    text = str(amount.quantity)
    if amount.quantity_max != amount.quantity:
        text = text + "-" + str(amount.quantity_max)
    text = text + " " + str(amount.unit)
    flags = []
    for flag in ["APPROXIMATE", "SINGULAR", "RANGE", "MULTIPLIER", "PREPARED_INGREDIENT"]:
        if getattr(amount, flag, False):
            flags.append(flag)
    if flags:
        text = text + " [" + ",".join(flags) + "]"
    return text


def find_flags(text, result):
    """Names of the problems this result seems to have."""
    flags = []
    stripped = text.strip()
    amounts = result.amount

    if stripped.startswith("*") or stripped.endswith(":"):
        flags.append("heading")
        return flags

    if re.match(r"\s*[\d½⅓⅔¼¾⅛⅜⅝⅞]", text) and not amounts:
        flags.append("starts with number but no amount")
    if not result.name:
        flags.append("no name")
    if len(amounts) > 1:
        flags.append("several amounts")
    for amount in amounts:
        if hasattr(amount, "amounts"):
            flags.append("composite amount")
            continue
        if isinstance(amount.unit, str) and amount.unit != "":
            flags.append("unit not recognised: " + amount.unit.lower())
        if amount.RANGE and re.search(r"\b(pkg|package|can|jar|box|bag)\b", text, re.I):
            flags.append("range next to package word (maybe count-size)")
        if amount.confidence < LOW_CONFIDENCE:
            flags.append("low confidence amount")
    for part in result.name:
        if part.confidence < LOW_CONFIDENCE:
            flags.append("low confidence name")
            break
    if re.search(r"\bT\b", text) and amounts:
        flags.append("capital T (check tablespoon)")
    if re.search(r"\(\s*\d", text) and len(amounts) < 2 and amounts:
        flags.append("number in brackets not kept as amount")
    return flags


def main():
    if len(sys.argv) != 3:
        print("Usage: python tools/check_parser.py <corpus.tsv> <parsed.tsv>")
        sys.exit(1)

    lines = []
    with open(sys.argv[1], encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            lines.append(row["text"])

    flag_counts = {}
    flag_examples = {}
    started = time.perf_counter()
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as out:
        out.write("text\tamounts\tsize\tname\tpreparation\tcomment\tpurpose\tflags\n")
        for text in lines:
            if text.strip() == "":
                continue
            result = parse_ingredient(text)
            amounts = []
            for amount in result.amount:
                amounts.append(amount_text(amount))
            names = []
            for part in result.name:
                names.append(part.text)
            flags = find_flags(text, result)
            for flag in flags:
                key = flag
                if flag.startswith("unit not recognised"):
                    key = "unit not recognised"
                flag_counts[key] = flag_counts.get(key, 0) + 1
                examples = flag_examples.setdefault(key, [])
                if len(examples) < EXAMPLES_PER_FLAG:
                    examples.append(text + "  ->  " + " | ".join(amounts) + "  // " + " / ".join(names))
            size = result.size.text if result.size else ""
            prep = result.preparation.text if result.preparation else ""
            comment = result.comment.text if result.comment else ""
            purpose = result.purpose.text if result.purpose else ""
            out.write("\t".join([text, " | ".join(amounts), size, " / ".join(names),
                                 prep, comment, purpose, "; ".join(flags)]) + "\n")
    elapsed = time.perf_counter() - started

    print(f"{len(lines)} lines in {elapsed:.1f} s ({1000 * elapsed / len(lines):.1f} ms per line)\n")
    for key in sorted(flag_counts, key=flag_counts.get, reverse=True):
        print(f"== {key}: {flag_counts[key]}")
        for example in flag_examples[key]:
            print("     " + example)


if __name__ == "__main__":
    main()
