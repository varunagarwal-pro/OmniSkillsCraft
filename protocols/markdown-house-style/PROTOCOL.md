---
name: markdown-house-style
description: Enforces GitHub Flavored Markdown (GFM) visual standards across all Markdown files (.md) of the project. Mandates expressive H1-H3 header emojis, shields.io status badge rows, GitHub callout admonitions, and structured tables. Use whenever creating, reviewing, or styling any README.md, docs/*.md, Tasks.md, or SKILL.md file.
---

# 🎨 Enterprise Markdown Style & Visual Compliance (`markdown-house-style`)

This skill enforces the visual design policy of `AGENTS.md`, "Documents", across all Markdown files created or updated in the project (`README.md`, `docs/*.md`, `Tasks.md`, service-level READMEs, and `.agents/skills/*/SKILL.md`).

## 🎨 1. Mandatory Visual Formatting Standards

Every `.md` file in the project MUST adhere to these 5 rules:

1. **Title Icon/Emoji (H1):** Every document must begin with a single `#` H1 header prefixed with a domain-appropriate emoji (e.g., `# 🏗️ Platform Infrastructure`, `# 🛡️ Security Gateway`, `# 📈 Reporting Engine`).
2. **Shields.io Badge Row:** Immediately below the H1 title (or opening blockquote), include a shields.io status badge row indicating project, status, and version:

   ![Project](https://img.shields.io/badge/Project-Name-0A66C2?style=flat-square)
   ![Status](https://img.shields.io/badge/Status-Active-brightgreen?style=flat-square)
   ![Version](https://img.shields.io/badge/Version-9.0.0-blue?style=flat-square)
3. **Emoji Section Headers (H2 & H3):** Prefix every `##` and `###` section header with a contextually meaningful emoji:
   - `## 📡 Networking & Endpoints`
   - `## 🔒 Security & Credential Governance`
   - `## ⚡ Execution Workflows`
   - `## 🧰 Automation Tools & Scripts`
   - `## 📊 Verification & Metrics`
4. **GitHub Callout Admonitions:** Use native GitHub blockquote admonitions instead of bolded inline warning text:
   - `> [!NOTE]` — Architectural context or operational background
   - `> [!TIP]` — Concurrency optimizations or CLI shortcuts
   - `> [!IMPORTANT]` — Mandatory prerequisites or project rules
   - `> [!WARNING]` — Known failure modes or operational traps
   - `> [!CAUTION]` — High-risk actions affecting live production nodes or credentials
5. **Structured Tables Over Text Walls:** Present server matrices, port mappings, CLI flags, and multi-item comparisons using Markdown pipe tables (`| Col |`) or Mermaid diagrams (` ```mermaid `) rather than dense paragraphs.

## 🧪 2. Pre-Commit Compliance Verification

Run this automated check via `reliable-scripting` (or inspect after surgical edits via `surgical-doc-editing`) to verify header icons, zero raw secrets, and UTF-8 integrity:

```text
# Verify zero UTF-8 mojibake corruptions in modified Markdown files (read-only)
python <skills folder>/text-encoding-repair/scripts/scan_text.py "<target_file.md>"
```

For `Tasks.md`, the glyph and section-badge rules of `task-tracking` apply in addition to this policy, and approved tasks are locked.
