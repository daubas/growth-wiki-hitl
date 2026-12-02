# Growth Wiki HITL (`daubas/growth-wiki-hitl`)

Human-in-the-loop (HITL) Growth Wiki built from real human questions, co-read in Chrome via HatWiki WebMCP + A2UI, and compiled back into Git.

## Workflow

1. Start from a real question in `questions/` (for example, `questions/what-should-a-view-lead-to.md`).
2. Open a related `draft` entry in HatWiki (`https://hatwiki.daubas-chen.workers.dev` or your dedicated Worker deployment) and ask your Chrome WebMCP agent to run `render_reading_ui`.
3. Clarify dense sections, flag gaps, and record human judgment directly on the A2UI cards.
4. Submit feedback (`get_reading_responses`), save to the collaboration draft (`save_draft`), run `inspect_changes`, and publish back to Git (`edit_page`).

## Provenance

Seed entries in `cases/`, `platforms/`, and `strategies/` are imported from `castle-studio-work/creator-growth-okf-kb` (`status: draft`) for question-driven HITL co-reading.

## Wrangler deployment

To serve this repository from HatWiki, configure a Cloudflare Worker using `wrangler.growth-wiki-hitl.jsonc` in `daubas/hatwiki` with `WIKI_REPO="daubas/growth-wiki-hitl"`.
