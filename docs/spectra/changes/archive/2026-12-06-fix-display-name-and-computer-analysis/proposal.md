## Problem

新帳號登入後，房間列表仍顯示「玩家 5」這類系統代稱，註冊者無法指定公開名稱。與電腦對弈時，棋盤旁缺少「控制雙方」模式已有的局面分析，兩種模式都需要在對局結束後自動顯示整局走勢折線圖。

## Root Cause

- 本機註冊表單移除了公開顯示名稱欄位，並在建立帳號時把系統代稱寫入使用者資料。
- 即時分析的頁面、前端流程與後端端點都將電腦對弈排除在外。
- 目前只有電腦對弈可在頁面內載入賽後回顧。兩種模式均缺少終局自動彈窗，控制雙方也尚未納入賽後分析。

## Proposed Solution

- 在本機註冊加入選填的公開顯示名稱，並提供帳號本人登入後修改公開名稱的入口。
- 兩種模式都在棋盤旁顯示即時最佳走法與白方視角評分。控制雙方每步更新，與電腦對弈則於玩家回合更新。
- 兩種模式的棋局剛結束或首次在目前分頁查看已結束的棋局時，都會自動開啟賽後回顧視窗，顯示分析進度、可重試的失敗狀態或已完成的折線圖，並提供關閉及重新開啟操作。

## Success Criteria

- 用「小棋」註冊並完成驗證後，登入可在房間列表看到「小棋」。已取得系統代稱的帳號可自行更正。未填公開名稱時仍顯示系統代稱，電子信箱與私密使用者名稱均保持私密。
- 控制雙方每次合法落子後，以及與電腦對弈每次輪到玩家時，側欄顯示當前棋局的建議與評分。電腦仍依設定棋力自動落子。
- 任一模式因玩家或電腦落下終局一步，或因玩家成功宣告和棋而結束後，會自動開啟回顧視窗。資料就緒時顯示涵蓋雙方實際落子的折線圖。關閉後可再次查看。

## Impact

- 修改規格
  - `email-first-local-accounts` — 本機帳號公開名稱的設定、顯示與更正。
  - `stockfish-position-analysis` — 兩種模式的即時局面分析。
  - `post-game-computer-review` — 兩種模式的終局回顧、自動彈窗與走勢評分視角。
- Affected code:
  - Modified: `config/celery.py`, `apps/accounts/signup.py`, `apps/accounts/forms.py`, `apps/accounts/views.py`, `apps/accounts/urls.py`, `apps/accounts/display_names.py`, `apps/chess/templates/chess/room_list.html`, `apps/chess/gameplay.py`, `apps/chess/views.py`, `apps/chess/review_views.py`, `apps/chess/review.py`, `apps/chess/tasks.py`, `README.md`, `apps/chess/templates/chess/game_detail.html`, `apps/chess/templates/chess/partials/game_review.html`, `apps/chess/static/chess/js/game_detail.js`, `apps/chess/static/chess/js/game_review.js`, `apps/chess/static/chess/css/game_review.css`
  - New: `templates/account/display_name.html`, `apps/chess/test_game_review.cjs`, `apps/core/test_celery_bootstrap.py`
  - Removed: 無
