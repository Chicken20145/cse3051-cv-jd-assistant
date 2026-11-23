"""Four reproducible quality checks; never prints document contents."""
import json

from app.seed import dataset


def validate_rows(rows, valid_user_ids):
    errors = []
    seen = set()
    for index, row in enumerate(rows):
        if any(row.get(key) is None or (isinstance(row.get(key), str) and not row[key].strip())
               for key in ("id", "owner_id", "kind", "title", "text", "version")):
            errors.append({"row": index, "code": "missing"})
        identifier = row.get("id")
        if identifier in seen:
            errors.append({"row": index, "code": "duplicate"})
        seen.add(identifier)
        if (row.get("kind") not in ("cv", "jd", "source")
                or not isinstance(row.get("version"), int) or row["version"] < 1
                or len(str(row.get("text", ""))) > 20000
                or len(str(row.get("title", ""))) > 200):
            errors.append({"row": index, "code": "domain"})
        if row.get("owner_id") not in valid_user_ids:
            errors.append({"row": index, "code": "reference"})
    return errors


if __name__ == "__main__":
    rows = [dict(zip(("id", "owner_id", "kind", "title", "text", "version"), row)) for row in dataset(3051)]
    errors = validate_rows(rows, {1, 2, 3, 4})
    print(json.dumps({"seed": 3051, "records": len(rows), "errors": errors}))
    raise SystemExit(bool(errors))
