"""Fail closed unless at least 60% of all generated mutants were killed."""

import json
from pathlib import Path


def main() -> int:
    stats = json.loads(Path("mutants/mutmut-cicd-stats.json").read_text(encoding="utf-8"))
    killed, total = stats["killed"], stats["total"]
    if total <= 0 or not 0 <= killed <= total:
        raise SystemExit("No valid mutation results")
    print(f"Mutation score {killed}/{total} ({killed / total:.1%}), minimum 60%")
    return int(killed * 100 < 60 * total)


if __name__ == "__main__":
    raise SystemExit(main())
