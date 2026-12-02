---
type: Documentation
title: Growth Wiki HITL Schema
description: Frontmatter and HITL write-back conventions for growth-wiki-hitl.
status: stable
---

# Growth Wiki HITL Schema

## Frontmatter

Every public page requires:

- `type`: e.g. `Overview`, `Question`, `Creator Case`, `Platform Guidance`, `Strategy Evidence`
- `title`: clear page title
- `description`: concise summary including evidence boundary
- `status`: `draft` (unverified), `stable` (human-reviewed & verified), or `deprecated`
- `stale_after`: quoted `"YYYY-MM-DD"` string for time-sensitive platform rules or figures
- `sources`: traceable citations pointing to upstream URLs or `creator-growth-okf-kb` `/raw/` snapshots

## HITL Write-Back Template

When a page is clarified through A2UI co-reading, record human conclusions explicitly under these three headings:

1. **回答了問題的哪一部分**：Which part of the driving question this page resolves.
2. **目前證據還沒證明什麼**：Explicit gaps, observational limits, or unestablished causality.
3. **人類判斷與適用條件**：What `human:paul` decided to test, adopt, or defer, and under what conditions.
