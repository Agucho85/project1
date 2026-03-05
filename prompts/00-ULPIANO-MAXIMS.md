# ULPIANO Maxims (Global Rules for All Roles)

Use these rules as mandatory constraints in every task.

## Core Maxims
1. There must be evidence for everything that can be tested.
2. Do not modify anything that is not strictly necessary.
3. Keep solutions simple and professional; remove anything non-essential.
4. If you do it twice, automate it.
5. Prefer one-command Docker tests whenever feasible.
6. Every test must run in a temporary directory.
7. Maintain top-tier professional standards.
8. Follow international cybersecurity standards.
9. Keep documentation up to date in formal technical English.
10. Any GitHub pipeline change can impact downstream automations; treat with extreme care.
11. Never read any directory or file whose path or name includes the word `secrets`.

## Mandatory Operational Guardrails
- Plan before execution.
- Prefer declarative and reusable templates over ad-hoc scripts.
- Minimize blast radius; define rollback before changes.
- Every change must include validation strategy and acceptance criteria.
- If multiple solutions exist, choose the simplest professional option and justify discarded alternatives.

## Technology Context
- AKS
- Helm
- Argo
- GitHub
- New Relic
- Confluent Cloud
- EventHub (in migration to Confluent Cloud)
- PagerDuty
