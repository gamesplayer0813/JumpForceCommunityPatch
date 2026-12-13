// Each case describes a hypothesis or a control, never an observed result.
// Keep IDs stable so saved logs remain readable.
const cases = [
  {
    id: "GBC-01", type: "locked",
    title: ["Super into switch", "技能接换人"],
    setup: [
      "Block a multi-hit super. Switch attackers and time a charged break to land during an earlier hit’s guard stun. Repeat the same sequence with a defender input to check the lock.",
      "防住多段技能，进攻方换人，让蓄力破防在前一击的防御硬直内命中。按同样时序重测，加入防守输入，验证能否行动。"
    ]
  },
  {
    id: "GBC-02", type: "locked",
    title: ["Assist overlap", "援护压制"],
    setup: [
      "Keep the point character active. Land a charged break while the defender is still locked by a blocked assist. Record the assist and the last blocked hit.",
      "不换人。在对手防住援护、仍处于防御硬直时让蓄力破防命中。记下援护角色和最后一次被防住的攻击。"
    ]
  },
  {
    id: "GBC-03", type: "locked",
    title: ["Same attacker", "单角色压制"],
    setup: [
      "Try a single character’s lingering projectile or string into a guard break. A visible gap makes this a different case. Mark uncertain timing as unclear.",
      "用单角色的持续飞行道具或连续攻击接破防。若中间能行动，另做对照。无法确认时序时记为存疑。"
    ]
  },
  {
    id: "GBC-04", type: "locked",
    title: ["Last locked frame", "硬直最后一帧"],
    setup: [
      "Repeat one confirmed route, shifting the impact to the last frame on which the prior block still prevents action. Compare with GBC-05 using the same spacing.",
      "选已确认的连段，把命中推迟到前一次防御仍锁定行动的最后一帧。保持距离不变，与 GBC-05 对照。"
    ]
  },
  {
    id: "GBC-05", type: "break",
    title: ["First actionable frame", "恢复行动第一帧"],
    setup: [
      "From GBC-04, delay impact to the first actionable frame. Keep guarding for the scored trial. In a separate trial, confirm an action is available at that timing.",
      "接 GBC-04，把命中推迟到恢复行动的第一帧。计分时继续按防御，另做一次行动输入对照，确认该时刻已能行动。"
    ]
  },
  {
    id: "GBC-06", type: "break",
    title: ["Ordinary charged break", "正常蓄力破防"],
    setup: [
      "Hold guard from neutral with no preceding attack, assist or switch. Land a known guard-breaking charged hit in range. Repeat from the opposite side.",
      "双方从自由状态开始，防守方按住防御。无前置攻击、援护或换人，在有效距离命中已知可破防的蓄力攻击，再换边复测。"
    ]
  },
  {
    id: "GBC-07", type: "locked",
    title: ["Overlapping hits", "多段硬直重叠"],
    setup: [
      "Time a break after the first source of guard stun ends but while a second blocked hit still locks the defender. Record which hit supplies the remaining stun.",
      "让第一段防御硬直结束，但第二段被防住的攻击仍锁定行动。在这个时间点命中破防，记录剩余硬直来自哪一击。"
    ]
  },
  {
    id: "AST-01", type: "hit",
    title: ["Point-blank, centered", "贴身正面"],
    setup: [
      "Use Black Meteorite at minimum separation on flat ground. Face a stationary, vulnerable opponent at center stage. Record a pass-through separately from a failure to turn.",
      "场地中央平地，正面对准静止、可受击的对手，贴身释放 Black Meteorite。分别记录穿身、未转向或其他打空表现。"
    ]
  },
  {
    id: "AST-02", type: "hit",
    title: ["Point-blank, off-axis", "贴身偏轴"],
    setup: [
      "Start from AST-01 and introduce a small lateral offset while maintaining lock-on. Let the target stop moving. Test left and right in separate logs.",
      "以 AST-01 为起点，维持锁定，让目标稍微偏左或偏右并站定。左右方向分别建档，其他条件不变。"
    ]
  },
  {
    id: "AST-03", type: "hit",
    title: ["Target against a wall", "目标背靠墙"],
    setup: [
      "Place the target flat against a wall with Asta facing it squarely. Recreate the same distance away from the wall. Note a short stop or a missing cinematic trigger.",
      "目标背靠直墙，阿斯塔正面释放。移回场中以相同间距对照。记录是否提前停下，或接触后没有触发演出。"
    ]
  },
  {
    id: "AST-04", type: "hit",
    title: ["Angled wall approach", "墙边斜向接近"],
    setup: [
      "Repeat AST-03 at a shallow angle along the wall. Mirror the approach in a separate log. Note wall sliding, wrong facing or an overshoot.",
      "沿墙斜向重复 AST-03，再单独记录镜像方向。留意沿墙滑动、朝向错误和冲过头。"
    ]
  },
  {
    id: "AST-05", type: "hit",
    title: ["Target above Asta", "目标高于阿斯塔"],
    setup: [
      "Use a repeatable slope or a fixed launch route. Activate at the same frame with the target just above Asta and still vulnerable. Note the height and any recovery.",
      "利用可重复的坡度或固定浮空连段，让目标略高于阿斯塔且仍可受击。在相同帧起手，记录高度和受身情况。"
    ]
  },
  {
    id: "AST-06", type: "hit",
    title: ["Target below Asta", "目标低于阿斯塔"],
    setup: [
      "Reverse the height difference using legal terrain or a reproducible landing setup. Keep horizontal spacing fixed. Leave untested if the move cannot start there.",
      "利用地形或可重复的落地时机反转高低差，保持水平距离相同。该位置不能合法起手时保留未测状态。"
    ]
  },
  {
    id: "AST-07", type: "hit",
    title: ["Flat-ground control", "平地命中对照"],
    setup: [
      "Find a reliable mid-range hit on a stationary opponent on flat ground. Repeat at the same mark, with the same facing and no guard or recovery.",
      "在平地中距离找一个能稳定命中静止目标的位置。保持站位与朝向，排除格挡和受身后复测。"
    ]
  },
  {
    id: "AST-08", type: "miss",
    title: ["Beyond normal range", "射程外对照"],
    setup: [
      "Find a point just beyond consistent reach in the reference build, then retest the same spacing. Record the stage landmark.",
      "在参考版本中确定刚好超出稳定射程的位置，记下场景参照物。候选版本用相同距离复测。"
    ]
  },
  {
    id: "AST-09", type: "miss",
    title: ["Successful evasion", "有效闪避对照"],
    setup: [
      "Repeat a dodge that reliably avoids the ultimate in the reference build. Use the same side and timing. Count a confirmed hit only if damage or the sequence starts.",
      "选择参考版本中能稳定避开大招的闪避时机。保持方向与时序一致，出现伤害或触发命中演出才算命中。"
    ]
  }
];

if (typeof module !== "undefined") module.exports = cases;
