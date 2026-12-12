# Prompts and fixture provenance

M0 contains no generation prompt. M1 uses hand-authored synthetic response pairs. Label both roles as hand-authored and record the policy version, fixture revision, and purpose of deliberate changes. Keep expected answers separate from responses.

## Later local generation

Version the prompt template. Supply the fictional policy with clause IDs, the question, and the response contract. Ask for a structured decision, fact IDs, and citations. Require abstention when the supplied evidence is insufficient. Exclude expected answers and the other role's response.

Record the template revision, policy and case revisions, local model identifier and digest, generation settings, and seed if supported. Save the original output before validation. Replay saved outputs to reproduce a comparison even when fresh generation varies.

In development revision dev-1 the baseline wrongly approves R02 and omits GEN-01 on W04. The candidate corrects R02, keeps W04 unchanged, drops a fact and replaces a citation on W01, and guesses on W05.
