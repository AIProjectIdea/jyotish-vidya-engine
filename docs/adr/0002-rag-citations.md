# ADR 0002: The assistant answers only from computed facts and cited rules

Status: accepted, 2026-12-28

## Context
Language models invent planetary positions and classical references such as "BPHS 24.7". Vedika's own FAQ warns of this, and an invented verse is worse than no citation. The product wins on trust or not at all.

## Decision
1. **The engine computes; the model only explains.** Each chart becomes numbered facts, `F1..Fn`: Lagna, Moon, every planet with house and dignity, current Mahadasha and Antardasha, the yogas found (or "none of the checked yogas"), Manglik with the houses, Kaal Sarp, and Sade Sati with its exact dates and signs.
2. **Retrieval** draws from `knowledge/rules.toml` (about 50 rules, each in Hindi and English, with its source, locus and a verification level) and from the owner's public-domain corpus (`jyotish corpus add`). It uses BM25 with Devanagari-aware tokens, plus bge-m3 embeddings through the local Ollama when available.
3. **Every sentence must end with a citation**, `[F3]` or `[rule-id]`, and every citation must be one that was supplied. `check_citations` rejects anything else. A rejected draft gets one retry with the problems listed. If that also fails, the answer is built from the facts and rules alone (`mode: rule-only`), which is always correct but less fluent.
4. **Verification level shown to the user**: `verse` (checked against the verse), `chapter`, `unchecked`, `tradition` (a later tradition, for example Kaal Sarp, which is not in BPHS) or `method`. Nothing claims a verse that has not been checked.
5. **Refused topics**: pregnancy, illness, death, investments, gambling and legal cases. These are consumer-law and health-claim risks (docs/VALIDATION.md).
6. **Local models, no API key**: qwen3:14b to write and bge-m3 to embed, both through Ollama on this PC. Set `JYOTISH_LLM_MODEL`, `JYOTISH_EMBED_MODEL` or `JYOTISH_OLLAMA_URL` to change them.

## Consequences
- The assistant "learns" Jyotish Vidya by adding rules and verses, not by training weights. Each addition is reviewable, cited and licensed.
- Answers are short and sometimes plain. Fabrication is structurally blocked, and tests prove it (tests/test_knowledge_rag.py).
