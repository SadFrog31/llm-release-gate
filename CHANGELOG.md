# Changelog

Dates are commit dates. Results are in [docs/results.md](docs/results.md).

## Planned (not started)

- Larger answer suite with more seeds, so blocks can be separated from noise with more confidence (current study: 3 questions, 2 seeds).

## 2026-12-15

- Invented facts now fail; added strict extra-ID checks and seed-noise separation (`gate.noise`).

## 2026-12-14

- Separated regression checks from promotion rules; isolated study replications.

## 2026-12-13

- Validated paired retrieval evidence; new unsupported matches now block.
- Compared custom paired answers and rankings separately from sealed releases.
- Reproduced evidence offline in CI; added the blocked-release diagram.

## 2026-12-12

- M0–M6: scope and contracts, offline replay with synthetic regression CI, paired repeats, structured capture from pinned local Ollama, frozen held-1 cases and rules, 48 preserved samples, documented failures.
- Fail closed on manifest, sample and report drift.
