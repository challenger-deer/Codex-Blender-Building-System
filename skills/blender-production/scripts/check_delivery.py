"""Compare protected scene data and check deliverables. No Blender dependency."""
import argparse
import json
from pathlib import Path


def changes(old, new):
    if old["schema"] != 1 or new["schema"] != 1 or old["scope"] != new["scope"]:
        raise ValueError("Use reports with matching schema and scope")
    if old["blender"] != new["blender"]:
        raise ValueError("Blender versions differ. Reinspect in one version.")
    result = []
    for group in ("settings", "objects"):
        a, b = old[group], new[group]
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b:
                result.append([group, key, "added" if key in b else "removed"])
            elif group == "objects":
                result.extend([group, key, prop] for prop in sorted(set(a[key]) | set(b[key]))
                              if a[key].get(prop) != b[key].get(prop))
            elif a[key] != b[key]:
                result.append([group, key])
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("report", type=Path)
    p.add_argument("--before", type=Path)
    p.add_argument("--allow", nargs=2, action="append", default=[], metavar=("OBJECT", "FIELD"))
    p.add_argument("--expect", nargs=2, action="append", default=[], metavar=("OBJECT", "FIELD"))
    p.add_argument("--allow-setting", action="append", default=[])
    p.add_argument("--file", type=Path, action="append", default=[])
    args = p.parse_args()
    cur = json.loads(args.report.read_text(encoding="utf-8"))
    if cur["schema"] != 1 or not cur["objects"]:
        p.error("Expected a non-empty schema 1 report")
    if (args.allow or args.allow_setting or args.expect) and not args.before:
        p.error("Allow list requires --before")
    delta = changes(json.loads(args.before.read_text(encoding="utf-8")), cur) if args.before else []
    allowed = [["objects", *pair] for pair in args.allow] + [["settings", k] for k in args.allow_setting]
    expected = [["objects", *pair] for pair in args.expect]
    unchanged = [item for item in expected if item not in delta]
    unknown = [item for item in allowed + expected if
               (item[0] == "settings" and item[1] not in cur["settings"]) or
               (item[0] == "objects" and item[2] not in ("added", "removed")
                and item[2] not in cur["objects"].get(item[1], {}))]
    unexpected = [item for item in delta if item not in allowed + expected]
    missing = [str(i) for i in args.file if not i.is_file() or not i.stat().st_size]
    result = dict(changed=delta, unexpected=unexpected, absent_or_empty=missing,
                  expected_but_unchanged=unchanged, unknown_fields=unknown,
                  issues=cur["issues"], missing=cur["missing"], manual=cur["manual"])
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(any(v for k, v in result.items() if k != "changed"))


if __name__ == "__main__":
    raise SystemExit(main())
