// IDs are shared across all languages and saved sessions.
const cases = [
  {
    "id": "GBC-01",
    "type": "locked",
    "title": {
      "en": "Super into switch",
      "zh-CN": "技能接换人",
      "zh-TW": "技能後換人",
      "ja": "必殺技からの交代"
    },
    "setup": {
      "en": "Block a multi-hit super. Switch attackers and time a charged break to land during an earlier hit’s guard stun. Repeat the same sequence with a defender input to check the lock.",
      "zh-CN": "防住多段技能，进攻方换人，让蓄力破防在前一击的防御硬直内命中。按同样时序重测，加入防守输入，验证能否行动。",
      "zh-TW": "防住多段技能，進攻方換人，讓蓄力破防在前一擊造成的防禦硬直中命中。以相同時機再試一次，讓防守方嘗試行動，確認是否仍被限制。",
      "ja": "多段の必殺技をガードさせ、攻撃側が交代します。直前の攻撃によるガード硬直中にため攻撃を当てます。同じ手順で防御側が行動できるかも確かめます。"
    }
  },
  {
    "id": "GBC-02",
    "type": "locked",
    "title": {
      "en": "Assist overlap",
      "zh-CN": "援护压制",
      "zh-TW": "支援攻擊壓制",
      "ja": "サポート攻撃との重なり"
    },
    "setup": {
      "en": "Keep the point character active. Land a charged break while the defender is still locked by a blocked assist. Record the assist and the last blocked hit.",
      "zh-CN": "不换人。在对手防住援护、仍处于防御硬直时让蓄力破防命中。记下援护角色和最后一次被防住的攻击。",
      "zh-TW": "不換人。讓蓄力破防在對手防住支援攻擊、仍處於防禦硬直時命中。記下支援角色和最後一次防住的攻擊。",
      "ja": "交代せずにサポートを呼びます。相手がサポート攻撃をガードし、まだ硬直している間にため攻撃を当てます。サポート役と最後にガードした攻撃を記録します。"
    }
  },
  {
    "id": "GBC-03",
    "type": "locked",
    "title": {
      "en": "Same attacker",
      "zh-CN": "单角色压制",
      "zh-TW": "單一角色壓制",
      "ja": "同じキャラでの連係"
    },
    "setup": {
      "en": "Try a single character’s lingering projectile or string into a guard break. A visible gap makes this a different case. Mark uncertain timing as unclear.",
      "zh-CN": "用单角色的持续飞行道具或连续攻击接破防。若中间能行动，另做对照。无法确认时序时记为存疑。",
      "zh-TW": "用同一角色的持續型飛行道具或連續攻擊接破防。若中途能行動，另做對照。無法判斷時機時記為存疑。",
      "ja": "持続の長い飛び道具や連係から、同じキャラでガードブレイクを狙います。途中で動ける場合は別の対照例とし、タイミングが不明なら「不明」にします。"
    }
  },
  {
    "id": "GBC-04",
    "type": "locked",
    "title": {
      "en": "Last locked frame",
      "zh-CN": "硬直最后一帧",
      "zh-TW": "硬直最後一幀",
      "ja": "硬直の最終フレーム"
    },
    "setup": {
      "en": "Repeat one confirmed route, shifting the impact to the last frame on which the prior block still prevents action. Compare with GBC-05 using the same spacing.",
      "zh-CN": "选已确认的连段，把命中推迟到前一次防御仍锁定行动的最后一帧。保持距离不变，与 GBC-05 对照。",
      "zh-TW": "選擇已確認的連段，把命中延到前一次防禦仍限制行動的最後一幀。保持距離不變，與 GBC-05 比較。",
      "ja": "再現できた連係を使い、直前のガードで動けない最後のフレームに攻撃を当てます。同じ間合いで GBC-05 と比較します。"
    }
  },
  {
    "id": "GBC-05",
    "type": "break",
    "title": {
      "en": "First actionable frame",
      "zh-CN": "恢复行动第一帧",
      "zh-TW": "恢復行動第一幀",
      "ja": "行動可能な最初のフレーム"
    },
    "setup": {
      "en": "From GBC-04, delay impact to the first actionable frame. Keep guarding for the scored trial. In a separate trial, confirm an action is available at that timing.",
      "zh-CN": "接 GBC-04，把命中推迟到恢复行动的第一帧。计分时继续按防御，另做一次行动输入对照，确认该时刻已能行动。",
      "zh-TW": "從 GBC-04 開始，把命中延到能行動的第一幀。計分時繼續按住防禦，另試一次行動輸入以確認該時刻能行動。",
      "ja": "GBC-04 から攻撃を遅らせ、動ける最初のフレームに当てます。計測時はガードを続け、別の試行で同じ瞬間に行動できるか確認します。"
    }
  },
  {
    "id": "GBC-06",
    "type": "break",
    "title": {
      "en": "Ordinary charged break",
      "zh-CN": "正常蓄力破防",
      "zh-TW": "一般蓄力破防",
      "ja": "通常のため攻撃"
    },
    "setup": {
      "en": "Hold guard from neutral with no preceding attack, assist or switch. Land a known guard-breaking charged hit in range. Repeat from the opposite side.",
      "zh-CN": "双方从自由状态开始，防守方按住防御。无前置攻击、援护或换人，在有效距离命中已知可破防的蓄力攻击，再换边复测。",
      "zh-TW": "雙方從自由狀態開始，防守方按住防禦。不要先出招、呼叫支援或換人，在有效距離內命中已知能破防的蓄力攻擊，再換邊重測。",
      "ja": "何もしていない状態からガードを続けます。先行攻撃、サポート、交代なしで、通常ならガードを崩せるため攻撃を間合い内で当てます。左右を入れ替えて再試行します。"
    }
  },
  {
    "id": "GBC-07",
    "type": "locked",
    "title": {
      "en": "Overlapping hits",
      "zh-CN": "多段硬直重叠",
      "zh-TW": "多段硬直重疊",
      "ja": "複数の硬直が重なる場合"
    },
    "setup": {
      "en": "Time a break after the first source of guard stun ends but while a second blocked hit still locks the defender. Record which hit supplies the remaining stun.",
      "zh-CN": "让第一段防御硬直结束，但第二段被防住的攻击仍锁定行动。在这个时间点命中破防，记录剩余硬直来自哪一击。",
      "zh-TW": "讓第一段防禦硬直結束，但第二段被防住的攻擊仍限制行動。在這個時間點命中破防，記下造成剩餘硬直的攻擊。",
      "ja": "最初のガード硬直が切れ、2 発目による硬直だけが残る瞬間にため攻撃を当てます。どの攻撃の硬直が残っていたかを記録します。"
    }
  },
  {
    "id": "GBC-08",
    "type": "recovery",
    "title": {
      "en": "Control after a protected hit",
      "zh-CN": "防住后恢复操作",
      "zh-TW": "防住後恢復操作",
      "ja": "ガード維持後の操作復帰"
    },
    "setup": {
      "en": "Use two local players. Start with Goku, Piccolo or Gaara. Compare an ordinary blocked ground smash below MAX with a MAX blocked during prior guard stun. Stop attacking. Test a step, a fresh guard or a normal attack separately. Allow for hitstop and new block stun. If guard broke or timing was uncertain, mark unclear.",
      "zh-CN": "用本地双人对战。建议从悟空、比克或我爱罗开始。对照普通格挡地面非满蓄力和硬直中防住满蓄力。进攻方停手。分别测试侧步、重新防御和普通攻击，考虑打击停顿和新一击造成的硬直。已破防或时机不明时记为存疑。",
      "zh-TW": "使用本機雙人對戰。建議從悟空、比克或我愛羅開始。比較一般格擋地面未蓄滿力的猛擊和硬直中防住滿蓄力。進攻方停手。分別測試側步、重新防禦和普通攻擊，考慮打擊停頓及新一擊造成的硬直。已破防或時機不明時列為存疑。",
      "ja": "ローカル対人戦で悟空、ピッコロ、我愛羅のいずれかを使います。地上で最大未満のスマッシュを通常ガードした場合と、硬直中に最大溜めを防いだ場合を比べます。攻撃を止め、ステップ、再ガード、通常攻撃を別々に試します。ヒットストップと新たな硬直も考慮し、崩れた場合やタイミングが曖昧な場合は不明とします。"
    }
  },
  {
    "id": "GBC-09",
    "type": "break",
    "title": {
      "en": "Normal jumping smash",
      "zh-CN": "正常跳跃蓄力破防",
      "zh-TW": "正常跳躍蓄力破防",
      "ja": "通常のジャンプスマッシュ"
    },
    "setup": {
      "en": "Start from neutral with the defender guarding. Confirm a charged jumping smash that normally breaks guard with no prior contact. Repeat from the same jump height and distance. Compare guard loss, recovery and resource changes. A miss or unproven charge is unclear.",
      "zh-CN": "从自由状态持续防御。先在没有前置攻击时确认能正常破防的跳跃蓄力攻击，再保持起跳高度和距离复测。比较实际破防、恢复和资源变化。打空或无法确认蓄力时记为存疑。",
      "zh-TW": "從自由狀態持續防禦。先在沒有先前攻擊時確認能正常破防的跳躍蓄力攻擊，再保持起跳高度與距離重測。比較實際破防、恢復與資源變化。落空或無法確認蓄力時列為存疑。",
      "ja": "直前の攻撃がない状態でガードを続けます。まず通常ならガードを崩せるジャンプスマッシュを確認し、同じ高さと間合いで再試行します。ガードの崩れ、復帰、ゲージの変化を比較します。空振りやためが不明確な場合は不明にします。"
    }
  },
  {
    "id": "AST-01",
    "type": "hit",
    "title": {
      "en": "Point-blank, centered",
      "zh-CN": "贴身正面",
      "zh-TW": "正面貼身",
      "ja": "正面で密着"
    },
    "setup": {
      "en": "Use Black Meteorite at minimum separation on flat ground. Face a stationary, vulnerable opponent at center stage. Record a pass-through separately from a failure to turn.",
      "zh-CN": "场地中央平地，正面对准静止、可受击的对手，贴身释放 Black Meteorite。分别记录穿身、未转向或其他打空表现。",
      "zh-TW": "在場地中央的平地上，正對靜止且可受擊的對手，貼身施放 Black Meteorite。分開記錄穿過對手、未轉向及其他落空情形。",
      "ja": "平らなステージ中央で静止し、無敵状態にない相手に正面から密着してブラックメテオライトを出します。すり抜け、振り向きの失敗、その他の空振りを区別します。"
    }
  },
  {
    "id": "AST-02",
    "type": "hit",
    "title": {
      "en": "Point-blank, off-axis",
      "zh-CN": "贴身偏轴",
      "zh-TW": "貼身偏軸",
      "ja": "密着時の軸ずれ"
    },
    "setup": {
      "en": "Start from AST-01 and introduce a small lateral offset while maintaining lock-on. Let the target stop moving. Test left and right in separate logs.",
      "zh-CN": "以 AST-01 为起点，维持锁定，让目标稍微偏左或偏右并站定。左右方向分别建档，其他条件不变。",
      "zh-TW": "從 AST-01 的位置開始，維持鎖定，讓目標稍微偏左或偏右後站定。左右方向分開記錄，其餘條件不變。",
      "ja": "AST-01 の状態からロックオンしたまま相手を左右に少しずらし、静止させます。ほかの条件をそろえ、左右別々に記録します。"
    }
  },
  {
    "id": "AST-03",
    "type": "hit",
    "title": {
      "en": "Target against a wall",
      "zh-CN": "目标背靠墙",
      "zh-TW": "目標背靠牆",
      "ja": "相手が壁を背負った状態"
    },
    "setup": {
      "en": "Place the target flat against a wall with Asta facing it squarely. Recreate the same distance away from the wall. Note a short stop or a missing cinematic trigger.",
      "zh-CN": "目标背靠直墙，阿斯塔正面释放。移回场中以相同间距对照。记录是否提前停下，或接触后没有触发演出。",
      "zh-TW": "讓目標背靠直牆，亞斯塔正面施放。回到場地中央以相同間距對照，記錄是否提前停下或接觸後沒有觸發演出。",
      "ja": "相手の背を壁につけ、アスタを正面に立たせます。壁から離れた場所でも同じ間合いで試し、手前で止まるか、接触しても演出が始まらないかを確認します。"
    }
  },
  {
    "id": "AST-04",
    "type": "hit",
    "title": {
      "en": "Angled wall approach",
      "zh-CN": "墙边斜向接近",
      "zh-TW": "牆邊斜向接近",
      "ja": "壁際で斜めから接近"
    },
    "setup": {
      "en": "Repeat AST-03 at a shallow angle along the wall. Mirror the approach in a separate log. Note wall sliding, wrong facing or an overshoot.",
      "zh-CN": "沿墙斜向重复 AST-03，再单独记录镜像方向。留意沿墙滑动、朝向错误和冲过头。",
      "zh-TW": "沿牆斜向重複 AST-03，再另外記錄左右相反的情形。留意是否沿牆滑動、朝向錯誤或衝過頭。",
      "ja": "AST-03 を壁に沿った浅い角度で試します。逆方向の結果も別に記録し、壁に沿った滑り、向きのずれ、通り過ぎを確認します。"
    }
  },
  {
    "id": "AST-05",
    "type": "hit",
    "title": {
      "en": "Target above Asta",
      "zh-CN": "目标高于阿斯塔",
      "zh-TW": "目標高於亞斯塔",
      "ja": "相手がアスタより高い位置"
    },
    "setup": {
      "en": "Use a repeatable slope or a fixed launch route. Activate at the same frame with the target just above Asta and still vulnerable. Note the height and any recovery.",
      "zh-CN": "利用可重复的坡度或固定浮空连段，让目标略高于阿斯塔且仍可受击。在相同帧起手，记录高度和受身情况。",
      "zh-TW": "利用相同坡度或固定浮空連段，讓目標略高於亞斯塔且仍可受擊。在同一幀出招，記下高度與受身情況。",
      "ja": "同じ斜面か一定の打ち上げ連係を使い、相手が少し高い位置でまだ攻撃を受ける状態のとき、毎回同じフレームで発動します。高さと受け身の有無を記録します。"
    }
  },
  {
    "id": "AST-06",
    "type": "hit",
    "title": {
      "en": "Target below Asta",
      "zh-CN": "目标低于阿斯塔",
      "zh-TW": "目標低於亞斯塔",
      "ja": "相手がアスタより低い位置"
    },
    "setup": {
      "en": "Reverse the height difference using legal terrain or a reproducible landing setup. Keep horizontal spacing fixed. Leave untested if the move cannot start there.",
      "zh-CN": "利用地形或可重复的落地时机反转高低差，保持水平距离相同。该位置不能合法起手时保留未测状态。",
      "zh-TW": "利用地形或能重現的落地時機反轉高低差，保持水平距離相同。若該位置無法正常出招，保留未測狀態。",
      "ja": "通常の地形や再現できる着地のタイミングで高低差を逆にし、水平距離をそろえます。その位置で発動できない場合は未検証のままにします。"
    }
  },
  {
    "id": "AST-07",
    "type": "hit",
    "title": {
      "en": "Flat-ground control",
      "zh-CN": "平地命中对照",
      "zh-TW": "平地命中對照",
      "ja": "平地での命中確認"
    },
    "setup": {
      "en": "Find a reliable mid-range hit on a stationary opponent on flat ground. Repeat at the same mark, with the same facing and no guard or recovery.",
      "zh-CN": "在平地中距离找一个能稳定命中静止目标的位置。保持站位与朝向，排除格挡和受身后复测。",
      "zh-TW": "在平地中距離找一個能穩定命中靜止目標的位置。維持站位與朝向，排除格擋和受身後重測。",
      "ja": "平地で静止した相手に安定して当たる中距離の位置を探します。場所と向きを固定し、ガードや受け身なしで繰り返します。"
    }
  },
  {
    "id": "AST-08",
    "type": "miss",
    "title": {
      "en": "Beyond normal range",
      "zh-CN": "射程外对照",
      "zh-TW": "射程外對照",
      "ja": "射程外の確認"
    },
    "setup": {
      "en": "Find a point just beyond consistent reach in the reference build, then retest the same spacing. Record the stage landmark.",
      "zh-CN": "在参考版本中确定刚好超出稳定射程的位置，记下场景参照物。候选版本用相同距离复测。",
      "zh-TW": "在參考版找到剛好超出穩定射程的位置，記下場景參照物。候選版用相同距離重測。",
      "ja": "基準版で安定して届く距離をわずかに超えた位置を探します。ステージ上の目印を記録し、候補版でも同じ間合いで試します。"
    }
  },
  {
    "id": "AST-09",
    "type": "miss",
    "title": {
      "en": "Successful evasion",
      "zh-CN": "有效闪避对照",
      "zh-TW": "有效閃避對照",
      "ja": "回避が成功する条件"
    },
    "setup": {
      "en": "Repeat a dodge that reliably avoids the ultimate in the reference build. Use the same side and timing. Count a confirmed hit only if damage or the sequence starts.",
      "zh-CN": "选择参考版本中能稳定避开大招的闪避时机。保持方向与时序一致，出现伤害或触发命中演出才算命中。",
      "zh-TW": "選擇在參考版能穩定避開大招的閃避時機。保持方向和時機一致，造成傷害或觸發命中演出才算命中。",
      "ja": "基準版で覚醒技を確実に避けられる回避を、同じ方向とタイミングで再現します。ダメージが入るか命中演出が始まった場合だけヒットとします。"
    }
  }
];

if (typeof module !== "undefined") module.exports = cases;
