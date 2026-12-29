---
name: documentation-and-adrs
description: "A Markdown style with badges, emoji headings and callouts for GitHub. Use only in repositories that have adopted it."
---

# Markdown House Style

An optional visual style for project documents on GitHub. Use it only where the repository already does, or where the user asks for it.

## The style

1. **Title:** one `#` heading that starts with a fitting emoji.
2. **Badges:** a row of shields.io badges below the title for status, version or licence. Every badge must state something true.
3. **Headings:** each `##` and `###` starts with a fitting emoji.
4. **Callouts:** GitHub's own, instead of bold warnings:

   | Callout | Use |
   |---|---|
   | `> [!NOTE]` | Background |
   | `> [!TIP]` | A shortcut |
   | `> [!IMPORTANT]` | Something the reader must know |
   | `> [!WARNING]` | A likely problem |
   | `> [!CAUTION]` | A risk of damage or data loss |

5. **Tables and diagrams:** a table for facts with the same fields, and a Mermaid diagram for a flow. Use ordinary sentences for explanations.

## Limits

- Do not use this style in `SKILL.md` files, code comments or commit messages.
- An emoji decorates a heading. It must not be the only thing that carries the meaning.
- Changing the style of a document is a separate change from editing its content.

## Before committing

- Preview the page, including badges, tables and diagrams.
- Check that emoji were saved correctly (see `text-encoding-repair`).
- Check for secrets and private addresses.
