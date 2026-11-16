## Context

對局模板內含頁面 CSS 和棋盤 JavaScript；共用深色模板包含 meta 標籤及 CSS。專案已啟用 django.contrib.staticfiles，棋盤的方向和玩家顏色由 data 屬性提供。

## Goals / Non-Goals

**Goals:** 將 chess 專屬樣式與腳本獨立，維持既有畫面、互動和載入順序。

**Non-Goals:** 不更改棋規、視覺設計、Tailwind CDN 或其他 app 共用的 templates/partials/palette.html。

## Decisions

### 使用 app 範圍的靜態資源

將共用深色 CSS、對局 CSS、對局 JS 分別放在 apps/chess/static/chess/css/ 和 apps/chess/static/chess/js/，以 Django static 標籤連結；這比把程式保留在 HTML 更容易維護。保留 dark_theme 模板中的 meta 標籤與 palette include 的相對順序，避免改變 cascade。

### 保留模板資料與棋盤互動

棋盤資料仍由模板渲染至 data 屬性，腳本在原先執行時機載入並在找不到棋盤時退出。避免將 Django 模板語法移進靜態檔；不引入前端建置工具。

## Implementation Contract

範圍包括對局頁樣式與腳本、房間和群組共用深色樣式及引用。棋盤選取、方向鍵、翻轉、玩家標籤及無 JavaScript 提示維持原行為；棋盤錯誤時顯示錯誤且腳本安全退出。靜態檔須由 Django staticfiles 找到，模板動態資料與 CSS 的先後順序不變。範圍不含其他 app 的共用 palette、功能或視覺重設。

執行 Django chess 測試與 staticfiles 查找，並在瀏覽器檢查房間、群組、有效棋盤與錯誤棋盤，確認樣式和上述互動，以及禁用 JavaScript 的提示。

## Risks / Trade-offs

- [CSS 載入順序改變導致外觀不同] → 保留原本相對順序並檢查頁面。
- [靜態資源找不到或腳本執行過早] → 使用 staticfiles 查找並檢查實際頁面互動。
