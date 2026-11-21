// Kho chuỗi ngôn ngữ song ngữ Anh – Việt (`EN` / `VI`) và nhãn cấp độ lưới cho toàn bộ giao diện Griductive.
import type { LevelId, Locale, Trait } from "@/engine/types";

// Nhãn hiển thị theo cấp độ lưới gồm tên tiếng Anh, tiếng Việt, dạng rút gọn và huy hiệu số.
export const LEVEL_LABELS: Record<
  LevelId,
  { en: string; vi: string; short: string; badge: string }
> = {
  "3x3": { en: "3×3 Easy", vi: "3×3 Dễ", short: "3×3", badge: "1" },
  "3x4": { en: "3×4 Medium", vi: "3×4 Vừa", short: "3×4", badge: "2" },
  "4x4": { en: "4×4 Tricky", vi: "4×4 Khó", short: "4×4", badge: "3" },
  "5x5": { en: "5×5 Hard", vi: "5×5 Cực khó", short: "5×5", badge: "4" },
};

// Interface cấu trúc chuỗi văn bản giao diện đầy đủ cho một ngôn ngữ (`en` hoặc `vi`).
export interface Messages {
  // Dòng mô tả ngắn dưới tiêu đề trò chơi.
  subtitle: string;
  // Nhãn khu vực hiển thị cấp độ khó.
  levelLabel: string;
  // Nhãn hiển thị mã hạt giống bàn chơi.
  seedLabel: string;
  // Nhãn nút tạo màn chơi mới ngẫu nhiên.
  newGrid: string;
  // Thông báo trạng thái khi đang sinh lưới mới.
  generating: string;
  // Tiêu đề khung hướng dẫn tóm tắt bên trái.
  howToPlayHeading: string;
  // Câu tóm tắt quy tắc cốt lõi của trò chơi.
  howToPlaySummary: string;
  // Các gạch đầu dòng hướng dẫn nhanh thao tác cơ bản.
  bullets: {
    call: string;
    flip: string;
    prove: string;
    tools: string;
  };
  // Nhãn các nút hành động trên thanh công cụ dưới lưới.
  actions: {
    mark: string;
    hint: string;
    reveal: string;
    clear: string;
    shareScenario: string;
    copied: string;
  };
  // Nhãn các nút và chú thích trên thanh tiêu đề trên cùng.
  header: {
    easy: string;
    hard: string;
    pause: string;
    help: string;
    settings: string;
    stats: string;
    language: string;
  };
  // Nội dung hộp thoại xác nhận phán quyết cho một nghi phạm.
  verdictModal: {
    title: string;
    desc: string;
    innocent: string;
    criminal: string;
    cancel: string;
  };
  // Nội dung hộp thoại thông báo khi phán quyết bị bác bỏ hoặc chưa đủ cơ sở chứng minh.
  rejectionModal: {
    notPossibleTitle: string;
    notPossibleBody: (name: string, verdict: Trait, opposite: Trait) => string;
    wrongTitle: string;
    wrongBody: (name: string, verdict: Trait) => string;
    share: string;
    keepLooking: string;
  };
  // Nội dung hộp thoại tạm dừng trò chơi.
  pauseModal: {
    title: string;
    subtitle: (time: string) => string;
    resume: string;
  };
  // Nội dung hộp thoại hướng dẫn nhanh 3 bước cho người mới.
  tutorialModal: {
    title: string;
    subtitle: string;
    step1: string;
    step2: string;
    step3: string;
    skip: string;
    start: string;
  };
  // Nội dung bảng hướng dẫn chi tiết cách chơi, từ điển manh mối và quy tắc.
  howToModal: {
    title: string;
    replayTutorial: string;
    introBeforeCriminal: string;
    criminalWord: string;
    introBetween: string;
    innocentWord: string;
    introAfter: string;
    loopSectionLabel: string;
    howItWorksTitle: string;
    howItWorksBody: string;
    loopDiagramCaptionBefore: string;
    loopDiagramCaptionMid: string;
    loopDiagramCaptionAfter: string;
    loopBullets: {
      tap: string;
      spotlight: string;
      markHint: string;
    };
    cluesSectionLabel: string;
    readStatementsTitle: string;
    readStatementsBody: string;
    exampleCluePre: string;
    exampleClueAnchor: string;
    exampleClueMid: string;
    exampleClueSubject: string;
    exampleCluePost: string;
    colorLegend: Array<{ role: "amber" | "blue" | "violet"; label: string }>;
    glossarySectionLabel: string;
    wordingTitle: string;
    wordingLead: string;
    wordingGroups: Array<{
      heading: string;
      items: Array<{ term: string; desc: string }>;
    }>;
    rulesSectionLabel: string;
    rulesTitle: string;
    rulesDetailed: Array<{ title: string; desc: string }>;
    walkthroughSectionLabel: string;
    walkthroughTitle: string;
    walkthroughCaption: string;
    winSectionLabel: string;
    winTitle: string;
    winDesc: string;
    gotIt: string;
  };
  // Nội dung bảng cài đặt hiển thị, âm thanh, ngôn ngữ và thao tác ván chơi.
  settingsModal: {
    title: string;
    display: string;
    showTimer: string;
    showTimerDesc: string;
    darkTheme: string;
    darkThemeDesc: string;
    haptics: string;
    hapticsDesc: string;
    language: string;
    languageDesc: string;
    game: string;
    shareScenario: string;
    yourStats: string;
    startAgain: string;
    close: string;
  };
  // Nội dung bảng thống kê thành tích người chơi.
  statsModal: {
    title: string;
    solved: string;
    streak: string;
    noHintClears: string;
    bestTime: string;
    byLevel: string;
    noneYet: string;
    close: string;
  };
  // Nội dung hộp thoại chúc mừng hoàn thành bàn chơi.
  winModal: {
    title: string;
    subtitle: string;
    time: string;
    mistakes: string;
    hints: string;
    playAnother: string;
    nextLevel: string;
    close: string;
  };
  // Chuỗi trạng thái tiến độ và gợi ý thao tác trên thẻ.
  card: {
    solvedCount: (done: number, total: number) => string;
    dismissHint: string;
  };
}

// Bộ chuỗi ngôn ngữ tiếng Anh.
const EN: Messages = {
  subtitle: "A daily-style grid-deduction puzzle.",
  levelLabel: "LEVEL",
  seedLabel: "SEED",
  newGrid: "New Grid",
  generating: "Generating...",
  howToPlayHeading: "HOW TO PLAY",
  howToPlaySummary:
    "Every person is criminal or innocent, and every clue is true.",
  bullets: {
    call: "Tap a suspect to call them criminal or innocent.",
    flip: "A right call flips the card and reveals its clue.",
    prove: "Only call what the clues prove — no guessing.",
    tools: "Mark to pencil notes; Hint to spotlight the next step.",
  },
  actions: {
    mark: "Mark",
    hint: "Hint",
    reveal: "Reveal",
    clear: "Clear",
    shareScenario: "Share Scenario",
    copied: "Copied!",
  },
  header: {
    easy: "3×3 EASY",
    hard: "5×5 HARD",
    pause: "Pause",
    help: "How to play",
    settings: "Settings",
    stats: "Stats",
    language: "EN",
  },
  verdictModal: {
    title: "Innocent or criminal?",
    desc: "You can only lock a verdict the clues actually prove — a correct call flips them and reveals their statement.",
    innocent: "Innocent",
    criminal: "Criminal",
    cancel: "Cancel",
  },
  rejectionModal: {
    notPossibleTitle: "Conclusion not possible",
    notPossibleBody: (name, verdict, opposite) =>
      `You can't prove ${name} is ${verdict} from the statements you've unlocked yet — there's still a consistent case where ${name} is ${opposite}. Unlock more testimony first, or lean on a hint.`,
    wrongTitle: "That's not it",
    wrongBody: (name, verdict) =>
      `The statements you've unlocked rule out ${name} being ${verdict} — read them again and take another angle.`,
    share: "Share",
    keepLooking: "Keep looking",
  },
  pauseModal: {
    title: "Paused",
    subtitle: (time) => `You've spent ${time} on this grid. Take your time.`,
    resume: "Resume",
  },
  tutorialModal: {
    title: "Griductive Tutorial",
    subtitle: "How to Play",
    step1:
      "1. Every suspect is secretly innocent or a criminal. Prove each verdict from the clues — you never have to guess.",
    step2:
      "2. Every clue is always true. “No criminals in column C” proves everyone there is innocent — a call you can make on sight.",
    step3:
      "3. A correct call flips the card and reveals its clue — your next lead. Tap any solved clue to spotlight who it counts.",
    skip: "Skip",
    start: "Start",
  },
  howToModal: {
    title: "How to play",
    replayTutorial: "Replay tutorial",
    introBeforeCriminal: "Every person on the grid is secretly a ",
    criminalWord: "criminal",
    introBetween: " or ",
    innocentWord: "innocent",
    introAfter:
      ", and exactly one line-up fits every statement on the board. Read the clues, prove each verdict, and identify everyone.",
    loopSectionLabel: "THE LOOP",
    howItWorksTitle: "How it works",
    howItWorksBody:
      "Tap a suspect and call them criminal or innocent. Call it right and the card flips to reveal that person's statement — your next lead. Call it wrong and you get feedback without ending the case, so you only ever commit to what the clues actually prove.",
    loopDiagramCaptionBefore: "A correct call flips the card and hands you a new clue. Green is ",
    loopDiagramCaptionMid: ", red is ",
    loopDiagramCaptionAfter: ".",
    loopBullets: {
      tap: "Tap a suspect to call them criminal or innocent.",
      spotlight:
        "Tap a solved card to spotlight its clue — it lifts up and color-codes the people it names; press & hold or right-click to dismiss a clue you're done with.",
      markHint:
        "Mark pencils colored notes; Hint spotlights the next step (dashed border = clue cards, solid border = next suspect).",
    },
    cluesSectionLabel: "CLUES",
    readStatementsTitle: "Read the statements",
    readStatementsBody:
      "Every flipped card carries a statement — your evidence. Tap a solved card to select it: it lifts to the front with a magnifier badge, the rest of the board dims, and tapping a colored phrase filters who it counts.",
    exampleCluePre: "2 of ",
    exampleClueAnchor: "Emery's",
    exampleClueMid: " neighbors in ",
    exampleClueSubject: "row 1",
    exampleCluePost: " are innocent",
    colorLegend: [
      { role: "amber", label: "who the clue is measured from" },
      { role: "blue", label: "the people it counts" },
      { role: "violet", label: "a specific person or spot it names" },
    ],
    glossarySectionLabel: "GLOSSARY",
    wordingTitle: "Clue wording",
    wordingLead:
      "A handful of words in the clues carry an exact meaning. When one trips you up, here's the ruling:",
    wordingGroups: [
      {
        heading: "ON THE GRID",
        items: [
          {
            term: "Rows & columns",
            desc: "Rows run across and count from the top (1, 2, 3...); columns run down and are lettered from the left (A, B, C...).",
          },
          {
            term: "Neighbors",
            desc: "Every person touching yours, diagonals included — up to 8 in the middle of the grid, fewer along an edge or in a corner.",
          },
        ],
      },
      {
        heading: "DIRECTIONS & SHAPES",
        items: [
          {
            term: "In between two people",
            desc: "The people on the straight line between the two named people — the pair themselves don't count.",
          },
          {
            term: "Connected",
            desc: "A run of people linked edge-to-edge (up, down, or sideways — never through a diagonal). One person alone already counts as connected.",
          },
          {
            term: "Neighbors in common",
            desc: "Cards that neighbor both people at once. Neither of the two people counts as their own common neighbor.",
          },
          {
            term: "Directly above / below / left / right",
            desc: "Only the single card that touches that person in that exact direction.",
          },
        ],
      },
      {
        heading: "NUMBERS",
        items: [
          {
            term: "No / exactly N",
            desc: "An exact tally — \"no\" means zero. Treat every number as exact unless the clue says at least or at most.",
          },
          {
            term: "Both / Only one",
            desc: "\"Both\" requires exactly 2; \"Only one\" compares groups or candidates against each other with no ties.",
          },
        ],
      },
    ],
    rulesSectionLabel: "GROUND RULES",
    rulesTitle: "Watch out for",
    rulesDetailed: [
      {
        title: "Every statement is true",
        desc: "A card only flips once you've judged it right, and whatever it then says always holds — criminals tell the truth here too.",
      },
      {
        title: "A profession is just a job",
        desc: "A cook is no more suspect than a guard. Only a clue can tie a job to guilt or innocence.",
      },
      {
        title: "You never have to guess",
        desc: "You can only call a suspect once their verdict already follows from the clues. If a sentence looks loose, a word is being read too strictly or another flipped card has more to give.",
      },
      {
        title: "Names run alphabetically",
        desc: "Row 1 starts at Ada, Bea, Cody..., and the grid fills left to right, top to bottom.",
      },
    ],
    walkthroughSectionLabel: "WALKTHROUGH",
    walkthroughTitle: "One deduction leads to the next",
    walkthroughCaption:
      "Clear a clue line (" +
      "\"No criminals in column C\"" +
      "), pin a neighbor count, then flip each newly forced suspect until every card is solved.",
    winSectionLabel: "WIN CONDITION",
    winTitle: "Crack the case",
    winDesc:
      "Identify everyone correctly and the case is solved. Every grid has exactly one consistent set of verdicts, so any line of reasoning that never contradicts a clue gets you there.",
    gotIt: "Got it",
  },
  settingsModal: {
    title: "Settings",
    display: "DISPLAY",
    showTimer: "Show elapsed time",
    showTimerDesc: "Hide the digits; the timer keeps running.",
    darkTheme: "Dark theme",
    darkThemeDesc: "Warm espresso companion.",
    haptics: "Sound & Haptics",
    hapticsDesc: "Subtle chimes and vibration on calls.",
    language: "Language (EN / VI)",
    languageDesc: "Switch UI & clues between English and Vietnamese.",
    game: "GAME",
    shareScenario: "Share scenario",
    yourStats: "Your stats",
    startAgain: "Start again",
    close: "Close",
  },
  statsModal: {
    title: "Your stats",
    solved: "Solved",
    streak: "Current streak",
    noHintClears: "No-hint clears",
    bestTime: "Best time",
    byLevel: "Solved by grid size",
    noneYet: "—",
    close: "Close",
  },
  winModal: {
    title: "Case Closed!",
    subtitle: "Every suspect on the grid has been proven and identified.",
    time: "Time",
    mistakes: "Mistakes",
    hints: "Hints",
    playAnother: "New Grid",
    nextLevel: "Next Size",
    close: "Close",
  },
  card: {
    solvedCount: (done, total) => `${done}/${total} identified`,
    dismissHint: "Tap to spotlight · Hold/Right-click to dismiss",
  },
};

// Bộ chuỗi ngôn ngữ tiếng Việt.
const VI: Messages = {
  subtitle: "Trò chơi suy luận logic trên lưới.",
  levelLabel: "CẤP ĐỘ",
  seedLabel: "MÃ BÀN",
  newGrid: "Màn mới",
  generating: "Đang tạo...",
  howToPlayHeading: "CÁCH CHƠI",
  howToPlaySummary:
    "Mỗi người là tội phạm hoặc người vô tội, và mọi manh mối đều đúng.",
  bullets: {
    call: "Chạm vào một nghi phạm để kết luận vô tội hay tội phạm.",
    flip: "Kết luận đúng sẽ lật thẻ và hé lộ manh mối tiếp theo.",
    prove: "Chỉ kết luận điều manh mối chứng minh được — không đoán mò.",
    tools: "Đánh dấu để ghi chú nháp; Gợi ý để soi bước đi tiếp theo.",
  },
  actions: {
    mark: "Đánh dấu",
    hint: "Gợi ý",
    reveal: "Chỉ ô",
    clear: "Xóa gợi ý",
    shareScenario: "Chia sẻ bàn",
    copied: "Đã chép!",
  },
  header: {
    easy: "3×3 DỄ",
    hard: "5×5 KHÓ",
    pause: "Tạm dừng",
    help: "Hướng dẫn",
    settings: "Cài đặt",
    stats: "Thống kê",
    language: "VI",
  },
  verdictModal: {
    title: "Vô tội hay tội phạm?",
    desc: "Bạn chỉ có thể chốt phán quyết khi các manh mối thực sự chứng minh được — gọi đúng sẽ lật thẻ và mở lời khai mới.",
    innocent: "Vô tội",
    criminal: "Tội phạm",
    cancel: "Hủy",
  },
  rejectionModal: {
    notPossibleTitle: "Chưa thể kết luận",
    notPossibleBody: (name, verdict, opposite) => {
      const vText = verdict === "criminal" ? "tội phạm" : "người vô tội";
      const oText = opposite === "criminal" ? "tội phạm" : "người vô tội";
      return `Các lời khai đã mở chưa đủ để chứng minh ${name} là ${vText} — vẫn tồn tại kịch bản hợp lệ mà ${name} là ${oText}. Hãy mở thêm manh mối khác hoặc dùng Gợi ý.`;
    },
    wrongTitle: "Chưa đúng rồi",
    wrongBody: (name, verdict) => {
      const vText = verdict === "criminal" ? "tội phạm" : "người vô tội";
      return `Các lời khai đã mở bác bỏ khả năng ${name} là ${vText} — hãy đọc kỹ lại manh mối theo một góc nhìn khác.`;
    },
    share: "Chia sẻ",
    keepLooking: "Tìm tiếp",
  },
  pauseModal: {
    title: "Đang tạm dừng",
    subtitle: (time) => `Bạn đã dành ${time} cho lưới này. Cứ suy nghĩ từ từ.`,
    resume: "Tiếp tục",
  },
  tutorialModal: {
    title: "Hướng dẫn Griductive",
    subtitle: "Cách chơi nhanh",
    step1:
      "1. Mỗi nghi phạm đều là người vô tội hoặc tội phạm. Chứng minh từng người bằng manh mối — bạn không bao giờ phải đoán bừa.",
    step2:
      "2. Mọi manh mối đều luôn đúng sự thật. “Không có tội phạm nào ở cột C” chứng minh mọi người ở cột đó đều vô tội.",
    step3:
      "3. Gọi đúng sẽ lật thẻ để hé lộ manh mối mới. Chạm vào thẻ đã lật để soi sáng (spotlight) những người được nhắc tới.",
    skip: "Bỏ qua",
    start: "Bắt đầu",
  },
  howToModal: {
    title: "Cách chơi chi tiết",
    replayTutorial: "Xem lại hướng dẫn nhanh",
    introBeforeCriminal: "Mỗi người trên lưới đều ngầm là ",
    criminalWord: "tội phạm",
    introBetween: " hoặc ",
    innocentWord: "người vô tội",
    introAfter:
      ", và chỉ có duy nhất một đáp án khớp với toàn bộ manh mối trên bảng. Hãy đọc kỹ gợi ý, chứng minh từng người và giải mã toàn bộ.",
    loopSectionLabel: "VÒNG LẶP",
    howItWorksTitle: "Cách hoạt động",
    howItWorksBody:
      "Chạm vào một nghi phạm để chọn vô tội hay tội phạm. Đoán đúng sẽ lật thẻ và mở lời khai mới — manh mối tiếp theo của bạn. Đoán sai hệ thống sẽ báo ngay mà không kết thúc ván, giúp bạn chỉ chốt điều đã được chứng minh.",
    loopDiagramCaptionBefore: "Kết luận đúng sẽ lật thẻ và hé lộ manh mối mới. Xanh là ",
    loopDiagramCaptionMid: ", đỏ là ",
    loopDiagramCaptionAfter: ".",
    loopBullets: {
      tap: "Chạm vào một nghi phạm để phán quyết vô tội hay tội phạm.",
      spotlight:
        "Chạm vào thẻ đã lật để bật Spotlight soi những người được nhắc tới; nhấn giữ hoặc chuột phải để gạch bỏ manh mối đã giải xong.",
      markHint:
        "Đánh dấu để ghi chú màu ở góc thẻ; Gợi ý soi bước tiếp (viền nét đứt = thẻ clue, viền nét liền = nghi phạm mục tiêu).",
    },
    cluesSectionLabel: "MANH MỐI",
    readStatementsTitle: "Đọc hiểu lời khai",
    readStatementsBody:
      "Mỗi thẻ đã lật đều mang một manh mối. Chạm vào thẻ đã mở để nâng thẻ ra trước với biểu tượng kính lúp, và nhấp vào từng cụm từ tô màu để thu gọn nhóm ô liên quan.",
    exampleCluePre: "Có 2 hàng xóm của ",
    exampleClueAnchor: "Emery",
    exampleClueMid: " ở ",
    exampleClueSubject: "hàng 1",
    exampleCluePost: " là người vô tội",
    colorLegend: [
      { role: "amber", label: "người làm mốc tham chiếu của manh mối" },
      { role: "blue", label: "những người được đếm trong vùng" },
      { role: "violet", label: "người hoặc vị trí cụ thể được nêu tên" },
    ],
    glossarySectionLabel: "TỪ ĐIỂN",
    wordingTitle: "Ngôn ngữ manh mối",
    wordingLead:
      "Một vài từ khóa trong manh mối mang ý nghĩa toán học chính xác:",
    wordingGroups: [
      {
        heading: "TRÊN LƯỚI",
        items: [
          {
            term: "Hàng & cột",
            desc: "Hàng chạy ngang đánh số từ trên xuống (1, 2, 3...); cột chạy dọc đánh chữ từ trái sang (A, B, C...).",
          },
          {
            term: "Hàng xóm (Neighbors)",
            desc: "Mọi ô kề quanh một người tính cả đường chéo — tối đa 8 ô ở giữa bảng, ít hơn ở cạnh hoặc góc.",
          },
        ],
      },
      {
        heading: "HƯỚNG & HÌNH DẠNG",
        items: [
          {
            term: "Khoảng giữa hai người (In between)",
            desc: "Các ô nằm trên đoạn thẳng kẹp giữa 2 người trên cùng hàng hoặc cột — không tính bản thân 2 người đó.",
          },
          {
            term: "Nối liền nhau (Connected)",
            desc: "Chuỗi người liên thông chung cạnh (trên, dưới, trái, phải — không tính chéo). Chỉ 1 người vẫn tính là liên thông.",
          },
          {
            term: "Hàng xóm chung",
            desc: "Những ô đồng thời là hàng xóm của cả hai người được nhắc tên.",
          },
          {
            term: "Ngay phía trên / dưới / trái / phải",
            desc: "Chỉ tính duy nhất 1 ô liền kề sát cạnh theo hướng đó.",
          },
        ],
      },
      {
        heading: "SỐ LƯỢNG",
        items: [
          {
            term: "Không có / đúng N",
            desc: "Số đếm chính xác tuyệt đối — \"không có\" nghĩa là bằng 0, trừ khi manh mối ghi \"ít nhất\" hoặc \"tối đa\".",
          },
          {
            term: "Cả 2 / Chỉ duy nhất một",
            desc: "\"Cả 2\" yêu cầu tổng bằng 2 và đứng cạnh nhau; \"Chỉ duy nhất một\" yêu cầu đúng 1 nhóm thỏa mãn, không hòa.",
          },
        ],
      },
    ],
    rulesSectionLabel: "QUY TẮC VÀNG",
    rulesTitle: "Cần ghi nhớ",
    rulesDetailed: [
      {
        title: "Mọi lời khai đều đúng sự thật",
        desc: "Thẻ chỉ lật khi bạn đã kết luận chính xác, và câu thoại trên thẻ luôn đúng 100% — kể cả tội phạm cũng nói thật.",
      },
      {
        title: "Nghề nghiệp chỉ là nhãn",
        desc: "Đầu bếp không đáng ngờ hơn Bảo vệ. Nghề chỉ dùng để gom nhóm trong lời khai.",
      },
      {
        title: "Không bao giờ phải đoán bừa",
        desc: "Bạn chỉ có thể chốt phán quyết khi điều đó đã tất yếu suy ra từ manh mối hiện có.",
      },
      {
        title: "Tên sắp xếp theo bảng chữ cái",
        desc: "Thường bắt đầu từ Ada, Bea, Cody... giúp bạn nhanh chóng định vị tên khi quét bảng.",
      },
    ],
    walkthroughSectionLabel: "VÍ DỤ NHANH",
    walkthroughTitle: "Suy luận dây chuyền từng bước",
    walkthroughCaption:
      "Quét sạch 1 hàng/cột (\"Không có tội phạm ở cột C\"), kết hợp đếm hàng xóm rồi lật dần các nghi phạm bị ép tiếp theo.",
    winSectionLabel: "ĐIỀU KIỆN THẮNG",
    winTitle: "Khép lại hồ sơ",
    winDesc:
      "Xác định đúng toàn bộ nghi phạm trên lưới. Mỗi màn chơi có duy nhất một nghiệm hợp lệ.",
    gotIt: "Đã hiểu",
  },
  settingsModal: {
    title: "Cài đặt",
    display: "HIỂN THỊ",
    showTimer: "Hiện đồng hồ đếm giờ",
    showTimerDesc: "Ẩn số hiển thị; thời gian vẫn tiếp tục tính.",
    darkTheme: "Giao diện tối",
    darkThemeDesc: "Tông espresso ấm áp.",
    haptics: "Âm thanh & Rung",
    hapticsDesc: "Âm báo nhẹ và rung phản hồi khi lật thẻ.",
    language: "Ngôn ngữ (EN / VI)",
    languageDesc: "Chuyển đổi giao diện & manh mối giữa Tiếng Anh và Tiếng Việt.",
    game: "TRÒ CHƠI",
    shareScenario: "Chia sẻ trạng thái bàn",
    yourStats: "Thống kê của bạn",
    startAgain: "Chơi lại từ đầu",
    close: "Đóng",
  },
  statsModal: {
    title: "Thống kê",
    solved: "Đã giải",
    streak: "Chuỗi thắng",
    noHintClears: "Không dùng gợi ý",
    bestTime: "Nhanh nhất",
    byLevel: "Theo kích thước lưới",
    noneYet: "—",
    close: "Đóng",
  },
  winModal: {
    title: "Phá án thành công!",
    subtitle: "Toàn bộ nghi phạm trên lưới đã được chứng minh chính xác.",
    time: "Thời gian",
    mistakes: "Lỗi sai",
    hints: "Gợi ý",
    playAnother: "Chơi màn mới",
    nextLevel: "Cấp tiếp theo",
    close: "Đóng",
  },
  card: {
    solvedCount: (done, total) => `${done}/${total} đã xác định`,
    dismissHint: "Chạm để soi · Nhấn giữ/Chuột phải để gạch",
  },
};

/**
 * Trả về bộ chuỗi văn bản giao diện tương ứng với mã ngôn ngữ hiện tại.
 *
 * @param locale Mã ngôn ngữ (`"en"` hoặc `"vi"`).
 * @returns Đối tượng `Messages` tương ứng.
 */
export function getMessages(locale: Locale): Messages {
  return locale === "vi" ? VI : EN;
}
