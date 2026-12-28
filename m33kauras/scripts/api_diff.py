"""Index two local Blizzard generated API snapshots and flag recipes to review."""
import argparse
import csv
import difflib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = re.compile(r"^\t\t\{\n(.*?)^\t\t\},", re.M | re.S)
GUARD = re.compile("Secret|Requires|HasRestrictions|Restricted|SecureHooksAllowed|AllowedWhenUntainted")


def index(path):
    sub = path / "Interface/AddOns/Blizzard_APIDocumentationGenerated"
    files = sorted((sub if sub.is_dir() else path).glob("*.lua"))
    data = {}
    for file in files:
        text = file.read_text(encoding="utf-8-sig").expandtabs(4)
        # Generated files use a 4-space indentation level (or tabs).
        text = re.sub(r"^(?:    )+", lambda m: "\t" * (len(m[0]) // 4), text, flags=re.M)
        namespace = re.search(r'^\tNamespace = "(.*?)"', text, re.M)
        for match in ENTRY.finditer(text):
            body = match[1]
            header = re.search(r'^\t\t\tName = "(.*?)",\n\t\t\tType = "(.*?)"', body, re.M)
            if not header:
                raise ValueError(f"{file.name}: unrecognized API entry")
            name, kind = header.groups()
            if namespace and kind == "Function":
                name = namespace[1] + "." + name
            literal = re.search(r'LiteralName = "(.*?)"', body)
            key = file.name, kind, literal[1] if literal else name
            if key in data:
                raise ValueError(f"Duplicate entry {key}")
            data[key] = (body, text.count("\n", 0, match.start()) + 2)
        if re.search(r'^\t\t\tName = "', text, re.M) and not ENTRY.search(text):
            raise ValueError(f"{file.name}: unknown documentation format")
    if not data:
        raise ValueError(f"No generated API entries in {path}")
    return data


def clean(text):
    return " ".join(text.split())


def guards(data):
    for (file, kind, name), (body, line) in data.items():
        flags, fields, section = [], [], ""
        for raw in body.splitlines():
            value = clean(raw).rstrip("=").strip()
            if value in ("Arguments", "Returns", "Fields", "Payload"):
                section = value
            if GUARD.search(value):
                if value.startswith("{ Name"):
                    field = value.split('"')[1]
                    fields.append(section + "." + field + " " +
                                  value.split('", ', 1)[1].split(", Documentation = ")[0])
                elif not value.startswith(("Documentation", "Name =")):
                    flags.append(value)
        if kind in ("Secret", "Precondition"):
            flags.append(clean(body))
        if flags or fields:
            yield name, kind, " ".join(flags), " | ".join(fields), f"{file}:{line}"


def changes(old, new):
    for key in sorted(old.keys() | new.keys()):
        before, i = old.get(key, ("", "-"))
        after, j = new.get(key, ("", "-"))
        if before == after:
            continue
        removed, added = [], []
        for line in difflib.ndiff(before.splitlines(), after.splitlines()):
            text = clean(line[2:])
            if line[0] in "+-" and text not in ("{", "},", ""):
                (added if line[0] == "+" else removed).append(text)
        if removed or added:
            yield (*key, "+" if not before else "-" if not after else "~", i, j,
                   " | ".join(removed), " | ".join(added))


def impacts(delta, root=ROOT):
    # Include short names for method calls, e.g. bar:SetValue(...).
    lookup = {}
    for file, kind, name, op, *rest in delta:
        for token in {name, name.rsplit(".", 1)[-1]}:
            lookup.setdefault(token, set()).add((name, file, op))
    for folder, pattern in (("assets", "*.lua"), ("references", "*.md")):
        for path in sorted((root / folder).rglob(pattern)):
            for line, text in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
                tokens = set(re.findall(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", text, re.ASCII))
                tokens.update(t.rsplit(".", 1)[-1] for t in list(tokens))
                hits = {hit for t in tokens for hit in lookup.get(t, ())}
                for hit in sorted(hits):
                    yield *hit, path.relative_to(root).as_posix(), line


def save(path, columns, rows, replace):
    with path.open("w" if replace else "x", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None,
                            lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def run(old, new, baseline, build, out, replace=False):
    if not all(re.fullmatch(r"\d+", s) for s in (baseline, build)) or baseline == build:
        raise ValueError("Supply two different numeric build IDs")
    a, b = index(old), index(new)
    delta = list(changes(a, b))
    hits = list(impacts(delta))
    reports = [
        (f"api-{build}.tsv", ["API", "Type", "Guards", "Fields", "Source"], sorted(guards(b))),
        (f"api-diff-{build}.tsv", ["File", "Type", "Name", "Change", baseline, build, "Removed", "Added"], delta),
        (f"review-{build}.tsv", ["API", "File", "Change", "Recipe", "Line"], hits)]
    out.mkdir(parents=True, exist_ok=True)
    for name, _, _ in reports:
        if (out / name).exists() and not replace:
            raise FileExistsError(f"{name} exists. Choose another --out or use --replace")
    for name, columns, rows in reports:
        save(out / name, columns, rows, replace)
    print(f"{len(a)} -> {len(b)} entries | {len(delta)} changes | {len(hits)} references to review")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("old", type=Path)
    cli.add_argument("new", type=Path)
    cli.add_argument("--baseline", required=True)
    cli.add_argument("--build", required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--replace", action="store_true")
    run(**vars(cli.parse_args()))
