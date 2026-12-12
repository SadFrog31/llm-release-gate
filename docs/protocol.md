# Held-1 protocol

Before generation commit the suite and [manifest](../study/freeze.json). Use that Git revision as the reference for integrity checks. Hashes detect drift, not malicious replacement of the manifest.

Compare the two pinned prompt variants on one local Qwen 3.5 9B digest. Use the same policy and constrained output schema. Supply no expected answers. For seeds 17 then 43 in suite order request baseline then candidate for each question. Capture 48 samples, one attempt per slot. No retries, substitutions, early stopping or tuning. Record transport errors and retain original response content before scoring.

Require complete, valid pairs. Any missing, extra, duplicate, malformed or truncated sample or integrity failure gives ERROR. Otherwise compare every paired check independently. Zero new failures allowed across both seeds. One or more regressions means BLOCK even if more checks improved. Persistent failures alone allow PASS. No latency or absolute accuracy threshold.

This small synthetic set uses the same policy as development. It tests new phrasings and combinations, including time arithmetic. It is public and single-use for this comparison. After exposure reserve new cases for future claims.
