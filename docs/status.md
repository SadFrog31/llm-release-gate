# Status

M0–M6 implemented. [Acceptance criteria](project.md) include clean-checkout reproduction and green CI. Run the [reproduction check](development.md) on any new revision.

The hand-authored development replay deliberately blocks. The separate [local experiment](results.md) captured 48 valid responses after freeze f05f52e. Both seeds blocked with 11 new failed checks across three cases. Keep the candidate blocked. Preserve the frozen evidence and use fresh held-out cases for future evaluations.

The offline audit verified 52 development checks and 102 held-out checks. Replay now rejects replaced evidence, changed manifest types and inconsistent repeat results. No experimental inputs or outputs changed.

Standalone verification now compares canonical JSON, including nested types. All 45 offline tests passed. The original verifier bytes are preserved in gate/protocol_v1.txt. Sealed replay checks the maintained verifier separately. The stored verdict remains BLOCK.
