---
type: Documentation
title: Growth Wiki HITL Schema
description: growth-wiki-hitl 的目錄白名單、frontmatter 契約、證據規則與 GitHub PR 寫回流程。
status: stable
---

# Growth Wiki HITL Schema

這份規格是 PR Gate（`.github/scripts/check_pr_gate.py`）的依據。

## 寫回流程：GitHub 個人分支 + PR Gate

1. 改動與新增一律先寫到個人分支。有寫入權限的協作者使用 `contrib/u-<userId>/wiki`；沒有寫入權限的 GitHub 帳號以 fork 送 cross-repo PR。HatWiki 只是操作與預覽介面，紀錄以 GitHub 為準。
2. 新頁面以 `status: draft` 起始。
3. 向 `main` 開 PR。PR Gate 必須通過，並由人審查。
4. 以 **Merge commit** 合併。合併後把最新 `main` 同步回個人分支；仍有未合併提交時不得 force reset。
5. `main` 有新提交即觸發公開站重建部署（`.github/workflows/deploy-on-main.yml`）。

個人分支與 PR 都是公開可見的，私人內容不要寫進任何分支。

`main` 的 branch ruleset（強制 PR、審查、`pr-gate` 必要檢查）需在 GitHub 設定，本 repo 的檔案無法代為啟用。

## 目錄白名單

| 位置 | 用途 |
|---|---|
| `questions/` | 真實問題與決策 |
| `cases/` | 創作者案例 |
| `platforms/` | 平台說法 |
| `strategies/` | 策略證據 |
| `overview.md` | 唯一允許的根導覽頁 |

另外保留 `SCHEMA.md`、`README.md`、`.gitignore` 與 `.github/**`。內容目錄只放 `.md`。任何 `candidates/**`、`raw/` 目錄、符號連結與未列舉的目錄或根檔案都會被拒收。

## Frontmatter

| 欄位 | 規則 |
|---|---|
| `type` | 必填。`Overview` 只限 `overview.md`，`Documentation` 只限 `SCHEMA.md` |
| `title` | 必填 |
| `description` | 建議填寫，包含證據界線 |
| `status` | 必填：`draft` / `stable` / `deprecated` |
| `stale_after` | 時效性條目必填，加引號的 `"YYYY-MM-DD"` |
| `time_sensitive` | 內容頁預設視為時效性；確定不是才寫 `time_sensitive: false`。`Platform Guidance` 不可豁免 |
| `sources` | 見下節 |
| `approved_by` / `approved_at` | `stable` 內容頁必填的人類核准紀錄 |

Gate 只接受 YAML 的嚴格子集：`key: value`、引號字串、`>-` / `|` 區塊字串、清單、一層巢狀欄位。不支援 flow collection（`[a, b]`）、anchor、tag 與跨行的一般值。

## `status`

- `draft`：未完成逐條核對，或仍是待驗假說。下游 Agent 不得當作 SOP 依據。
- `stable`：通過人工核准、來源追溯與證據界線檢查。下游 Agent 可引用，格式固定為 `pageId@commitSha`。
- `deprecated`：已被取代或失效，保留歷史脈絡。

Agent 不可自行把頁面升為 `stable`。

## `sources`

每一筆都要有以下欄位：

```yaml
sources:
  - id: youtube-performance-faq
    resource: https://support.google.com/youtube/answer/141805?hl=en
    title: "YouTube performance FAQ & Troubleshooting"
    author: "google/youtube-help"
    last_modified: "unknown"
    accessed_at: "2026-08-27"
```

- `id`：頁內唯一，內文用 `[^id]` 引用。
- `last_modified`：`YYYY-MM-DD`。來源沒有公開日期時寫 `"unknown"`，並加 `accessed_at`。不要用擷取時間冒充修改日期。
- `resource`：公開 `http(s)` URL；或私有參考。

私有或內部來源只能這樣寫：

```yaml
  - id: private-example
    resource: urn:growth-wiki:private:example-slug
    access: private
    title: "（私有參考，不可公開取用）受控摘要說明"
    author: "process:example"
    last_modified: "unknown"
    accessed_at: "2026-12-04"
```

外人只能看到摘要標記，無法取得原檔，也不能據此獨立查證。不得放本機絕對路徑、私有工作區路徑或 `raw/` 快照路徑。

內文連結只能指向公開 URL、頁內錨點，或本庫現有頁面。

## `stable` 強制規則（內容目錄）

1. `sources` 欄位完整，且至少一筆是可公開核對的 URL（不能只靠私有參考）。
2. 有以下四段且各段非空（標題需包含這些字樣）：
   - **結論與適用條件**
   - **支持證據與來源**（區分第一方公告、觀察關聯、實測結果）
   - **目前證據還沒證明什麼（Open Gaps）**（證據界線段落，也是邀請補實測的入口）
   - **演進與取代紀錄**（被新證據推翻時標明取代關係）
3. 時效性條目有 `stale_after`。
4. 有 `approved_by: "human:<id>"` 與 `approved_at: "YYYY-MM-DD"`。

`draft` 頁建議沿用四段式結構，但 Gate 不強制；frontmatter、來源格式、`stale_after`、連結與路徑檢查仍然適用。

### 導覽頁例外

- `overview.md`（`type: Overview`）為 `stable` 時仍需 `sources`，但可用本庫現有頁面（`/目錄/頁面.md`）當來源；不要求四段式、`stale_after` 與核准欄位。
- `SCHEMA.md` 是規格文件，不屬於公開條目，不套用證據規則。

## Gate 檢查不到的事

Gate 只檢查格式與結構。URL 是否打得開、來源是否真的支持主張、摘要是否洩漏私人資訊，都要靠審查者。
