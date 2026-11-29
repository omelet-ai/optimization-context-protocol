import argparse
import hashlib
import json
from pathlib import Path

from ocp_candidate.contract import parse_json
from . import assess


def main():
    parser = argparse.ArgumentParser(description="Check an installed descriptor against its engine and recorded observations")
    for name in ("descriptor", "engine-contract", "package"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--evidence", type=Path)
    args = vars(parser.parse_args())
    try:
        def read(name):
            return parse_json(args[name].read_text(encoding="utf8"))
        with args["package"].open("rb") as package:
            pin = hashlib.file_digest(package, "sha256").hexdigest()
        report = assess(read("descriptor"), read("engine-contract"), pin,
                        read("evidence") if args["evidence"] else None)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(json.dumps({"status": "fail", "reason": str(error)}))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
