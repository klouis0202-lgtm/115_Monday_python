## 1. 建立對局與玩家回合

- [x] 1.1 在 GameForm 開放「與電腦對弈」，沿用我方顏色定義電腦回合。加入並保存「初級／中級／最高」，預設初級。用 Django 表單、請求和資料庫測試驗證執白執黑、各檔保存、初級預設、無效值被拒及 both 不顯示或保存棋力（Game mode selection、Player selects Stockfish strength）。
- [x] 1.2 在 game_move 和 game_claim_draw 驗證人機對局的玩家回合，並共用兩種落子的棋譜、局面和終局保存邏輯。用請求測試驗證電腦回合拒絕代走和和棋申請，並以連續白黑落子驗證控制雙方（Player controls the selected side、Legal moves for both sides）。 [after: 1.1]

## 2. 電腦落子與分析模式

- [x] 2.1 為引擎管理器提供受租約約束的落子搜尋，依對局設定 Stockfish 棋力，將初級、中級、最高對應到 Skill Level 的最低值、向下取整的中點、最高值，停用 UCI_LimitStrength 並沿用既有搜尋時間。用替代引擎驗證三檔選項、原樣回傳正式走法，以及選項無法套用、租約失效、逾時或引擎停止時回報失敗（Stockfish plays the opposing side）。
- [x] 2.2 由後端驗證並保存電腦走法。接上 computer_move 路由，驗證擁有者、租約、回合與局面，使用對局保存的棋力，並在搜尋後以條件式寫入防止重複落子。用 Django 請求測試驗證 engine 回傳的 e2e4 原樣保存、電腦落子更新終局、非擁有者或無效租約被拒絕、搜尋失敗保留已存棋譜、重新開啟和重試仍使用原棋力，以及過期結果不會覆寫（Stockfish plays the opposing side、Computer turns can be retried safely）。 [after: 1.2, 2.1]
- [x] 2.3 將最佳走法分析端點限制在 both。用 Django 請求測試驗證 computer 模式，即使持有有效租約，仍無法取得分析，而 both 的現有分析與錯誤回應照常（Analysis availability and authorization）。 [after: 2.2]

## 3. 對局頁與整體驗證

- [x] 3.1 更新對局頁，讓人機模式從保存局面恢復回合，顯示電腦思考與重試，並停用電腦回合的落子和和棋申請。在瀏覽器確認執黑等電腦先走、執白先手後電腦回應、電腦回合重開頁面、引擎失敗後重試、玩家將殺時不請求電腦走，以及人機模式不顯示分析（Analyze the current position、Player controls the selected side、Computer turns can be retried safely）。 [after: 2.3]
- [x] 3.2 驗證 Django 棋局與引擎測試通過，使用實際 Stockfish 以初級執白、中級執黑各走一輪，確認最高檔可完成一個電腦回合。依既有部署流程更新並驗證已收集的對局腳本可載入。 [after: 3.1]

原 2.1 的固定最高棋力做法由新版 2.1 取代。最高仍是玩家可選的檔位。
