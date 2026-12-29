// Recorded local Qwen2.5-0.5B outputs for public examples only. Rebuild with scripts/record.mjs.
export const recorded = [
  {
    query: 'Working within AI guardrails: human approvals, least privilege',
    repo: 'apple-contacts-audit',
    rev: 'e42050ce4ac581ce38593efcb0cedca829916cba',
    path: '.agents/skills/apple-contacts-audit/scripts/contacts_mcp.py',
    line: 73,
    quote:
      '"contacts_cloud_apply": ("Apply the reviewed plan only with explicit user confirmation of its target and changes.",',
    claim: 'Apply the reviewed plan only with explicit user confirmation of its target and changes.',
  },
  {
    query: 'MCP servers or retrieval over structured data',
    repo: 'apple-contacts-audit',
    rev: 'e42050ce4ac581ce38593efcb0cedca829916cba',
    path: '.agents/skills/apple-contacts-audit/scripts/contacts_mcp.py',
    line: 264,
    quote: 'raise RpcError(-32602, "Missing MCP protocol version")',
    reason: 'overlap',
  },
  {
    query: 'Terraform, GitHub Actions, Kubernetes',
    repo: 'building-a-second-brain',
    rev: 'a7b49faf051ff9d1cae6395985baf191b19a35bd',
    path: '.github/workflows/ci.yml',
    line: 22,
    quote: '- uses: actions/setup-python@v5',
    reason: 'format',
  },
  {
    query: 'Python, FastAPI, Restate, and Redis',
    repo: 'building-a-second-brain',
    rev: 'a7b49faf051ff9d1cae6395985baf191b19a35bd',
    path: '.github/workflows/ci.yml',
    line: 26,
    quote: '- run: python -m pytest',
    claim: 'Run the Python module pytest.',
  },
  {
    query: 'What does contacts_cloud_apply require before making a change?',
    repo: 'apple-contacts-audit',
    rev: 'e42050ce4ac581ce38593efcb0cedca829916cba',
    path: '.agents/skills/apple-contacts-audit/scripts/contacts_mcp.py',
    line: 73,
    quote:
      '"contacts_cloud_apply": ("Apply the reviewed plan only with explicit user confirmation of its target and changes.",',
    claim: 'explicit user confirmation of its target and changes.',
  },
]
