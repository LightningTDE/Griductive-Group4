"use client";

/**
 * Component gốc của ứng dụng giải đố Griductive.
 * Quản lý trạng thái bàn chơi, tùy chọn người dùng, đồng hồ, chế độ Spotlight/Ghi chú/Gợi ý,
 * tích hợp Python DPLL Backend (phán quyết, gợi ý, giải tự động từng bước/toàn bàn, kiểm toán, lưu màn)
 * và chế độ chơi độc lập (Offline) khi backend không khả dụng.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  BarChart3,
  Bookmark,
  Check,
  Cpu,
  FastForward,
  FileText,
  Globe,
  HelpCircle,
  Lightbulb,
  MoreHorizontal,
  Pause,
  Play,
  RefreshCw,
  Save,
  Share2,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Square,
  StepForward,
  UserCheck,
} from "lucide-react";
import { formatClueSegments, getSpotlightGroups } from "@/engine/clues";
import { generatePuzzle, LEVEL_SPECS } from "@/engine/generator";
import { positionCode } from "@/engine/scopes";
import { validateVerdictPublicOnly } from "@/engine/solver";
import type {
  GriductivePuzzle,
  HintResult,
  LevelId,
  Locale,
  MarkColor,
  Trait,
} from "@/engine/types";
import { getMessages, LEVEL_LABELS } from "@/i18n/messages";
import {
  type AuditResponseDto,
  backendApi,
  cellCodeToIndex,
  type DPLLStatsDto,
  type DeductionTraceStepDto,
  type GameSnapshotDto,
  type KBSummaryDto,
} from "@/lib/backendAdapter";
import { playFeedback } from "@/lib/feedback";
import {
  HowToPlayModal,
  PauseModal,
  type PlayerStats,
  RejectionDialog,
  SettingsModal,
  StatsModal,
  TutorialModal,
  VerdictDialog,
  WinModal,
} from "./Modals";
import { type CardRingStyle, SuspectCard } from "./SuspectCard";

// Thứ tự các cấp độ kích thước lưới từ dễ đến khó.
const LEVELS: LevelId[] = ["3x3", "3x4", "4x4", "5x5"];

// Chu trình màu ghi chú nháp khi nhấn liên tiếp vào thẻ ở chế độ Đánh dấu (`undefined` = xóa ghi chú).
const MARK_ORDER: Array<MarkColor | undefined> = [
  "criminal",
  "innocent",
  "amber",
  "blue",
  "violet",
  undefined,
];

// Khóa `localStorage` lưu cấu hình giao diện và tùy chọn người dùng.
const PREFS_KEY = "griductive.prefs.v1";
// Khóa `localStorage` lưu thống kê thành tích người chơi.
const STATS_KEY = "griductive.stats.v1";

// Cấu trúc tùy chọn người dùng được lưu bền vững trong `localStorage`.
interface SavedPrefs {
  // Ngôn ngữ hiển thị (`"en"` hoặc `"vi"`).
  locale: Locale;
  // Bật/tắt giao diện nền tối.
  darkTheme: boolean;
  // Bật/tắt hiển thị đồng hồ đếm giờ.
  showTimer: boolean;
  // Bật/tắt âm thanh và rung phản hồi.
  haptics: boolean;
  // Đánh dấu người dùng đã hoàn tất hoặc bỏ qua hướng dẫn nhanh.
  tutorialDone: boolean;
}

// Giá trị mặc định cho tùy chọn người dùng khi truy cập lần đầu.
const DEFAULT_PREFS: SavedPrefs = {
  locale: "en",
  darkTheme: true,
  showTimer: true,
  haptics: true,
  tutorialDone: false,
};

// Giá trị thống kê khởi tạo rỗng khi chưa có lịch sử chơi.
const EMPTY_STATS: PlayerStats = {
  solved: 0,
  streak: 0,
  noHintClears: 0,
  bestTimeSec: {},
  solvedByLevel: {
    "3x3": 0,
    "3x4": 0,
    "4x4": 0,
    "5x5": 0,
  },
};

// Thống kê DPLL khởi tạo bằng 0 cho mỗi phiên chơi mới.
const EMPTY_DPLL: DPLLStatsDto = {
  sat_calls: 0,
  decisions: 0,
  propagations: 0,
  backtracks: 0,
  runtime_sec: 0,
};

/**
 * Cộng dồn hai bản ghi thống kê DPLL trong suốt một phiên chơi.
 *
 * @param a Thống kê tích lũy hiện tại.
 * @param b Thống kê mới phát sinh từ một lượt gọi API.
 * @returns Bản ghi `DPLLStatsDto` tổng hợp.
 */
function mergeDpllStats(a: DPLLStatsDto, b: DPLLStatsDto): DPLLStatsDto {
  return {
    sat_calls: a.sat_calls + b.sat_calls,
    decisions: a.decisions + b.decisions,
    propagations: a.propagations + b.propagations,
    backtracks: a.backtracks + b.backtracks,
    runtime_sec: Number((a.runtime_sec + b.runtime_sec).toFixed(6)),
  };
}

/**
 * Tính mã hạt giống (seed) cố định theo ngày hiện tại cho từng cấp độ lưới.
 *
 * @param level Cấp độ lưới cần lấy seed hằng ngày.
 * @returns Số nguyên seed tương ứng với ngày hiện tại và cấp độ.
 */
function getDailySeed(level: LevelId): number {
  const now = new Date();
  const base =
    now.getFullYear() * 10000 + (now.getMonth() + 1) * 100 + now.getDate();
  const levelOffset = LEVELS.indexOf(level) * 97 + 17;
  return base * 10 + levelOffset;
}

// Seed cố định dùng cho lần render khởi tạo SSR nhằm tránh sai lệch hydration.
const INITIAL_SSR_SEED = 20261113;

/**
 * Định dạng số giây đã trôi qua thành chuỗi `MM:SS`.
 *
 * @param sec Tổng số giây.
 * @returns Chuỗi thời gian hai chữ số phút và giây.
 */
function formatElapsed(sec: number): string {
  const mins = Math.floor(sec / 60);
  const rem = sec % 60;
  return `${String(mins).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

/**
 * Tạo bản đồ trạng thái các ô mở ban đầu từ dữ liệu `puzzle.initialReveals`.
 *
 * @param puzzle Bàn chơi vừa khởi tạo.
 * @returns Bản đồ ánh xạ chỉ số ô sang trạng thái `Trait` đã biết ban đầu.
 */
function buildRevealedMapFromInitial(
  puzzle: GriductivePuzzle
): Record<number, Trait> {
  const map: Record<number, Trait> = {};
  for (const idx of puzzle.initialReveals) {
    map[idx] = puzzle.traits[idx];
  }
  return map;
}

/**
 * Chuyển đổi snapshot công khai từ backend thành bản đồ chỉ số ô sang `Trait` đã mở.
 *
 * @param snapshot Snapshot trạng thái trả về từ backend.
 * @param width Số cột của lưới hiện tại.
 * @returns Bản đồ các ô đã mở và trạng thái tương ứng.
 */
function snapshotToRevealed(
  snapshot: GameSnapshotDto,
  width: number
): Record<number, Trait> {
  const map: Record<number, Trait> = {};
  for (const cid of snapshot.state.ordered_cells) {
    const card = snapshot.state.cards[cid];
    if (card?.is_revealed && card.known_status) {
      map[cellCodeToIndex(cid, width)] =
        card.known_status === "CRIMINAL" ? "criminal" : "innocent";
    }
  }
  return map;
}

/**
 * Sinh ngẫu nhiên một mã seed 6 chữ số cho màn chơi mới.
 *
 * @returns Số nguyên ngẫu nhiên trong đoạn `[100000, 999998]`.
 */
function randomSeed(): number {
  return Math.floor(100000 + Math.random() * 899999);
}

/**
 * Kiểm tra chuỗi tham số có phải là mã cấp độ `LevelId` hợp lệ hay không.
 *
 * @param raw Chuỗi giá trị đọc từ URL query string.
 * @returns `true` nếu `raw` thuộc tập `3x3`, `3x4`, `4x4`, `5x5`.
 */
function isValidLevel(raw: string | null): raw is LevelId {
  return raw === "3x3" || raw === "3x4" || raw === "4x4" || raw === "5x5";
}

/**
 * Tạm dừng bất đồng bộ trong khoảng `ms` mili-giây phục vụ chuỗi hoạt ảnh giải tự động.
 *
 * @param ms Thời gian chờ tính bằng mili-giây.
 * @returns Promise hoàn thành sau `ms` mili-giây.
 */
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

/**
 * Component chính điều phối toàn bộ giao diện và luồng tương tác của trò chơi Griductive.
 *
 * @returns Cấu trúc giao diện đầy đủ gồm thanh tiêu đề, bảng thông tin/bộ giải, lưới thẻ, thanh công cụ và các hộp thoại.
 */
export function GriductiveApp() {
  const [mounted, setMounted] = useState(false);

  // Preferences
  const [locale, setLocale] = useState<Locale>("en");
  const [darkTheme, setDarkTheme] = useState<boolean>(true);
  const [showTimer, setShowTimer] = useState<boolean>(true);
  const [haptics, setHaptics] = useState<boolean>(true);
  const [stats, setStats] = useState<PlayerStats>(EMPTY_STATS);

  // Active puzzle state (procedural seed generator stays on frontend; solving runs on Python backend)
  const [puzzle, setPuzzle] = useState<GriductivePuzzle>(() =>
    generatePuzzle("3x3", INITIAL_SSR_SEED)
  );
  const [revealed, setRevealed] = useState<Record<number, Trait>>(() =>
    buildRevealedMapFromInitial(generatePuzzle("3x3", INITIAL_SSR_SEED))
  );
  const [notes, setNotes] = useState<Record<number, MarkColor>>({});
  const [dismissed, setDismissed] = useState<number[]>([]);
  const [mistakes, setMistakes] = useState(0);
  const [hintsUsed, setHintsUsed] = useState(0);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [solved, setSolved] = useState(false);
  const [generating, setGenerating] = useState(false);

  // Python Backend API telemetry & traces (with graceful offline fallback)
  const [offlineMode, setOfflineMode] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [kbSummary, setKbSummary] = useState<KBSummaryDto>({
    num_primary_vars: 9,
    num_aux_vars: 0,
    num_clauses: 0,
  });
  const [sessionDpll, setSessionDpll] = useState<DPLLStatsDto>(EMPTY_DPLL);
  const [traces, setTraces] = useState<DeductionTraceStepDto[]>([]);
  const [auditReport, setAuditReport] = useState<AuditResponseDto | null>(null);
  const [auditing, setAuditing] = useState(false);
  const [autoBusy, setAutoBusy] = useState(false);
  const [autoSolving, setAutoSolving] = useState(false);
  const autoSolveCancelRef = useRef(false);

  // Interactive UI state & Spotlight collapse + Flip checkmark tick
  const [markMode, setMarkMode] = useState(false);
  const [focusedCell, setFocusedCell] = useState<number | null>(null);
  const [lockedSpotlightGroup, setLockedSpotlightGroup] = useState<
    number | null
  >(null);
  const [justFlippedCells, setJustFlippedCells] = useState<
    Record<number, boolean>
  >({});
  const [hint, setHint] = useState<(HintResult & { phase: 1 | 2 }) | null>(
    null
  );
  const [hintBusy, setHintBusy] = useState(false);
  const [verdictCell, setVerdictCell] = useState<number | null>(null);
  const [verdictBusy, setVerdictBusy] = useState(false);
  const [shakingCell, setShakingCell] = useState<number | null>(null);
  const [rejection, setRejection] = useState<{
    reason: "not-provable" | "ruled-out";
    name: string;
    verdict: Trait;
  } | null>(null);

  // Modals & toast feedback
  const [paused, setPaused] = useState(false);
  const [tutorialOpen, setTutorialOpen] = useState(false);
  const [howToOpen, setHowToOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [statsOpen, setStatsOpen] = useState(false);
  const [winOpen, setWinOpen] = useState(false);
  const [copiedBanner, setCopiedBanner] = useState(false);
  const [savedFilename, setSavedFilename] = useState<string | null>(null);

  const msg = useMemo(() => getMessages(locale), [locale]);

  /**
   * Kích hoạt hiệu ứng nổi bật kèm dấu tích xanh trong thời gian ngắn ngay sau khi một thẻ vừa lật.
   *
   * @param cellIdx Chỉ số ô vừa được lật thành công.
   */
  const triggerFlipTick = useCallback((cellIdx: number) => {
    setJustFlippedCells((prev) => ({ ...prev, [cellIdx]: true }));
    window.setTimeout(() => {
      setJustFlippedCells((prev) => {
        if (!(cellIdx in prev)) return prev;
        const next = { ...prev };
        delete next[cellIdx];
        return next;
      });
    }, 920);
  }, []);

  // Tắt chế độ Spotlight và bỏ khóa nhóm cụm từ đang lọc.
  const clearSpotlight = useCallback(() => {
    setFocusedCell(null);
    setLockedSpotlightGroup(null);
  }, []);

  /**
   * Sinh bàn chơi theo cấp độ và seed, cập nhật URL query, đồng thời đăng ký với Python backend
   * (hoặc tự động chuyển sang chế độ chơi độc lập Offline nếu không kết nối được backend).
   *
   * @param targetLevel Cấp độ kích thước lưới mục tiêu.
   * @param targetSeed Hạt giống xác định bàn chơi.
   */
  const loadOrStartPuzzle = useCallback(
    async (targetLevel: LevelId, targetSeed: number) => {
      autoSolveCancelRef.current = true;
      setAutoSolving(false);
      setAutoBusy(false);
      setGenerating(true);
      setApiError(null);
      clearSpotlight();
      setHint(null);
      setVerdictCell(null);
      setRejection(null);
      setWinOpen(false);
      setPaused(false);
      setAuditReport(null);
      setSavedFilename(null);
      setTraces([]);
      setSessionDpll(EMPTY_DPLL);
      setJustFlippedCells({});

      const nextPuzzle = generatePuzzle(targetLevel, targetSeed);
      setPuzzle(nextPuzzle);
      setRevealed(buildRevealedMapFromInitial(nextPuzzle));
      setNotes({});
      setDismissed([]);
      setMistakes(0);
      setHintsUsed(0);
      setElapsedSec(0);
      setSolved(false);

      if (typeof window !== "undefined") {
        const url = new URL(window.location.href);
        url.searchParams.set("level", targetLevel);
        url.searchParams.set("seed", String(targetSeed));
        window.history.replaceState({}, "", url.toString());
      }

      try {
        const snap = await backendApi.registerPuzzle(nextPuzzle);
        setOfflineMode(false);
        setApiError(null);
        setRevealed(snapshotToRevealed(snap, nextPuzzle.width));
        setKbSummary(snap.kb_summary);
        setSolved(snap.is_solved);
      } catch {
        setOfflineMode(true);
        setApiError(null);
        setKbSummary({
          num_primary_vars: nextPuzzle.cards.length,
          num_aux_vars: 0,
          num_clauses: 0,
        });
      } finally {
        setGenerating(false);
      }
    },
    [clearSpotlight]
  );

  // Initialize preferences, stats, and initial puzzle on mount
  useEffect(() => {
    let initialPrefs = { ...DEFAULT_PREFS };
    try {
      const rawPrefs = window.localStorage.getItem(PREFS_KEY);
      if (rawPrefs) {
        initialPrefs = { ...DEFAULT_PREFS, ...JSON.parse(rawPrefs) };
      }
      const rawStats = window.localStorage.getItem(STATS_KEY);
      if (rawStats) {
        const parsedStats = JSON.parse(rawStats) as PlayerStats;
        setStats({
          ...EMPTY_STATS,
          ...parsedStats,
          solvedByLevel: {
            ...EMPTY_STATS.solvedByLevel,
            ...(parsedStats.solvedByLevel ?? {}),
          },
          bestTimeSec: parsedStats.bestTimeSec ?? {},
        });
      }
    } catch {
      // Ignore malformed storage
    }

    setLocale(initialPrefs.locale);
    setDarkTheme(initialPrefs.darkTheme);
    setShowTimer(initialPrefs.showTimer);
    setHaptics(initialPrefs.haptics);

    const params = new URLSearchParams(window.location.search);
    const paramLevel = params.get("level");
    const paramSeed = Number(params.get("seed"));

    const startLevel: LevelId = isValidLevel(paramLevel) ? paramLevel : "3x3";
    const startSeed =
      Number.isInteger(paramSeed) && paramSeed > 0
        ? paramSeed
        : getDailySeed(startLevel);

    if (!initialPrefs.tutorialDone && !params.has("skipTutorial")) {
      setTutorialOpen(true);
    }

    setMounted(true);
    void loadOrStartPuzzle(startLevel, startSeed);

    return () => {
      autoSolveCancelRef.current = true;
    };
  }, [loadOrStartPuzzle]);

  // Sync HTML .dark class and lang attribute + persist preferences
  useEffect(() => {
    if (!mounted) return;
    const root = document.documentElement;
    if (darkTheme) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    root.lang = locale;

    const prefs: SavedPrefs = {
      locale,
      darkTheme,
      showTimer,
      haptics,
      tutorialDone: !tutorialOpen,
    };
    try {
      window.localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
    } catch {
      // Ignore quota errors
    }
  }, [mounted, darkTheme, locale, showTimer, haptics, tutorialOpen]);

  const anyOverlayOpen =
    paused || tutorialOpen || howToOpen || settingsOpen || statsOpen || winOpen;

  useEffect(() => {
    if (!mounted || solved || anyOverlayOpen || generating) return;
    const timer = window.setInterval(() => {
      setElapsedSec((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [mounted, solved, anyOverlayOpen, generating]);

  const recordWinStats = useCallback(() => {
    setStats((prev) => {
      const nextBest = { ...prev.bestTimeSec };
      const prevBest = nextBest[puzzle.level];
      if (prevBest === undefined || elapsedSec < prevBest) {
        nextBest[puzzle.level] = elapsedSec;
      }
      const nextStats: PlayerStats = {
        solved: prev.solved + 1,
        streak: mistakes === 0 ? prev.streak + 1 : 1,
        noHintClears:
          hintsUsed === 0 ? prev.noHintClears + 1 : prev.noHintClears,
        bestTimeSec: nextBest,
        solvedByLevel: {
          ...prev.solvedByLevel,
          [puzzle.level]: (prev.solvedByLevel[puzzle.level] ?? 0) + 1,
        },
      };
      try {
        window.localStorage.setItem(STATS_KEY, JSON.stringify(nextStats));
      } catch {
        // Ignore
      }
      return nextStats;
    });
  }, [puzzle.level, elapsedSec, mistakes, hintsUsed]);

  const markTutorialDone = () => {
    setTutorialOpen(false);
    try {
      const prefs: SavedPrefs = {
        locale,
        darkTheme,
        showTimer,
        haptics,
        tutorialDone: true,
      };
      window.localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
    } catch {
      // Ignore
    }
  };

  const handleToggleMarkOnCard = (cellIdx: number) => {
    const current = notes[cellIdx];
    const nextIdx = (MARK_ORDER.indexOf(current) + 1) % MARK_ORDER.length;
    const nextMark = MARK_ORDER[nextIdx];
    setNotes((prev) => {
      const copy = { ...prev };
      if (nextMark === undefined) {
        delete copy[cellIdx];
      } else {
        copy[cellIdx] = nextMark;
      }
      return copy;
    });
    playFeedback("mark", haptics);
  };

  /**
   * Xử lý sự kiện nhấp vào một thẻ nghi phạm: gắn ghi chú hoặc mở hộp thoại phán quyết nếu chưa lật,
   * hoặc bật/tắt Spotlight nếu thẻ đã lật và mang manh mối logic.
   *
   * @param cellIdx Chỉ số ô vừa được nhấp.
   */
  const handleCardClick = (cellIdx: number) => {
    if (autoSolving) return;
    const isFlipped = revealed[cellIdx] !== undefined;
    if (!isFlipped) {
      if (markMode) {
        handleToggleMarkOnCard(cellIdx);
        return;
      }
      clearSpotlight();
      setVerdictCell(cellIdx);
      return;
    }

    const clue = puzzle.cards[cellIdx].clue;
    if (clue.atom === "flavor") {
      clearSpotlight();
      return;
    }
    setHint(null);
    setLockedSpotlightGroup(null);
    setFocusedCell((prev) => (prev === cellIdx ? null : cellIdx));
  };

  const handleToggleDismiss = (cellIdx: number) => {
    if (revealed[cellIdx] === undefined) return;
    setDismissed((prev) =>
      prev.includes(cellIdx)
        ? prev.filter((id) => id !== cellIdx)
        : [...prev, cellIdx]
    );
  };

  /**
   * Áp dụng và kiểm định phán quyết cục bộ bằng bộ giải ẩn thông tin khi ở chế độ Offline.
   *
   * @param cellIdx Chỉ số ô nghi phạm đang phán quyết.
   * @param verdict Phán quyết người chơi chọn (`criminal` hoặc `innocent`).
   */
  const applyLocalVerdict = (cellIdx: number, verdict: Trait) => {
    const card = puzzle.cards[cellIdx];
    const outcome = validateVerdictPublicOnly(puzzle, revealed, cellIdx, verdict);
    if (outcome.status === "forced-correct") {
      const nextRevealed: Record<number, Trait> = {
        ...revealed,
        [cellIdx]: verdict,
      };
      setRevealed(nextRevealed);
      setNotes((prev) => {
        if (!(cellIdx in prev)) return prev;
        const copy = { ...prev };
        delete copy[cellIdx];
        return copy;
      });
      setHint(null);
      clearSpotlight();
      setVerdictCell(null);
      triggerFlipTick(cellIdx);

      const allRevealed = Object.keys(nextRevealed).length >= puzzle.cards.length;
      if (allRevealed) {
        setSolved(true);
        playFeedback("win", haptics);
        recordWinStats();
        setWinOpen(true);
      } else {
        playFeedback("flip", haptics);
      }
    } else {
      setMistakes((m) => m + 1);
      setVerdictCell(null);
      setRejection({
        reason: outcome.status,
        name: card.name,
        verdict,
      });
      setShakingCell(cellIdx);
      window.setTimeout(() => {
        setShakingCell((cur) => (cur === cellIdx ? null : cur));
      }, 550);
      playFeedback("reject", haptics);
    }
  };

  /**
   * Gửi phán quyết tới Python DPLL Backend để xác thực, cập nhật trạng thái lưới và thống kê DPLL;
   * tự động chuyển sang xác thực cục bộ Offline nếu gặp lỗi kết nối mạng.
   *
   * @param verdict Phán quyết người chơi chọn (`criminal` hoặc `innocent`).
   */
  const handleVerdictDecision = async (verdict: Trait) => {
    if (verdictCell === null || verdictBusy) return;
    const cellIdx = verdictCell;
    const code = positionCode(cellIdx, puzzle.width);
    const card = puzzle.cards[cellIdx];

    if (offlineMode) {
      applyLocalVerdict(cellIdx, verdict);
      return;
    }

    setVerdictBusy(true);
    setApiError(null);

    try {
      const res = await backendApi.submitVerdict(
        code,
        verdict === "criminal" ? "CRIMINAL" : "INNOCENT"
      );
      setSessionDpll((prev) => mergeDpllStats(prev, res.stats));
      setKbSummary(res.kb_summary);

      if (res.result === "ACCEPTED") {
        setRevealed(snapshotToRevealed(res, puzzle.width));
        setNotes((prev) => {
          if (!(cellIdx in prev)) return prev;
          const copy = { ...prev };
          delete copy[cellIdx];
          return copy;
        });
        setHint(null);
        clearSpotlight();
        setVerdictCell(null);
        triggerFlipTick(cellIdx);

        if (res.is_solved) {
          setSolved(true);
          playFeedback("win", haptics);
          recordWinStats();
          setWinOpen(true);
        } else {
          playFeedback("flip", haptics);
        }
      } else {
        setMistakes((m) => m + 1);
        setVerdictCell(null);
        setRejection({
          reason:
            res.result === "CONTRADICTED" ? "ruled-out" : "not-provable",
          name: card.name,
          verdict,
        });
        setShakingCell(cellIdx);
        window.setTimeout(() => {
          setShakingCell((cur) => (cur === cellIdx ? null : cur));
        }, 550);
        playFeedback("reject", haptics);
      }
    } catch {
      setOfflineMode(true);
      setApiError(null);
      applyLocalVerdict(cellIdx, verdict);
    } finally {
      setVerdictBusy(false);
    }
  };

  /**
   * Điều phối luồng Gợi ý 2 giai đoạn từ backend: giai đoạn 1 tô sáng các thẻ manh mối liên quan,
   * giai đoạn 2 chỉ rõ ô nghi phạm mục tiêu, lần nhấn tiếp theo xóa gợi ý.
   */
  const handleHintAction = async () => {
    if (offlineMode || solved || hintBusy || autoSolving) return;
    if (hint?.phase === 1) {
      setHint({ ...hint, phase: 2 });
      playFeedback("hint", haptics);
      return;
    }
    if (hint?.phase === 2) {
      setHint(null);
      return;
    }

    setHintBusy(true);
    setApiError(null);
    try {
      const res = await backendApi.getHint();
      setSessionDpll((prev) => mergeDpllStats(prev, res.stats));
      if (res.has_hint && res.target_cell) {
        const targetIdx = cellCodeToIndex(res.target_cell, puzzle.width);
        const clueCardIndices = res.supporting_clue_ids
          .map((cid) => cid.replace(/^clue_/, ""))
          .map((cellCode) => cellCodeToIndex(cellCode, puzzle.width))
          .filter((idx) => idx >= 0 && idx < puzzle.cards.length);

        clearSpotlight();
        setHintsUsed((h) => h + 1);
        setHint({
          clueCards: clueCardIndices,
          target: targetIdx,
          phase: 1,
        });
        playFeedback("hint", haptics);
      }
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Failed to get hint");
    } finally {
      setHintBusy(false);
    }
  };

  /**
   * Thực thi một bước giải tự động có hoạt ảnh theo đúng trình tự Gợi ý:
   * 1) Tô sáng các thẻ manh mối hỗ trợ (giai đoạn 1)
   * 2) Tô sáng nghi phạm mục tiêu (giai đoạn 2)
   * 3) Gọi `autoStep` trên Python backend, lật thẻ kèm dấu tích xanh và ghi lại trace suy luận.
   *
   * @param phaseDelayMs Thời gian chờ giữa các giai đoạn tô sáng (ms).
   * @param postFlipMs Thời gian nghỉ sau khi lật thẻ trước khi sang bước kế tiếp (ms).
   * @returns `true` nếu vừa hoàn thành một bước hợp lệ và có thể tiếp tục giải tự động.
   */
  const runAnimatedDeductionStep = useCallback(
    async (phaseDelayMs: number, postFlipMs: number): Promise<boolean> => {
      clearSpotlight();

      // Stage 1 & 2 preview from Python HintService
      const hintRes = await backendApi.getHint();
      setSessionDpll((prev) => mergeDpllStats(prev, hintRes.stats));
      if (autoSolveCancelRef.current) return false;

      if (hintRes.has_hint && hintRes.target_cell) {
        const previewTargetIdx = cellCodeToIndex(
          hintRes.target_cell,
          puzzle.width
        );
        const clueCardIndices = hintRes.supporting_clue_ids
          .map((cid) => cid.replace(/^clue_/, ""))
          .map((cellCode) => cellCodeToIndex(cellCode, puzzle.width))
          .filter((idx) => idx >= 0 && idx < puzzle.cards.length);

        setHint({
          clueCards: clueCardIndices,
          target: previewTargetIdx,
          phase: 1,
        });
        await sleep(phaseDelayMs);
        if (autoSolveCancelRef.current) {
          setHint(null);
          return false;
        }

        setHint({
          clueCards: clueCardIndices,
          target: previewTargetIdx,
          phase: 2,
        });
        playFeedback("hint", haptics);
        await sleep(phaseDelayMs);
        if (autoSolveCancelRef.current) {
          setHint(null);
          return false;
        }
      }

      // Stage 3: Execute DeductionRunner.step_once() on backend and flip card with checkmark tick
      const res = await backendApi.autoStep();
      setHint(null);
      setKbSummary(res.kb_summary);
      setRevealed(snapshotToRevealed(res, puzzle.width));

      if (res.step) {
        const step = res.step;
        const flippedIdx = cellCodeToIndex(step.target_cell, puzzle.width);
        setSessionDpll((prev) => mergeDpllStats(prev, step.step_stats));
        setTraces((prev) => [...prev, step]);
        triggerFlipTick(flippedIdx);
        playFeedback(res.is_solved ? "win" : "flip", haptics);
      }

      if (res.is_solved) {
        setSolved(true);
        recordWinStats();
        await sleep(500);
        if (!autoSolveCancelRef.current) {
          setWinOpen(true);
        }
        return false;
      }

      if (res.step) {
        await sleep(postFlipMs);
      }
      return Boolean(res.step) && !autoSolveCancelRef.current;
    },
    [clearSpotlight, haptics, puzzle.cards.length, puzzle.width, recordWinStats, triggerFlipTick]
  );

  // Thực thi đúng một bước suy luận tự động có hoạt ảnh thông qua backend.
  const handleAutoStep = async () => {
    if (offlineMode || solved || autoBusy || autoSolving) return;
    autoSolveCancelRef.current = false;
    setAutoBusy(true);
    setApiError(null);
    try {
      await runAnimatedDeductionStep(380, 240);
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Auto-step failed");
      setHint(null);
    } finally {
      setAutoBusy(false);
    }
  };

  // Bắt đầu hoặc dừng vòng lặp giải tự động toàn bộ bàn chơi từng bước trên backend.
  const handleAutoSolve = async () => {
    if (offlineMode) return;
    if (autoSolving) {
      autoSolveCancelRef.current = true;
      setAutoSolving(false);
      setHint(null);
      return;
    }
    if (solved || autoBusy) return;

    autoSolveCancelRef.current = false;
    setAutoSolving(true);
    setAutoBusy(true);
    setApiError(null);

    try {
      while (!autoSolveCancelRef.current) {
        const shouldContinue = await runAnimatedDeductionStep(420, 520);
        if (!shouldContinue) break;
      }
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Auto-solve failed");
      setHint(null);
    } finally {
      setAutoSolving(false);
      setAutoBusy(false);
    }
  };

  // Gọi API kiểm toán tính duy nhất nghiệm và xác minh ngữ nghĩa cho bàn chơi hiện tại.
  const handleAuditUniqueness = async () => {
    if (offlineMode || auditing) return;
    setAuditing(true);
    setApiError(null);
    try {
      const report = await backendApi.auditUniqueness();
      setAuditReport(report);
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Audit failed");
    } finally {
      setAuditing(false);
    }
  };

  // Gửi yêu cầu lưu màn chơi hiện tại thành tệp JSON trong thư mục `resources/levels/`.
  const handleSaveLevel = async () => {
    if (offlineMode) return;
    setApiError(null);
    try {
      const res = await backendApi.saveLevel();
      setSavedFilename(res.filename);
      window.setTimeout(() => setSavedFilename(null), 2600);
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Failed to save level");
    }
  };

  const triggerCopiedToast = () => {
    setCopiedBanner(true);
    window.setTimeout(() => setCopiedBanner(false), 1800);
  };

  /**
   * Sao chép URL chứa tham số `level` và `seed` của bàn chơi hiện tại vào clipboard.
   *
   * @returns `true` nếu sao chép thành công, ngược lại `false`.
   */
  const copyScenarioUrl = async (): Promise<boolean> => {
    const shareUrl =
      typeof window !== "undefined"
        ? `${window.location.origin}${window.location.pathname}?level=${puzzle.level}&seed=${puzzle.seed}`
        : `?level=${puzzle.level}&seed=${puzzle.seed}`;

    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(shareUrl);
        return true;
      }
    } catch {
      // Clipboard may be unavailable
    }
    return false;
  };

  // Đặt lại toàn bộ tiến độ bàn chơi hiện tại về các ô mở ban đầu (đồng bộ cả backend nếu trực tuyến).
  const handleRestartPuzzle = async () => {
    autoSolveCancelRef.current = true;
    setAutoSolving(false);
    setAutoBusy(false);
    setApiError(null);
    if (offlineMode) {
      setRevealed(buildRevealedMapFromInitial(puzzle));
      setSolved(false);
    } else {
      try {
        const snap = await backendApi.restartPuzzle();
        setRevealed(snapshotToRevealed(snap, puzzle.width));
        setKbSummary(snap.kb_summary);
        setSolved(snap.is_solved);
      } catch {
        setRevealed(buildRevealedMapFromInitial(puzzle));
        setSolved(false);
      }
    }
    setNotes({});
    setDismissed([]);
    setMistakes(0);
    setHintsUsed(0);
    setElapsedSec(0);
    clearSpotlight();
    setHint(null);
    setVerdictCell(null);
    setRejection(null);
    setWinOpen(false);
    setSettingsOpen(false);
    setTraces([]);
    setSessionDpll(EMPTY_DPLL);
    setJustFlippedCells({});
  };

  const handleSwitchLevel = (nextLevel: LevelId) => {
    if (nextLevel === puzzle.level) return;
    void loadOrStartPuzzle(nextLevel, getDailySeed(nextLevel));
  };

  const handleNewRandomGrid = () => {
    void loadOrStartPuzzle(puzzle.level, randomSeed());
  };

  const activeSpotlightGroup = lockedSpotlightGroup;

  // Compute Spotlight / Hint ring styling & faded state across all cells
  const { ringByCell, fadedByCell } = useMemo(() => {
    const rings: Record<number, CardRingStyle> = {};
    const faded: Record<number, boolean> = {};

    if (hint !== null) {
      const highlighted = new Set<number>();
      for (const clueCell of hint.clueCards) {
        highlighted.add(clueCell);
        rings[clueCell] = {
          colors: ["var(--kw-hl-amber)"],
          dashed: true,
          strong: true,
        };
      }
      if (hint.phase === 2) {
        highlighted.add(hint.target);
        rings[hint.target] = {
          colors: ["var(--kw-hl-indigo)"],
          strong: true,
        };
      }
      for (let i = 0; i < puzzle.cards.length; i++) {
        faded[i] = !highlighted.has(i);
      }
      return { ringByCell: rings, fadedByCell: faded };
    }

    if (focusedCell !== null) {
      const clue = puzzle.cards[focusedCell]?.clue;
      if (clue && clue.atom !== "flavor") {
        const allGroups = getSpotlightGroups(puzzle, clue);
        const visibleGroups =
          activeSpotlightGroup !== null && allGroups[activeSpotlightGroup]
            ? [allGroups[activeSpotlightGroup]]
            : allGroups;

        const cellColors = new Map<number, Set<string>>();
        const highlighted = new Set<number>([focusedCell]);

        for (const group of visibleGroups) {
          for (const cell of group.cells) {
            highlighted.add(cell);
            let set = cellColors.get(cell);
            if (!set) {
              set = new Set<string>();
              cellColors.set(cell, set);
            }
            set.add(group.color);
          }
        }

        for (const [cell, colors] of cellColors.entries()) {
          if (cell === focusedCell) continue;
          rings[cell] = {
            colors: Array.from(colors),
            strong: activeSpotlightGroup !== null,
          };
        }

        for (let i = 0; i < puzzle.cards.length; i++) {
          faded[i] = !highlighted.has(i);
        }
      }
    }

    return { ringByCell: rings, fadedByCell: faded };
  }, [hint, focusedCell, puzzle, activeSpotlightGroup]);

  const revealedCount = Object.keys(revealed).length;
  const totalCards = puzzle.cards.length;
  const currentSpec = LEVEL_SPECS[puzzle.level];
  const currentLevelIdx = LEVELS.indexOf(puzzle.level);
  const nextLevel =
    currentLevelIdx >= 0 && currentLevelIdx < LEVELS.length - 1
      ? LEVELS[currentLevelIdx + 1]
      : null;

  const gridMaxWidthClass =
    puzzle.width === 3
      ? "max-w-[390px]"
      : puzzle.width === 4
        ? "max-w-[490px]"
        : "max-w-[560px]";

  const hintLabel =
    hint?.phase === 1
      ? msg.actions.reveal
      : hint?.phase === 2
        ? msg.actions.clear
        : msg.actions.hint;

  const activeVerdictCard =
    verdictCell !== null ? puzzle.cards[verdictCell] : null;

  return (
    <div
      className="min-h-screen bg-[var(--paper)] text-[var(--ink)] transition-colors duration-200"
      onClick={(e) => {
        if (e.target === e.currentTarget && focusedCell !== null) {
          clearSpotlight();
        }
      }}
    >
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-[var(--kw-line)] bg-[var(--paper)]/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-[1160px] flex-wrap items-center justify-between gap-2 px-3 py-2 sm:px-5">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-[var(--kw-line)] bg-[var(--card)] p-1 shadow-[1px_1px_0_0_var(--kw-ink-shadow)]">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/lightning.svg"
                alt="Lightning"
                className="h-5 w-5 object-contain"
              />
            </span>
            <span className="font-serif text-base font-bold tracking-tight sm:text-lg">
              Lightning
            </span>
          </div>

          <nav
            aria-label="Puzzle Levels"
            className="order-3 flex w-full items-center justify-center gap-1.5 sm:order-2 sm:w-auto"
          >
            <span className="hidden text-[10px] font-bold tracking-wider text-[var(--ink2)] md:inline">
              {msg.header.easy}
            </span>
            <div className="inline-flex items-center gap-1 rounded-full border border-[var(--kw-line)] bg-[var(--card)] p-0.5 shadow-[1px_1px_0_0_var(--kw-ink-shadow)]">
              {LEVELS.map((lvl) => {
                const active = puzzle.level === lvl;
                const label = LEVEL_LABELS[lvl];
                return (
                  <button
                    key={lvl}
                    type="button"
                    data-testid={`level-btn-${lvl}`}
                    onClick={() => handleSwitchLevel(lvl)}
                    aria-pressed={active}
                    className={`rounded-full px-2.5 py-1 text-xs font-bold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)] ${
                      active
                        ? "bg-[var(--kw-coral)] text-[var(--on-coral)]"
                        : "text-[var(--ink2)] hover:text-[var(--ink)]"
                    }`}
                  >
                    {label.short}
                  </button>
                );
              })}
            </div>
            <span className="hidden text-[10px] font-bold tracking-wider text-[var(--ink2)] md:inline">
              {msg.header.hard}
            </span>
          </nav>

          <div className="order-2 flex items-center gap-1.5 sm:order-3">
            {showTimer && (
              <span
                data-testid="game-timer"
                className="rounded-md border border-[var(--kw-line)] bg-[var(--card)] px-2 py-1 font-mono text-xs font-bold tabular-nums text-[var(--ink)]"
              >
                {formatElapsed(elapsedSec)}
              </span>
            )}

            <button
              type="button"
              onClick={handleNewRandomGrid}
              disabled={generating}
              data-testid="new-grid-btn"
              title={msg.newGrid}
              className="inline-flex items-center gap-1 rounded-md border border-[var(--kw-line)] bg-[var(--card)] px-2 py-1 text-xs font-bold text-[var(--ink)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)] disabled:opacity-60"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${generating ? "animate-spin" : ""}`}
              />
              <span className="hidden md:inline">{msg.newGrid}</span>
            </button>

            <button
              type="button"
              onClick={() => setLocale((l) => (l === "en" ? "vi" : "en"))}
              data-testid="lang-toggle-btn"
              aria-label={`Switch language (current ${msg.header.language})`}
              className="inline-flex items-center gap-1 rounded-md border border-[var(--kw-line)] bg-[var(--card)] px-2 py-1 text-xs font-bold text-[var(--ink)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)]"
            >
              <Globe className="h-3.5 w-3.5" />
              <span>{msg.header.language}</span>
            </button>

            <button
              type="button"
              onClick={() => setPaused((p) => !p)}
              aria-label={msg.header.pause}
              title={msg.header.pause}
              className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-[var(--kw-line)] bg-[var(--card)] text-[var(--ink)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)]"
            >
              {paused ? (
                <Play className="h-3.5 w-3.5" />
              ) : (
                <Pause className="h-3.5 w-3.5" />
              )}
            </button>

            <button
              type="button"
              onClick={() => setHowToOpen(true)}
              aria-label={msg.header.help}
              title={msg.header.help}
              className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-[var(--kw-line)] bg-[var(--card)] text-[var(--ink)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)]"
            >
              <HelpCircle className="h-3.5 w-3.5" />
            </button>

            <button
              type="button"
              onClick={() => setStatsOpen(true)}
              aria-label={msg.header.stats}
              title={msg.header.stats}
              className="hidden h-7 w-7 items-center justify-center rounded-md border border-[var(--kw-line)] bg-[var(--card)] text-[var(--ink)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)] sm:inline-flex"
            >
              <BarChart3 className="h-3.5 w-3.5" />
            </button>

            <button
              type="button"
              onClick={() => setSettingsOpen(true)}
              data-testid="settings-btn"
              aria-label={msg.header.settings}
              title={msg.header.settings}
              className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-[var(--kw-line)] bg-[var(--card)] text-[var(--ink)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)]"
            >
              <MoreHorizontal className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </header>

      {/* Offline Mode / Backend Connectivity Banner */}
      {offlineMode ? (
        <div className="mx-auto mt-3 max-w-[1100px] px-4">
          <div
            data-testid="offline-mode-banner"
            className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--kw-honeyD)]/60 bg-[color-mix(in_srgb,var(--kw-honey)_10%,var(--card))] px-4 py-2 text-xs"
          >
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0 text-[var(--kw-honey)]" />
              <span className="font-semibold text-[var(--ink)]">
                {locale === "vi"
                  ? "Chế độ chơi độc lập (Offline) — Đang khóa Gợi ý / Tự động giải / Kiểm toán / Lưu màn do chưa kết nối Python DPLL Backend."
                  : "Offline Play Mode — Hint, Auto Solve, Audit, and Save are disabled until the Python DPLL Backend is running."}
              </span>
            </div>
            <button
              type="button"
              onClick={() => void loadOrStartPuzzle(puzzle.level, puzzle.seed)}
              className="cursor-pointer rounded-lg border border-[var(--kw-line)] bg-[var(--card)] px-3 py-1 font-bold hover:bg-[var(--hair)]"
            >
              {locale === "vi" ? "Kết nối lại" : "Reconnect"}
            </button>
          </div>
        </div>
      ) : (
        apiError && (
          <div className="mx-auto mt-3 max-w-[1100px] px-4">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_12%,var(--card))] px-4 py-2.5 text-xs">
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--kw-criminal-shadow)]" />
                <div>
                  <p className="font-bold text-[var(--ink)]">
                    {locale === "vi"
                      ? "Lỗi giao tiếp Python DPLL Backend"
                      : "Python DPLL Backend error"}{" "}
                    ({backendApi.getBaseUrl()})
                  </p>
                  <p className="font-mono text-[11px] text-[var(--ink2)]">
                    {apiError}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => void loadOrStartPuzzle(puzzle.level, puzzle.seed)}
                className="cursor-pointer rounded-lg border border-[var(--kw-line)] bg-[var(--card)] px-3 py-1 font-bold hover:bg-[var(--hair)]"
              >
                {locale === "vi" ? "Kết nối lại" : "Retry"}
              </button>
            </div>
          </div>
        )
      )}

      {/* Main Two-Column Stage */}
      <main
        className="mx-auto grid max-w-[1120px] grid-cols-1 items-start gap-6 px-4 py-5 lg:grid-cols-[315px_1fr] lg:gap-10 lg:py-8"
        onClick={(e) => {
          if (e.target === e.currentTarget && focusedCell !== null) {
            clearSpotlight();
          }
        }}
      >
        {/* Left Brief Panel + Compact Python SAT Solver Stats */}
        <aside className="order-2 space-y-4 lg:sticky lg:top-16 lg:order-1">
          <div className="rounded-[var(--radius)] border border-[var(--kw-line)] bg-[var(--card)]/70 p-4 shadow-[2px_2px_0_0_var(--kw-ink-shadow)] dark:shadow-none lg:p-5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <svg
                  viewBox="0 0 40 28"
                  aria-hidden="true"
                  className="mb-1.5 h-6 w-9 text-[var(--ink)]"
                  fill="none"
                >
                  <path
                    d="M6 21c0-6 6-11 14-11s14 5 14 11"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                  <path
                    d="M2 21h36M12 12l2-7 6 2 6-2 2 7"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                <h1 className="font-serif text-3xl font-bold tracking-tight text-[var(--ink)]">
                  Griductive
                </h1>
              </div>

              <div className="flex flex-col items-end gap-1">
                <span className="rounded-md bg-[var(--kw-coral)] px-2 py-0.5 text-[11px] font-bold text-[var(--on-coral)]">
                  {LEVEL_LABELS[puzzle.level][locale]}
                </span>
                <span className="font-mono text-[10px] font-semibold text-[var(--ink2)]">
                  {msg.seedLabel} #{puzzle.seed}
                </span>
              </div>
            </div>

            <div className="mt-3 flex items-center gap-2">
              <span className="text-[10px] font-bold tracking-widest text-[var(--ink2)]">
                {msg.levelLabel}
              </span>
              <div
                data-testid="level-dots"
                className="flex items-center gap-1"
                aria-hidden="true"
              >
                {Array.from({ length: 8 }).map((_, i) => (
                  <span
                    key={i}
                    data-filled={i < currentSpec.difficulty ? "true" : "false"}
                    className={`h-2 w-2 rounded-full transition-colors duration-300 ${
                      i < currentSpec.difficulty
                        ? "bg-[var(--kw-coral)]"
                        : "bg-[var(--kw-line)]"
                    }`}
                  />
                ))}
              </div>
              <span className="ml-auto font-mono text-[11px] font-bold text-[var(--ink2)]">
                {msg.card.solvedCount(revealedCount, totalCards)}
              </span>
            </div>

            <p className="mt-2.5 text-sm leading-snug text-[var(--ink2)]">
              {msg.subtitle}
            </p>

            <hr className="my-3.5 border-[var(--kw-line)]" />

            <div>
              <h2 className="text-[11px] font-bold tracking-widest text-[var(--ink2)]">
                {msg.howToPlayHeading}
              </h2>
              <p className="mt-1 text-xs font-semibold text-[var(--ink)]">
                {msg.howToPlaySummary}
              </p>

              <ul className="mt-2.5 space-y-2 text-xs text-[var(--ink2)]">
                <li className="flex items-start gap-2">
                  <UserCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--kw-mint)]" />
                  <span>{msg.bullets.call}</span>
                </li>
                <li className="flex items-start gap-2">
                  <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--kw-hl-blue)]" />
                  <span>{msg.bullets.flip}</span>
                </li>
                <li className="flex items-start gap-2">
                  <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--kw-criminal)]" />
                  <span>{msg.bullets.prove}</span>
                </li>
                <li className="flex items-start gap-2">
                  <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--kw-hl-amber)]" />
                  <span>{msg.bullets.tools}</span>
                </li>
              </ul>
            </div>
          </div>

          {/* Python DPLL & CNF Solver Inspector */}
          <div className="rounded-[var(--radius)] border border-[var(--kw-line)] bg-[var(--card)]/70 p-3.5 text-xs shadow-[2px_2px_0_0_var(--kw-ink-shadow)] dark:shadow-none">
            <div className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 font-mono text-[10.5px] font-bold tracking-wider uppercase text-[var(--ink)]">
                <Cpu className="h-3.5 w-3.5 text-[var(--kw-coral)]" />
                Python DPLL Solver
                {offlineMode && (
                  <span
                    data-testid="offline-badge"
                    className="rounded bg-[color-mix(in_srgb,var(--kw-honey)_20%,transparent)] px-1.5 py-0.5 text-[9px] text-[var(--kw-honey)]"
                  >
                    OFFLINE
                  </span>
                )}
              </span>
              <button
                type="button"
                disabled={auditing || offlineMode}
                title={
                  offlineMode
                    ? locale === "vi"
                      ? "Cần kết nối Python DPLL Backend"
                      : "Requires Python DPLL Backend"
                    : undefined
                }
                onClick={() => void handleAuditUniqueness()}
                data-testid="audit-btn"
                className="inline-flex items-center gap-1 rounded border border-[var(--kw-line)] bg-[var(--paper)] px-2 py-0.5 font-mono text-[10px] font-bold hover:bg-[var(--hair)] disabled:cursor-not-allowed disabled:opacity-45"
              >
                <ShieldCheck className="h-3 w-3 text-[var(--kw-mint)]" />
                {auditing
                  ? "..."
                  : locale === "vi"
                    ? "Kiểm toán"
                    : "Audit Unique"}
              </button>
            </div>

            <div className="mt-2 grid grid-cols-3 gap-1.5 text-center font-mono text-[10px]">
              <div className="rounded border border-[var(--kw-line)] bg-[var(--paper)]/60 py-1">
                <p className="text-xs font-bold text-[var(--ink)]">
                  {kbSummary.num_primary_vars}/{kbSummary.num_aux_vars}
                </p>
                <p className="text-[var(--ink2)]">Vars P/A</p>
              </div>
              <div className="rounded border border-[var(--kw-line)] bg-[var(--paper)]/60 py-1">
                <p className="text-xs font-bold text-[var(--ink)]">
                  {kbSummary.num_clauses}
                </p>
                <p className="text-[var(--ink2)]">Clauses</p>
              </div>
              <div className="rounded border border-[var(--kw-line)] bg-[var(--paper)]/60 py-1">
                <p className="text-xs font-bold text-[var(--ink)]">
                  {sessionDpll.sat_calls}
                </p>
                <p className="text-[var(--ink2)]">SAT Calls</p>
              </div>
            </div>

            <div className="mt-1.5 flex items-center justify-between font-mono text-[10px] text-[var(--ink2)]">
              <span>
                Dec {sessionDpll.decisions} · Prop {sessionDpll.propagations} ·
                Back {sessionDpll.backtracks}
              </span>
              <span>{sessionDpll.runtime_sec.toFixed(4)}s</span>
            </div>

            {auditReport && (
              <div
                data-testid="audit-badge"
                className={`mt-2 rounded border px-2 py-1 font-mono text-[10px] ${
                  auditReport.is_unique && auditReport.semantic_verified
                    ? "border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_14%,var(--card))]"
                    : "border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_14%,var(--card))]"
                }`}
              >
                Unique: {String(auditReport.is_unique)} · Semantic:{" "}
                {String(auditReport.semantic_verified)}
              </div>
            )}

            {traces.length > 0 && (
              <div className="mt-2.5">
                <p className="mb-1 flex items-center gap-1 font-mono text-[10px] font-bold uppercase text-[var(--ink2)]">
                  <Activity className="h-3 w-3" />
                  {locale === "vi"
                    ? `Vết suy luận (${traces.length})`
                    : `Trace (${traces.length} steps)`}
                </p>
                <div className="max-h-28 space-y-1 overflow-y-auto pr-1 font-mono text-[10px]">
                  {traces.map((t, i) => (
                    <div
                      key={i}
                      className="flex items-center justify-between rounded border border-[var(--hair)] bg-[var(--paper)]/50 px-2 py-0.5"
                    >
                      <span>
                        #{t.step_number} <b>{t.target_cell}</b>
                      </span>
                      <span
                        className={
                          t.verdict === "CRIMINAL"
                            ? "font-bold text-[var(--kw-criminal-shadow)]"
                            : "font-bold text-[var(--kw-mint-shadow)]"
                        }
                      >
                        {t.verdict}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </aside>

        {/* Right Board Stage */}
        <section
          aria-label="Suspect Grid"
          className="order-1 flex flex-col items-center lg:order-2"
          onClick={(e) => {
            if (e.target === e.currentTarget && focusedCell !== null) {
              clearSpotlight();
            }
          }}
        >
          <div
            data-testid="puzzle-grid"
            className={`relative grid w-full gap-2 sm:gap-3 ${gridMaxWidthClass}`}
            style={{
              gridTemplateColumns: `repeat(${puzzle.width}, minmax(0, 1fr))`,
            }}
          >
            {generating && (
              <div className="absolute inset-0 z-20 flex items-center justify-center rounded-[var(--radius)] bg-[var(--paper)]/70 backdrop-blur-[2px]">
                <span className="rounded-lg border border-[var(--kw-line)] bg-[var(--card)] px-3 py-1.5 text-xs font-bold text-[var(--ink)] shadow-sm">
                  {msg.generating}
                </span>
              </div>
            )}

            {puzzle.cards.map((card, idx) => {
              const code = positionCode(idx, puzzle.width);
              const clueSegments = formatClueSegments(
                puzzle,
                card.clue,
                locale
              );
              const isFlavor = card.clue.atom === "flavor";
              return (
                <SuspectCard
                  key={`${puzzle.seed}-${idx}`}
                  index={idx}
                  name={card.name}
                  profession={card.profession}
                  gender={card.gender}
                  code={code}
                  locale={locale}
                  revealedTrait={revealed[idx]}
                  clueSegments={clueSegments}
                  isFlavor={isFlavor}
                  mark={notes[idx]}
                  markMode={markMode}
                  faded={Boolean(fadedByCell[idx])}
                  focused={focusedCell === idx}
                  dismissed={dismissed.includes(idx)}
                  shaking={shakingCell === idx}
                  justFlipped={Boolean(justFlippedCells[idx])}
                  activeGroupIndex={
                    focusedCell === idx ? activeSpotlightGroup : null
                  }
                  ring={ringByCell[idx]}
                  compact={puzzle.width >= 5}
                  onClick={() => handleCardClick(idx)}
                  onToggleDismiss={() => handleToggleDismiss(idx)}
                  onToggleGroup={(gIdx) =>
                    setLockedSpotlightGroup((prev) =>
                      prev === gIdx ? null : gIdx
                    )
                  }
                />
              );
            })}
          </div>

          {/* Bottom Action Bar */}
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
            <button
              type="button"
              data-testid="mark-mode-btn"
              aria-pressed={markMode}
              onClick={() => setMarkMode((m) => !m)}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)] ${
                markMode
                  ? "border-[var(--kw-coral)] bg-[var(--kw-coral)] text-[var(--on-coral)] shadow-[2px_2px_0_0_var(--kw-ink-shadow)]"
                  : "border-[var(--kw-line)] bg-[var(--card)] text-[var(--ink)] shadow-[2px_2px_0_0_var(--kw-ink-shadow)] hover:bg-[var(--hair)]"
              }`}
            >
              <Bookmark className="h-3.5 w-3.5" />
              <span>{msg.actions.mark}</span>
            </button>

            <button
              type="button"
              data-testid="hint-btn"
              disabled={offlineMode || solved || hintBusy || autoSolving}
              title={
                offlineMode
                  ? locale === "vi"
                    ? "Cần kết nối Python DPLL Backend"
                    : "Requires Python DPLL Backend"
                  : undefined
              }
              onClick={() => void handleHintAction()}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)] disabled:cursor-not-allowed disabled:opacity-45 ${
                hint !== null
                  ? "border-[var(--kw-hl-amber)] bg-[var(--kw-hl-amber)] text-[#1c1614] shadow-[2px_2px_0_0_var(--kw-ink-shadow)]"
                  : "border-[var(--kw-line)] bg-[var(--card)] text-[var(--ink)] shadow-[2px_2px_0_0_var(--kw-ink-shadow)] hover:bg-[var(--hair)]"
              }`}
            >
              <Lightbulb className="h-3.5 w-3.5" />
              <span>{hintLabel}</span>
            </button>

            <button
              type="button"
              data-testid="auto-step-btn"
              disabled={offlineMode || solved || autoBusy || autoSolving}
              title={
                offlineMode
                  ? locale === "vi"
                    ? "Cần kết nối Python DPLL Backend"
                    : "Requires Python DPLL Backend"
                  : undefined
              }
              onClick={() => void handleAutoStep()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--kw-line)] bg-[var(--card)] px-3 py-2 text-xs font-bold text-[var(--ink)] shadow-[2px_2px_0_0_var(--kw-ink-shadow)] transition-colors hover:bg-[var(--hair)] disabled:cursor-not-allowed disabled:opacity-45"
            >
              <StepForward className="h-3.5 w-3.5 text-[var(--kw-hl-blue)]" />
              <span>{locale === "vi" ? "Giải 1 bước" : "Auto Step"}</span>
            </button>

            <button
              type="button"
              data-testid="auto-solve-btn"
              disabled={offlineMode || solved || (autoBusy && !autoSolving)}
              title={
                offlineMode
                  ? locale === "vi"
                    ? "Cần kết nối Python DPLL Backend"
                    : "Requires Python DPLL Backend"
                  : undefined
              }
              onClick={() => void handleAutoSolve()}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-bold shadow-[2px_2px_0_0_var(--kw-ink-shadow)] transition-colors disabled:cursor-not-allowed disabled:opacity-45 ${
                autoSolving
                  ? "border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_22%,var(--card))] text-[var(--ink)]"
                  : "border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_18%,var(--card))] text-[var(--ink)] hover:brightness-110"
              }`}
            >
              {autoSolving ? (
                <>
                  <Square className="h-3 w-3 fill-current text-[var(--kw-criminal-shadow)]" />
                  <span>{locale === "vi" ? "Dừng" : "Stop"}</span>
                </>
              ) : (
                <>
                  <FastForward className="h-3.5 w-3.5 text-[var(--kw-mint-shadow)]" />
                  <span>{locale === "vi" ? "Tự động giải" : "Auto Solve"}</span>
                </>
              )}
            </button>

            <button
              type="button"
              data-testid="share-scenario-btn"
              onClick={async () => {
                const ok = await copyScenarioUrl();
                if (ok) triggerCopiedToast();
              }}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--kw-line)] bg-[var(--card)] px-3 py-2 text-xs font-bold text-[var(--ink)] shadow-[2px_2px_0_0_var(--kw-ink-shadow)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)]"
            >
              {copiedBanner ? (
                <Check className="h-3.5 w-3.5 text-[var(--kw-mint)]" />
              ) : (
                <Share2 className="h-3.5 w-3.5" />
              )}
              <span>
                {copiedBanner ? msg.actions.copied : msg.actions.shareScenario}
              </span>
            </button>

            <button
              type="button"
              data-testid="save-level-btn"
              disabled={offlineMode}
              onClick={() => void handleSaveLevel()}
              title={
                offlineMode
                  ? locale === "vi"
                    ? "Cần kết nối Python DPLL Backend"
                    : "Requires Python DPLL Backend"
                  : locale === "vi"
                    ? "Lưu bàn hiện tại vào resources/levels/"
                    : "Save level JSON to resources/levels/"
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--kw-line)] bg-[var(--card)] px-3 py-2 text-xs font-bold text-[var(--ink)] shadow-[2px_2px_0_0_var(--kw-ink-shadow)] transition-colors hover:bg-[var(--hair)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)] disabled:cursor-not-allowed disabled:opacity-45"
            >
              {savedFilename ? (
                <Check className="h-3.5 w-3.5 text-[var(--kw-mint)]" />
              ) : (
                <Save className="h-3.5 w-3.5 text-[var(--kw-coral)]" />
              )}
              <span>
                {savedFilename
                  ? locale === "vi"
                    ? `Đã lưu ${savedFilename}`
                    : `Saved ${savedFilename}`
                  : locale === "vi"
                    ? "Lưu màn"
                    : "Save"}
              </span>
            </button>
          </div>
        </section>
      </main>

      {/* Dialogs & Overlays */}
      <VerdictDialog
        open={verdictCell !== null && activeVerdictCard !== null}
        name={activeVerdictCard?.name ?? ""}
        gender={activeVerdictCard?.gender ?? "female"}
        code={
          verdictCell !== null ? positionCode(verdictCell, puzzle.width) : ""
        }
        profession={activeVerdictCard?.profession ?? "Chef"}
        locale={locale}
        msg={msg}
        busy={verdictBusy}
        onDecide={(v) => void handleVerdictDecision(v)}
        onClose={() => {
          if (!verdictBusy) setVerdictCell(null);
        }}
      />

      <RejectionDialog
        open={rejection !== null}
        reason={rejection?.reason ?? "not-provable"}
        name={rejection?.name ?? ""}
        verdict={rejection?.verdict ?? "innocent"}
        locale={locale}
        msg={msg}
        onShare={copyScenarioUrl}
        onClose={() => setRejection(null)}
      />

      <PauseModal
        open={paused}
        elapsedFormatted={formatElapsed(elapsedSec)}
        msg={msg}
        onResume={() => setPaused(false)}
      />

      <TutorialModal
        open={tutorialOpen}
        msg={msg}
        onClose={markTutorialDone}
      />

      <HowToPlayModal
        open={howToOpen}
        locale={locale}
        msg={msg}
        onReplayTutorial={() => {
          setHowToOpen(false);
          setTutorialOpen(true);
        }}
        onClose={() => setHowToOpen(false)}
      />

      <SettingsModal
        open={settingsOpen}
        msg={msg}
        showTimer={showTimer}
        darkTheme={darkTheme}
        haptics={haptics}
        locale={locale}
        onToggleTimer={() => setShowTimer((t) => !t)}
        onToggleTheme={() => setDarkTheme((d) => !d)}
        onToggleHaptics={() => setHaptics((h) => !h)}
        onToggleLocale={() => setLocale((l) => (l === "en" ? "vi" : "en"))}
        onShare={copyScenarioUrl}
        onOpenStats={() => {
          setSettingsOpen(false);
          setStatsOpen(true);
        }}
        onRestart={() => void handleRestartPuzzle()}
        onClose={() => setSettingsOpen(false)}
      />

      <StatsModal
        open={statsOpen}
        msg={msg}
        locale={locale}
        stats={stats}
        onClose={() => setStatsOpen(false)}
      />

      <WinModal
        open={winOpen}
        msg={msg}
        elapsedFormatted={formatElapsed(elapsedSec)}
        mistakes={mistakes}
        hintsUsed={hintsUsed}
        hasNextLevel={nextLevel !== null}
        onNewGrid={handleNewRandomGrid}
        onNextLevel={() => {
          if (nextLevel) {
            void loadOrStartPuzzle(nextLevel, getDailySeed(nextLevel));
          }
        }}
        onClose={() => setWinOpen(false)}
      />
    </div>
  );
}
