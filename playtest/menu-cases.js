// Separate session from combat trials. Future native tests stay blank until supported.
const menuCases = [
  {
    "id": "NAV-01",
    "type": "navGoal",
    "title": {
      "en": "Startup without walking",
      "zh-CN": "启动免跑大厅",
      "zh-TW": "啟動免跑大廳",
      "ja": "歩かずに起動"
    },
    "setup": {
      "en": "Choose Home with an avatar past the prologue. After the stock prompts, keep the stick neutral. Record when the first menu appears and whether a walk was required.",
      "zh-CN": "选择游戏内菜单和已过序章的角色。原版提示结束后不碰摇杆，记录首次出现菜单的时间和是否需要移动。",
      "zh-TW": "選擇遊戲內選單與已通過序章的角色。原版提示結束後不碰搖桿，記錄選單出現時間及是否需要移動。",
      "ja": "序章を終えたアバターでゲーム内メニューを選びます。通常の案内後は移動せず、最初のメニューが出るまでの時間と移動の要否を記録します。"
    }
  },
  {
    "id": "NAV-02",
    "type": "navGoal",
    "title": {
      "en": "Training and return",
      "zh-CN": "训练与返回",
      "zh-TW": "訓練與返回",
      "ja": "トレーニングから復帰"
    },
    "setup": {
      "en": "Select Offline. Enter training, return and repeat. Check that both exits restore controls and the menu without another walk.",
      "zh-CN": "选择离线对战，进入训练再退出，连续两次。检查两次退出后是否都恢复输入并回到菜单，无需走动。",
      "zh-TW": "選擇離線對戰，進入訓練再退出兩次。檢查每次退出後能否恢復控制並回到選單，不用走動。",
      "ja": "オフライン対戦からトレーニングに入り、終了します。2 回繰り返し、歩かずに操作とメニューが戻るか確認します。"
    }
  },
  {
    "id": "NAV-03",
    "type": "navGoal",
    "title": {
      "en": "Back and cancel",
      "zh-CN": "逐级返回和取消",
      "zh-TW": "逐層返回與取消",
      "ja": "戻る操作"
    },
    "setup": {
      "en": "Open the last More page, then Avatar. Cancel one level at a time. Cancel on Home and check that the original offline desk can reopen the shortcuts.",
      "zh-CN": "连续选更多直至最后一页，进入角色与设置。逐级取消，到首页再取消，检查能否在原版第一个离线柜台重开菜单。",
      "zh-TW": "選擇更多至末頁，進入角色與設定。逐層取消，在首頁再取消，檢查原版第一個離線櫃檯能否重開選單。",
      "ja": "次へで最後のページに進み、アバターと設定を選びます。1 階層ずつ戻ってホームでキャンセルし、最初のオフライン受付で再表示できるか確認します。"
    }
  },
  {
    "id": "NAV-04",
    "type": "navGoal",
    "title": {
      "en": "Story takeover",
      "zh-CN": "剧情接管",
      "zh-TW": "劇情接管",
      "ja": "イベントの優先"
    },
    "setup": {
      "en": "Use a pre-existing story trigger. Confirm no dialog interrupts it or replays the old choice. Menus should return after control is released.",
      "zh-CN": "使用已有进度中待触发的剧情。检查菜单不打断演出，不重复上一次选择，剧情交还控制后自动重开。",
      "zh-TW": "利用現有進度的劇情觸發點。選單不應打斷演出或重複上次選擇，交還控制後應自動重開。",
      "ja": "進行中のイベントを使用します。途中で選択肢が割り込まず、前の選択が再実行されず、操作可能になってメニューが戻るか確認します。"
    }
  },
  {
    "id": "NAV-05",
    "type": "navGoal",
    "title": {
      "en": "Main mission marker",
      "zh-CN": "主线任务标记",
      "zh-TW": "主線任務標記",
      "ja": "メイン目標"
    },
    "setup": {
      "en": "With a main objective at a mission desk, select Continue story. Expect the mission list. Try a scene objective separately and confirm control passes to that scene.",
      "zh-CN": "主线指向任务柜台时选继续剧情，应直接到任务列表。再用必须进场景的目标单独测试，检查能否交还场景控制。",
      "zh-TW": "主線指向任務櫃檯時選繼續劇情，應直接開啟任務清單。另測必須進入場景的目標，確認能否交還控制。",
      "ja": "ミッション受付がメイン目標なら物語から一覧を開きます。別の場面で必須イベントに操作が戻るか確認します。"
    }
  },
  {
    "id": "NAV-06",
    "type": "navGoal",
    "title": {
      "en": "Missions and results",
      "zh-CN": "任务结算",
      "zh-TW": "任務結算",
      "ja": "任務の結果"
    },
    "setup": {
      "en": "Complete a repeatable offline mission. Check the original results and expected rewards, then open another mission. Note any repeated or skipped scene.",
      "zh-CN": "完成一个可重复的离线任务，核对原版结算和正常奖励，再打开一次任务列表。记录重复或跳过的场景。",
      "zh-TW": "完成可重複的離線任務，核對原版結算和正常獎勵，再開一次任務清單。記錄重複或跳過的場景。",
      "ja": "繰り返せるオフライン任務を終え、元の結果と報酬を確認し、もう一度受付を開きます。場面の重複や欠落も記録します。"
    }
  },
  {
    "id": "NAV-07",
    "type": "navGoal",
    "title": {
      "en": "Shop and upgrades",
      "zh-CN": "商店与强化",
      "zh-TW": "商店與強化",
      "ja": "ショップと強化"
    },
    "setup": {
      "en": "Open Shop, Upgrades and J-Skill viewer in turn. Cancel each without spending. Verify unchanged currency, items and menu controls.",
      "zh-CN": "依次打开商店、强化和 J 技能鉴赏，每次都取消且不消费。确认货币和物品数量不变，菜单仍可操作。",
      "zh-TW": "依序開啟商店、強化和 J 技能鑑賞。每次都取消且不消費。確認貨幣與物品不變，選單仍可操作。",
      "ja": "ショップ、強化、J スキル鑑賞を順に開き、決定せずに戻ります。所持金とアイテムが変わらず、メニューを操作できるか確認します。"
    }
  },
  {
    "id": "NAV-08",
    "type": "navGoal",
    "title": {
      "en": "Offline sign-in failure",
      "zh-CN": "离线状态的登录失败",
      "zh-TW": "離線狀態的登入失敗",
      "ja": "オフライン時のログイン失敗"
    },
    "setup": {
      "en": "Remain offline. Select Online battle and cancel or let the original login fail. Require a safe return with no matchmaking. Never join a match with this build.",
      "zh-CN": "保持离线。选在线对战，取消或等待原版登录失败。应安全返回且不进入匹配。不要使用实验包参加对局。",
      "zh-TW": "維持離線。選線上對戰，取消或等待原版登入失敗。應安全返回且不進入配對。請勿用實驗版參加對戰。",
      "ja": "オフラインのままオンライン対戦を選び、取り消すかログイン失敗を待ちます。対戦検索に入らず戻れるか確認します。このビルドでは対戦に参加しません。"
    }
  },
  {
    "id": "NAV-09",
    "type": "navGoal",
    "title": {
      "en": "Text and audio",
      "zh-CN": "文字与配音",
      "zh-TW": "文字與語音",
      "ja": "表示と音声"
    },
    "setup": {
      "en": "Run once per supported game language. Check every page for blanks and clipped labels. Keep the same voice setting and compare audio.",
      "zh-CN": "每种支持的游戏语言各测一次。逐页检查空白和文字截断。保持配音设置不变并对比音频。",
      "zh-TW": "每種支援的遊戲語言各測一次。逐頁檢查空白與文字截斷。保持語音設定不變並比對音訊。",
      "ja": "対応言語ごとに各ページの空欄や文字切れを確認し、同じ音声設定で音を比較します。"
    }
  },
  {
    "id": "NAV-10",
    "type": "navGoal",
    "title": {
      "en": "Rollback",
      "zh-CN": "移除与还原",
      "zh-TW": "移除與還原",
      "ja": "復元"
    },
    "setup": {
      "en": "After exiting, remove the menu and compare with the pre-install snapshot. Confirm the original start and local profile library remain available.",
      "zh-CN": "退出游戏后移除菜单包，对照安装前快照。确认原版启动流程正常，本机预设库仍可用。",
      "zh-TW": "退出後移除選單包，比對安裝前快照。確認原版啟動流程正常，本機預設庫仍可用。",
      "ja": "終了後にメニューを削除し、導入前のスナップショットと比較します。元の起動手順と手元の記録が使えるか確認します。"
    }
  },
  {
    "id": "CAC-01",
    "type": "localGoal",
    "title": {
      "en": "Local slots",
      "zh-CN": "本机角色槽",
      "zh-TW": "本機角色欄位",
      "ja": "ローカルの登録枠"
    },
    "setup": {
      "en": "In the launcher use two different local profiles. Select a moveset and look for each. Switch back and reopen the launcher. Verify the two selections belong to the correct slot.",
      "zh-CN": "在启动器为两个本机角色分别选择配招和外观。切回原角色并重开启动器，核对两组选项均归属正确槽位。",
      "zh-TW": "在啟動程式為兩位本機角色各選配招和外觀。切回原角色並重開，核對兩組選擇均屬於正確欄位。",
      "ja": "ランチャーで 2 つのプロフィールにそれぞれ技と外見を登録します。切り替えて再起動し、両方の設定が正しい枠に残るか確認します。"
    }
  },
  {
    "id": "CAC-02",
    "type": "localGoal",
    "title": {
      "en": "Independent presets",
      "zh-CN": "配招和外观独立切换",
      "zh-TW": "配招與外觀獨立切換",
      "ja": "技と外見を個別に変更"
    },
    "setup": {
      "en": "Save a second moveset for the same local avatar. Switch its look and undo once. Verify the selected moveset stays fixed and a conflicting outfit is rejected.",
      "zh-CN": "为同一本机角色另存第二套配招。切换外观并撤销一次，检查配招不变，冲突衣装会被拒绝。",
      "zh-TW": "為同一本機角色另存第二套配招。切換外觀並復原一次，檢查配招不變，衝突衣裝會被拒絕。",
      "ja": "同じ記録に技セットを別名で保存します。外見を変えて 1 回元に戻し、技が変わらず、競合する衣装が拒否されるか確認します。"
    }
  },
  {
    "id": "CAC-03",
    "type": "liveGoal",
    "title": {
      "en": "Live avatar switch",
      "zh-CN": "游戏内换角",
      "zh-TW": "遊戲內換角",
      "ja": "ゲーム内での切り替え"
    },
    "setup": {
      "en": "Future test. Switch between two existing game avatars and back without visiting the title. Verify the in-game name, appearance, abilities, progress and slot after restart.",
      "zh-CN": "未来验收。两个已有游戏角色往返切换，途中不回标题。重启后检查游戏角色名、外观、技能、进度和槽位。",
      "zh-TW": "未來驗收。兩位既有遊戲角色來回切換，途中不回標題。重開後確認遊戲角色名、外觀、技能、進度和欄位。",
      "ja": "今後の検証です。タイトルに戻らず既存の 2 人を切り替え、再起動後も名前、外見、技、進行、スロットが正しいか確認します。"
    }
  },
  {
    "id": "CAC-04",
    "type": "liveGoal",
    "title": {
      "en": "Live capture and apply",
      "zh-CN": "游戏内保存与套用",
      "zh-TW": "遊戲內儲存與套用",
      "ja": "ゲーム内で保存して適用"
    },
    "setup": {
      "en": "Future test. Capture two owned loadouts on one active avatar. Apply each independently, then reopen the game. Check that items, currency, story and other slots stayed intact.",
      "zh-CN": "未来验收。同一游戏角色保存两套已拥有的配招和外观，分别套用后重开游戏。检查道具、货币、剧情和其他槽位未改变。",
      "zh-TW": "未來驗收。同一遊戲角色儲存兩套已擁有的配招和外觀，分別套用後重開遊戲。檢查道具、貨幣、劇情和其他欄位未改變。",
      "ja": "今後の検証です。使用中の 1 人に所持品だけで 2 組を保存し、個別に適用してゲームを再起動します。所持品、所持金、進行、別のスロットが変わっていないか確認します。"
    }
  }
];

if (typeof module !== "undefined") module.exports = menuCases;
