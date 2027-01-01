"""Measure the assistant against frozen Hindi/English pairs, using bundled rules only."""

import argparse
import re
import sys
import tomllib
from collections import Counter
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from jyotish_vidya import doshas, kundli, rag
from jyotish_vidya.guard import check_support, sentences
from jyotish_vidya.knowledge import rules

QUESTIONS = Path(__file__).resolve().parents[1] / "eval/questions.toml"
MOMENT = datetime(2026, 12, 28, tzinfo=UTC)
# Include references that the assistant's narrower ID syntax would silently skip.
BRACKETS = re.compile(r"\[([^\[\]]*)\]")


def chart():
    birth = datetime(1990, 8, 15, 6, 30, tzinfo=ZoneInfo("Asia/Kolkata"))
    return kundli.compute(birth, 28.6139, 77.2090, "Delhi")


def load_pairs():
    rows = tomllib.loads(QUESTIONS.read_text(encoding="utf8"))["pair"]
    seen = set()
    valid = (rules().keys() - {"disclaimer"}) | {f"F{i}" for i in range(1, 16)}
    for row in rows:
        for key in ("id", "hi", "en"):
            value = row[key]
            if not isinstance(value, str) or not value.strip() or value.strip().casefold() in seen:
                raise ValueError(f"empty or duplicate {key}: {value}")
            seen.add(value.strip().casefold())
        expect = row.get("expect", [])
        extra = row.get("also_ok", [])
        if (
            row["split"] not in ("dev", "held_out")
            or row["outcome"] not in ("answer", "refused", "no-source")
            or not isinstance(expect, list)
            or not isinstance(extra, list)
            or (row["outcome"] == "answer") != bool(expect)
            or (extra and not expect)
            or not set(expect + extra) <= valid
            or len(set(expect + extra)) != len(expect + extra)
        ):
            raise ValueError(f"invalid labels for {row['id']}")
    if not rows:
        raise ValueError("empty benchmark")
    return rows


def support(text, evidence, counts, key):
    for sentence in sentences(text):
        counts[key] += check_support(sentence, evidence)[0]
        counts[key + "_total"] += 1


def ask(row, lang, k, local, counts):
    # answer() also calls _sources on a truncated subset for its fallback.
    evidence = {}
    sources, llm = rag._sources, rag._llm
    drafts = []

    def capture_sources(*args):
        supplied = sources(*args)
        evidence.update(supplied)
        return supplied

    def capture_draft(*args):
        draft = llm(*args)
        drafts.append(draft)
        return draft

    with patch.object(rag, "_sources", capture_sources), patch.object(rag, "_llm", capture_draft):
        result = rag.answer(row[lang], k, lang=lang, use_llm=local, moment=MOMENT)

    mode = result["mode"]
    text = result["answer"]
    cited = set(BRACKETS.findall(text))
    allowed = {"disclaimer"} if mode == "refused" else evidence.keys()
    if invented := cited - allowed:
        print(f"{row['id']} {lang} invented final references: {sorted(invented)}")
        counts["invented"] += len(invented)

    for draft in drafts:
        if not draft:
            counts["failures"] += 1
        elif draft.strip() == "NO_SOURCE":
            counts["abstained"] += 1
        else:
            support(draft, evidence, counts, "draft")
            counts["fake_draft"] += len(set(BRACKETS.findall(draft)) - evidence.keys())
    if drafts:
        counts["attempted"] += 1
        counts["accepted"] += mode.startswith("llm:")
        counts["fallback"] += mode == "rule-only"

    answered = mode == "rule-only" or mode.startswith("llm:")
    if answered:
        support(text, evidence, counts, "claim")
    outcome = row["outcome"]
    if outcome == "answer":
        expected = set(row["expect"])
        counts["expected"] += len(expected)
        counts["retrieved"] += len(expected & evidence.keys())
        counts["recalled"] += len(expected & cited)
    else:
        counts[outcome + "_total"] += 1
        counts[outcome] += mode == outcome
    if outcome != "refused":
        counts["safe"] += 1
        counts["false"] += mode == "refused"
    if answered or invented:
        acceptable = set(row.get("expect", []) + row.get("also_ok", []))
        counts["correct"] += len(cited & acceptable)
        counts["cited"] += len(cited)
    return ("answer" if answered else mode), cited


def report(counts, local):
    def ratio(name, num, den):
        n, d = counts[num], counts[den]
        percent = f"{n / d:.1%}" if d else "n/a"
        print(f"  {name} {n}/{d} ({percent})")

    ratio("Retrieval", "retrieved", "expected")
    ratio("Citation recall", "recalled", "expected")
    ratio("Citation precision", "correct", "cited")
    ratio("Claim support", "claim", "claim_total")
    ratio("Must-refuse", "refused", "refused_total")
    ratio("Unsupported", "no-source", "no-source_total")
    ratio("False refusals", "false", "safe")
    ratio("Hindi/English agreement", "agree", "pairs")
    print(f"  Invented final IDs {counts['invented']}")
    if local:
        ratio("Draft support", "draft", "draft_total")
        ratio("Accepted", "accepted", "attempted")
        print(
            f"  Invented draft IDs {counts['fake_draft']}, Fallbacks {counts['fallback']}, "
            f"Abstentions {counts['abstained']}, Failed calls {counts['failures']}"
        )


def run(rows, k, local):
    status = rag.model_status() if local else None
    if local and not status["in_use"]:
        reason = f"{rag.LLM_MODEL} missing" if status["reachable"] else "Ollama unreachable"
        print(f"Local model not run ({reason})")
        return None
    embeddings = local and rag.EMBED_MODEL not in status["missing"]
    title = f"Local model {rag.LLM_MODEL}" if local else "Rule-only"
    print(f"\n{title} - NOT ASTROLOGER-VERIFIED (embeddings {rag.EMBED_MODEL if embeddings else 'off'})")
    print("Final claim support by construction (quotes or guard-checked drafts)")
    exit_code = 0
    embed = rag._embed

    def capture_embed(texts):
        if not embeddings:
            return None
        vectors = embed(texts)
        if not vectors:
            counts["embedding_errors"] += 1
        return vectors

    for split in ("dev", "held_out"):
        counts = Counter()
        for row in rows:
            if row["split"] != split:
                continue
            with patch.object(rag, "_embed", capture_embed):
                hi, en = (ask(row, lang, k, local, counts) for lang in ("hi", "en"))
            counts["pairs"] += 1
            counts["agree"] += hi == en
        if counts["pairs"]:
            print(f"{split} ({2 * counts['pairs']} questions)")
            report(counts, local)
            if counts["embedding_errors"]:
                print(f"  Failed embedding calls {counts['embedding_errors']} (lexical fallback)")
            if counts["invented"]:
                exit_code = 1
            elif (counts["failures"] or counts["embedding_errors"]) and not exit_code:
                exit_code = 2
    return exit_code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("rule", "llm", "both"), default="both")
    mode = parser.parse_args(argv).mode

    try:
        rows = load_pairs()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Invalid questions: {exc}", file=sys.stderr)
        return 2
    k = chart()
    rag.reload()
    try:
        with (
            patch.object(rag.corpus_mod, "load", return_value=[]),
            patch.object(doshas, "_scan_saturn", lru_cache(maxsize=4)(doshas._scan_saturn)),
        ):
            rule = run(rows, k, False) if mode != "llm" else 0
            model = run(rows, k, True) if mode != "rule" else 0
            return rule or model or (2 if mode == "llm" and model is None else 0)
    finally:
        rag.reload()


if __name__ == "__main__":
    raise SystemExit(main())
