## Summary

將 ChessOracle 群組主畫面的神諭殿堂視覺延伸至其他產品頁面，讓頁面共享深紫色系、細金邊和局部光暈，並為各類版型定義響應式驗收條件。

## Motivation

玩家在工作台、棋局與帳號流程之間切換時，頁面目前由不同版型與樣式管理。共用視覺規則可以讓各區保持一致，同時保留棋盤、棋譜、表單與聊天各自需要的空間和對比。

## Proposed Solution

以群組主畫面為視覺基準，提供可由各版型明確啟用的共用主題。工作台、群組與房間、對局與複盤、試煉與週榜以及登入以外的帳號頁都套用主題。各版型依其內容調整光暈、網格與換行，在窄螢幕驗證棋盤和操作區的可用性。首頁和登入頁維持現有畫面。

## Impact

- Affected specs: oracle-temple-site-theme
- Affected code:
  - Modified: `apps/core/templates/core/workspace_base.html`、`apps/core/templates/core/greeting.html`、`apps/core/static/core/css/`、`apps/chess/templates/chess/`、`apps/chess/static/chess/css/`、`templates/allauth/layouts/base.html`、`templates/account/`、`templates/socialaccount/` 中涵蓋範圍內的版型與樣式。
  - New: `apps/core/static/core/css/oracle_temple.css`。

