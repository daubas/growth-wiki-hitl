## 這個 PR 回答或改變了什麼

<!-- 對應哪個問題／決策？結論有何不同？ -->

## 改動頁面

<!-- 列出 pageId，例如 questions/what-should-a-view-lead-to -->

## 提交前檢查

- [ ] 條目只放在 `questions/`、`cases/`、`platforms/`、`strategies/`（或根目錄 `overview.md`），沒有 `candidates/` 殘留
- [ ] 新頁面以 `status: draft` 起始
- [ ] `sources` 每筆都有 `id`、`resource`、`title`、`author`、`last_modified`
- [ ] 公開來源我實際開啟核對過；私有來源只寫受控摘要，標記 `access: private`
- [ ] 沒有本機絕對路徑、私有素材原文或個資（本分支與本 PR 都是公開可見）
- [ ] 時效性條目有 `stale_after: "YYYY-MM-DD"`
- [ ] 有寫「目前證據還沒證明什麼（Open Gaps）」
- [ ] 若新結論推翻舊結論，已在「演進與取代紀錄」標明，舊頁改為 `deprecated`
- [ ] 本機跑過 `python3 -B .github/scripts/check_pr_gate.py`

## 升格 `stable`（沒有升格可略過）

- [ ] 由人類審查者逐條核對來源與證據界線後，填入 `approved_by: "human:<id>"` 與 `approved_at`

## 動到 `.github/**`

- [ ] 沒有動到；或已請維護者特別審查（Gate 與部署規則本身的改動）

合併方式：使用 **Merge commit**。合併後把最新 `main` 同步回個人分支，不要 force reset。
