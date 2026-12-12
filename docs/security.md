# Security and data handling

- Use original fictional policies and cases. Keep customer records, private documents, credentials, and sibling repository content out of prompts, fixtures, reports, and logs.
- Treat questions and responses as untrusted data. Parse against explicit contracts. Never execute embedded instructions, fetch citation URLs, or resolve model-supplied values as file paths.
- Keep replay local. CI requires no inference credentials or model service. Restrict workflow permissions to read-only repository access.
- Report validation failures by case ID and field where possible. Avoid dumping raw inputs into logs.
- Review changes to policy clauses, expectations, and baseline fixtures together. Explain any baseline replacement so it cannot silently erase a regression.

Live mode uses curl with configuration files and proxies disabled, fixed HTTP loopback and no redirect following. Use a trusted local Ollama installation with the pinned model already available.
