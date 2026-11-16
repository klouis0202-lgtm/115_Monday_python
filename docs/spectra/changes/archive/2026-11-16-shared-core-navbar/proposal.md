## Summary

將可共用的導覽列結構與樣式整理到 core，並為結構相近的頁面建立模板繼承規則。

## Motivation

工作區與帳號頁重複品牌和導覽結構，共用導覽樣式卻位於 chess app，維護時容易讓頁面不一致並造成跨 app 依賴。

## Proposed Solution

建立 core 的共用導覽模板、導覽 CSS 與可擴充的基礎模板；遷移房間、群組及既有帳號佈局，並讓首頁、登入頁和對局頁共用合適的品牌或導覽結構，同時保留原有內容、連結、狀態及外觀。新增 shared-core-navigation 規格；既有 chess-static-assets 規格仍適用，其需求不變。

## Impact

- Affected specs: shared-core-navigation（新增）
- Affected code:
  - Modified: apps/chess/templates/chess/
  - Modified: apps/chess/static/chess/css/dark_theme.css
  - Modified: apps/core/templates/core/home.html
  - Modified: templates/allauth/layouts/base.html
  - Modified: templates/account/login.html
  - New: apps/core/templates/core/
  - New: apps/core/static/core/css/
  - Removed: 遷移完成後移除不再使用的重複導覽模板或規則。
