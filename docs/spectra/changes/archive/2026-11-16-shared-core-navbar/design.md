## Context

工作區頁面共用 chess/partials/workspace_header.html；allauth 佈局複製相似標頭，兩者使用 chess 的 dark_theme.css。首頁、登入與對局頁另有不同版型與目的地。既有 chess-static-assets 規格仍約束棋盤和靜態資源行為。

## Goals / Non-Goals

**Goals:** 把可共用的品牌、導覽結構及導覽樣式交由 core 擁有，讓房間與群組頁共享可擴充佈局，保留各頁既有外觀與連結。

**Non-Goals:** 不統一各頁導覽連結或重新設計畫面；不更改登入、登出、棋盤互動或 palette 的行為，不為註冊和登出頁新增原本沒有的導覽列。

## Decisions

### Core 擁有共用導覽

在 apps/core/templates/core/partials/ 提供品牌及適當的導覽模板，在 apps/core/static/core/css/ 提供從 chess 深色樣式抽出的導覽專屬規則。使用明確的模板區塊或 include 參數選擇頁面變體，避免把所有頁面硬套同一組連結；保留各頁原本 DOM 所需的類別與響應式規則，避免樣式外溢。頁面專屬樣式仍留原處。

### 基礎模板提供擴充區塊

在 core 提供基礎模板，至少提供標題、head 擴充、導覽、內容及 body 尾端擴充區塊；房間及群組頁遷移至共用工作區佈局。allauth 的 head_title、extra_head、body、content、extra_body 區塊及訊息顯示保持相容。首頁、登入與對局頁保留各自版面，透過合適的模板片段或區塊共用品牌／導覽，不必強行套入工作區佈局。

## Implementation Contract

範圍包括房間與群組、allauth 佈局、首頁、登入及對局頁中可共用的導覽與品牌；core 擁有共用模板和導覽 CSS。房間、群組連結與 aria-current、帳號佈局的匿名／登入連結、首頁錨點、登入返回首頁及對局返回所屬房間均保持原狀。工作區頁的標題、內容、主題與頁尾及 allauth 既有擴充區塊和訊息保持可用。保留靜態樣式的相對順序與既有棋盤功能，確保缺少 room 時不會在非對局頁求值其 URL。

以 Django 渲染測試覆蓋房間與群組的導覽及目前頁面、帳號兩種登入狀態、首頁與登入／對局返回目的地、allauth 區塊及工作區內容；執行 core、chess 和帳號相關測試及 findstatic，並在桌面與窄螢幕檢查各頁樣式。非導覽的頁面樣式、表單及應用邏輯不在範圍內。

## Risks / Trade-offs

- [抽取 CSS 影響樣式優先順序或其他頁面] → 保持載入順序與選擇器作用範圍，對照各頁。
- [共用模板誤用缺少的 room 或認證資料] → 使用頁面專屬區塊並測試匿名及具體對局頁。
- [模板繼承破壞 allauth 區塊] → 保留區塊名稱、巢狀關係與訊息，加入渲染測試。
