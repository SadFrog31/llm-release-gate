# Prompts and fixture provenance

M0 contains no generation prompt. M1 uses hand-authored synthetic response pairs. Label both roles as hand-authored and record the policy version, fixture revision, and purpose of deliberate changes. Keep expected answers separate from responses.

## Local generation

Version the prompt template. Supply the fictional policy with clause IDs, the question, and the response contract. Ask for a structured decision, fact IDs, and citations. Require abstention when the supplied evidence is insufficient. Exclude expected answers and the other role's response.

Record the template revision, policy and case revisions, local model identifier and digest, generation settings, and seed if supported. Save the original output before validation. Replay saved outputs to reproduce a comparison even when fresh generation varies.

In development revision dev-1 the baseline wrongly approves R02 and omits GEN-01 on W04. The candidate corrects R02, keeps W04 unchanged, drops a fact and replaces a citation on W01, and guesses on W05.

[Ollama adapter](../gate/ollama.py) pins Qwen 3.5 9B by digest for both roles. The baseline uses a short instruction. The candidate adds rule order and abstention guidance. Both constrain IDs via JSON schema and disable thinking. Run `.venv/bin/python -m gate.ollama` for two live R01 smoke samples at seed 7. Add `--windows` under WSL to use Windows curl on Windows loopback. Requires the pinned local installation. No pulls or remote fallback.

Held-1 uses the exact adapter hashed in [freeze.json](../study/freeze.json). Each line of [samples.jsonl](../study/samples.jsonl) stores one original answer string with identifiers, completion status, generated token count and Ollama total duration in nanoseconds. Case IDs are assigned by the runner. Ollama sees the policy and question only alongside the prompt and format instructions.
