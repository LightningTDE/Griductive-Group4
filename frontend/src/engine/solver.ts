/**
 * Bộ giải suy luận ràng buộc phía client (backtracking có giới hạn ngân sách nút),
 * hỗ trợ kiểm tra ô bị ép (forced cell), xác thực phán quyết (cả chế độ ẩn thông tin),
 * tìm lõi gợi ý tối giản, đếm số nghiệm và kiểm tra khả năng giải tuần tự không cần đoán.
 */
import { cluePossible, clueScope, evaluateClue, traitToVal } from "./clues";
import type {
  ClueAtom,
  GriductivePuzzle,
  HintResult,
  Trait,
  ValidationOutcome,
} from "./types";

// Tùy chọn điều khiển quá trình tìm kiếm nghiệm trong `solveWithBudget`.
export interface SolveOptions {
  // Số nghiệm tối đa cần tìm trước khi dừng sớm (mặc định không giới hạn).
  maxSolutions?: number;
  // Giới hạn số nút tìm kiếm tối đa để tránh treo luồng.
  nodeBudget?: number;
  // Hàm gọi lại mỗi khi tìm được một nghiệm hợp lệ; trả về `false` để dừng sớm.
  onSolution?: (assignment: Int8Array) => boolean | void;
}

// Kết quả trả về từ bộ giải tìm kiếm có ngân sách nút.
export interface SolveResult {
  // Số nghiệm hợp lệ tìm thấy trong phạm vi tìm kiếm.
  solutionCount: number;
  // `true` nếu không gian tìm kiếm đã duyệt xong mà không vượt quá `nodeBudget`.
  complete: boolean;
  // Tổng số nút nhánh đã duyệt.
  nodesVisited: number;
}

/**
 * Xây dựng mảng trạng thái ban đầu (`-1` = chưa biết, `0` = vô tội, `1` = tội phạm)
 * từ danh sách các ô đã được mở.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param revealedIndices Danh sách chỉ số ô đã tiết lộ.
 * @returns Mảng `Int8Array` lưu trạng thái đã biết của lưới.
 */
export function buildInitialState(
  puzzle: GriductivePuzzle,
  revealedIndices: number[]
): Int8Array {
  const size = puzzle.width * puzzle.height;
  const state = new Int8Array(size).fill(-1);
  for (const idx of revealedIndices) {
    state[idx] = traitToVal(puzzle.traits[idx]);
  }
  return state;
}

/**
 * Trích xuất danh sách các manh mối logic đang có hiệu lực (bỏ qua câu thoại `flavor`)
 * từ tập các thẻ đã lật.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param revealedIndices Danh sách chỉ số các thẻ đã lật.
 * @returns Mảng `ClueAtom` đang hoạt động.
 */
export function extractActiveClues(
  puzzle: GriductivePuzzle,
  revealedIndices: number[]
): ClueAtom[] {
  const clues: ClueAtom[] = [];
  for (const idx of revealedIndices) {
    const clue = puzzle.cards[idx]?.clue;
    if (clue && clue.atom !== "flavor") {
      clues.push(clue);
    }
  }
  return clues;
}

/**
 * Tìm kiếm các phép gán hợp lệ thỏa mãn tập manh mối bằng quay lui theo bậc ràng buộc giảm dần.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clues Tập manh mối logic cần thỏa mãn.
 * @param initialState Trạng thái gán ban đầu (`-1`, `0`, `1`).
 * @param options Cấu hình giới hạn nghiệm, ngân sách nút và callback nhận nghiệm.
 * @returns Thống kê số nghiệm, cờ hoàn tất và số nút đã duyệt.
 */
export function solveWithBudget(
  puzzle: GriductivePuzzle,
  clues: ClueAtom[],
  initialState: Int8Array,
  options: SolveOptions = {}
): SolveResult {
  const maxSolutions = options.maxSolutions ?? Infinity;
  const nodeBudget = options.nodeBudget ?? 2_000_000;
  const size = puzzle.width * puzzle.height;

  // Map each cell to clues whose scope includes it
  const cellClues: ClueAtom[][] = Array.from({ length: size }, () => []);
  for (const clue of clues) {
    const scope = clueScope(puzzle, clue);
    for (const c of scope) {
      if (c >= 0 && c < size) cellClues[c].push(clue);
    }
  }

  // Initial clue check
  const state = Int8Array.from(initialState);
  for (const clue of clues) {
    if (!cluePossible(puzzle, clue, state, false)) {
      return { solutionCount: 0, complete: true, nodesVisited: 0 };
    }
  }

  // Order unassigned cells by constraint degree descending
  const order: number[] = [];
  for (let i = 0; i < size; i++) {
    if (state[i] === -1) order.push(i);
  }
  order.sort((a, b) => cellClues[b].length - cellClues[a].length);

  let solutionCount = 0;
  let nodesVisited = 0;
  let aborted = false;
  let stopEarly = false;

  /**
   * Kiểm tra nhanh toàn bộ manh mối bị ảnh hưởng sau khi gán giá trị cho một ô.
   *
   * @param cell Chỉ số ô vừa được gán giá trị.
   * @returns `true` nếu mọi manh mối liên quan vẫn còn khả năng thỏa mãn.
   */
  function checkAffected(cell: number): boolean {
    const list = cellClues[cell];
    for (let i = 0; i < list.length; i++) {
      if (!cluePossible(puzzle, list[i], state, false)) return false;
    }
    return true;
  }

  /**
   * Hàm đệ quy quay lui gán thử giá trị `0` và `1` cho từng ô chưa biết theo thứ tự `order`.
   *
   * @param pos Vị trí hiện tại trong mảng `order`.
   */
  function backtrack(pos: number): void {
    if (aborted || stopEarly) return;
    if (nodesVisited >= nodeBudget) {
      aborted = true;
      return;
    }

    if (pos === order.length) {
      for (let i = 0; i < clues.length; i++) {
        if (!evaluateClue(puzzle, clues[i], state)) return;
      }
      solutionCount++;
      const keepGoing = options.onSolution?.(state);
      if (keepGoing === false || solutionCount >= maxSolutions) {
        stopEarly = true;
      }
      return;
    }

    const cell = order[pos];
    for (let val = 0; val <= 1; val++) {
      nodesVisited++;
      state[cell] = val;
      if (checkAffected(cell)) {
        backtrack(pos + 1);
      }
      state[cell] = -1;
      if (aborted || stopEarly) return;
    }
  }

  backtrack(0);
  return { solutionCount, complete: !aborted, nodesVisited };
}

/**
 * Kiểm tra một ô chưa mở có bị ép chắc chắn vào trạng thái đúng của nó bằng phản chứng hay không.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clues Tập manh mối đang hoạt động.
 * @param baseState Mảng trạng thái hiện tại.
 * @param cell Chỉ số ô cần kiểm tra.
 * @param nodeBudget Ngân sách nút tối đa cho phép kiểm tra phản chứng.
 * @returns `true` nếu giả định trạng thái ngược lại dẫn đến vô nghiệm.
 */
export function isCellForced(
  puzzle: GriductivePuzzle,
  clues: ClueAtom[],
  baseState: Int8Array,
  cell: number,
  nodeBudget = 2_000_000
): boolean {
  if (baseState[cell] !== -1) return false;
  const opposite = puzzle.traits[cell] === "criminal" ? 0 : 1;
  const testState = Int8Array.from(baseState);
  testState[cell] = opposite;
  const res = solveWithBudget(puzzle, clues, testState, {
    maxSolutions: 1,
    nodeBudget,
  });
  return res.complete && res.solutionCount === 0;
}

/**
 * Tìm toàn bộ các ô chưa mở đang bị ép giá trị duy nhất bởi tập manh mối hiện có.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clues Tập manh mối đang hoạt động.
 * @param baseState Mảng trạng thái hiện tại.
 * @param nodeBudgetPerCell Ngân sách nút tối đa cho mỗi ô khi thử phản chứng.
 * @returns Danh sách chỉ số các ô bị ép suy luận được.
 */
export function findAllForcedCells(
  puzzle: GriductivePuzzle,
  clues: ClueAtom[],
  baseState: Int8Array,
  nodeBudgetPerCell = 200_000
): number[] {
  const size = puzzle.width * puzzle.height;
  // Fast check: grab one valid solution first; only cells matching that solution can be forced,
  // and testing opposite tells us immediately whether they are forced!
  let sample: Int8Array | null = null;
  const first = solveWithBudget(puzzle, clues, baseState, {
    maxSolutions: 1,
    nodeBudget: 1_000_000,
    onSolution: (sol) => {
      sample = Int8Array.from(sol);
    },
  });
  if (!first.complete || first.solutionCount === 0 || !sample) return [];

  const forced: number[] = [];
  for (let i = 0; i < size; i++) {
    if (baseState[i] !== -1) continue;
    const opposite = sample[i] === 1 ? 0 : 1;
    const test = Int8Array.from(baseState);
    test[i] = opposite;
    const check = solveWithBudget(puzzle, clues, test, {
      maxSolutions: 1,
      nodeBudget: nodeBudgetPerCell,
    });
    if (check.complete && check.solutionCount === 0) {
      forced.push(i);
    }
  }
  return forced;
}

/**
 * Kiểm định phán quyết của người chơi đối với một ô mục tiêu dựa trên tập ô đã mở.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param revealedIndices Danh sách chỉ số ô đã tiết lộ.
 * @param targetCell Chỉ số ô mục tiêu được phán quyết.
 * @param chosenVerdict Phán quyết người chơi chọn (`criminal` hoặc `innocent`).
 * @returns Kết quả `forced-correct`, `ruled-out` hoặc `not-provable`.
 */
export function validateVerdict(
  puzzle: GriductivePuzzle,
  revealedIndices: number[],
  targetCell: number,
  chosenVerdict: Trait
): ValidationOutcome {
  const baseState = buildInitialState(puzzle, revealedIndices);
  const clues = extractActiveClues(puzzle, revealedIndices);
  const forced = isCellForced(puzzle, clues, baseState, targetCell, 2_000_000);
  const trueTrait = puzzle.traits[targetCell];

  if (chosenVerdict === trueTrait) {
    return forced ? { status: "forced-correct" } : { status: "not-provable" };
  }
  return forced ? { status: "ruled-out" } : { status: "not-provable" };
}

/**
 * Kiểm định phán quyết tuân thủ tuyệt đối nguyên tắc ẩn thông tin cho chế độ chơi độc lập (Offline).
 * Chỉ sử dụng các trạng thái và lời khai đã công khai trong `revealedMap`, tuyệt đối không đọc
 * `puzzle.traits` hay lời khai của thẻ chưa lật, và kiểm chứng suy luận bằng phản chứng hai chiều
 * (`criminal` và `innocent`).
 *
 * @param puzzle Dữ liệu cấu trúc bàn chơi và nội dung lời khai trên thẻ.
 * @param revealedMap Bản đồ chỉ số ô sang trạng thái đã được mở công khai.
 * @param targetCell Chỉ số ô nghi phạm đang được phán quyết.
 * @param chosenVerdict Phán quyết người chơi đề xuất.
 * @returns Kết quả `forced-correct`, `ruled-out` hoặc `not-provable`.
 */
export function validateVerdictPublicOnly(
  puzzle: GriductivePuzzle,
  revealedMap: Record<number, Trait>,
  targetCell: number,
  chosenVerdict: Trait
): ValidationOutcome {
  if (targetCell < 0 || targetCell >= puzzle.width * puzzle.height) {
    return { status: "not-provable" };
  }
  if (revealedMap[targetCell] !== undefined) {
    return { status: "not-provable" };
  }

  const size = puzzle.width * puzzle.height;
  const baseState = new Int8Array(size).fill(-1);
  const revealedIndices: number[] = [];

  for (const [key, trait] of Object.entries(revealedMap)) {
    const idx = Number(key);
    if (Number.isInteger(idx) && idx >= 0 && idx < size && (trait === "criminal" || trait === "innocent")) {
      baseState[idx] = traitToVal(trait);
      revealedIndices.push(idx);
    }
  }

  const clues = extractActiveClues(puzzle, revealedIndices);

  const testCrim = Int8Array.from(baseState);
  testCrim[targetCell] = 1;
  const resCrim = solveWithBudget(puzzle, clues, testCrim, {
    maxSolutions: 1,
    nodeBudget: 1_500_000,
  });

  const testInn = Int8Array.from(baseState);
  testInn[targetCell] = 0;
  const resInn = solveWithBudget(puzzle, clues, testInn, {
    maxSolutions: 1,
    nodeBudget: 1_500_000,
  });

  if (!resCrim.complete || !resInn.complete) {
    return { status: "not-provable" };
  }

  const canBeCriminal = resCrim.solutionCount > 0;
  const canBeInnocent = resInn.solutionCount > 0;

  if (canBeCriminal === canBeInnocent) {
    return { status: "not-provable" };
  }

  const forcedTrait: Trait = canBeCriminal ? "criminal" : "innocent";
  return chosenVerdict === forcedTrait
    ? { status: "forced-correct" }
    : { status: "ruled-out" };
}

/**
 * Kiểm tra xem một tập con manh mối có đủ để ép giá trị duy nhất cho `targetCell` hay không.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clues Tập con manh mối cần kiểm tra.
 * @param baseState Mảng trạng thái hiện tại.
 * @param targetCell Chỉ số ô mục tiêu.
 * @returns `true` nếu chỉ đúng một trong hai giá trị `0` hoặc `1` cho ra nghiệm hợp lệ.
 */
function forcesWithClues(
  puzzle: GriductivePuzzle,
  clues: ClueAtom[],
  baseState: Int8Array,
  targetCell: number
): boolean {
  let allowed = -1;
  for (let val = 0; val <= 1; val++) {
    const test = Int8Array.from(baseState);
    test[targetCell] = val;
    const res = solveWithBudget(puzzle, clues, test, {
      maxSolutions: 1,
      nodeBudget: 250_000,
    });
    if (!res.complete) return false;
    if (res.solutionCount > 0) {
      if (allowed !== -1) return false;
      allowed = val;
    }
  }
  return allowed !== -1;
}

/**
 * Tìm một bước gợi ý tối giản gồm tập thẻ manh mối ít nhất đủ để suy ra một ô mục tiêu.
 * Ưu tiên suy luận từ một manh mối đơn lẻ trước, sau đó mới rút gọn tham lam trên tập manh mối.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param revealedIndices Danh sách chỉ số các thẻ đã lật.
 * @returns Đối tượng `HintResult` hoặc `null` nếu hiện không có ô nào bị ép.
 */
export function findHintCore(
  puzzle: GriductivePuzzle,
  revealedIndices: number[]
): HintResult | null {
  const baseState = buildInitialState(puzzle, revealedIndices);
  const clues = extractActiveClues(puzzle, revealedIndices);
  const size = puzzle.width * puzzle.height;

  const forcedTargets: number[] = [];
  for (let i = 0; i < size; i++) {
    if (isCellForced(puzzle, clues, baseState, i, 20_000)) {
      forcedTargets.push(i);
    }
  }
  if (forcedTargets.length === 0) {
    forcedTargets.push(...findAllForcedCells(puzzle, clues, baseState, 500_000));
  }
  if (forcedTargets.length === 0) return null;

  // Prefer single-clue deduction first (cleanest hint for the player)
  for (const cardIdx of revealedIndices) {
    const clue = puzzle.cards[cardIdx]?.clue;
    if (!clue || clue.atom === "flavor") continue;
    for (const target of forcedTargets) {
      if (forcesWithClues(puzzle, [clue], baseState, target)) {
        return { clueCards: [cardIdx], target };
      }
    }
  }

  // Otherwise pick first forced target and greedily prune unnecessary clue cards
  const target = forcedTargets[0];
  let activeCards = revealedIndices.filter((idx) => {
    const c = puzzle.cards[idx]?.clue;
    return !!c && c.atom !== "flavor";
  });

  for (const candidate of [...activeCards]) {
    const without = activeCards.filter((idx) => idx !== candidate);
    const subClues = without.map((idx) => puzzle.cards[idx].clue);
    if (forcesWithClues(puzzle, subClues, baseState, target)) {
      activeCards = without;
    }
  }

  return { clueCards: activeCards, target };
}

/**
 * Đếm số lượng nghiệm thỏa mãn toàn bộ manh mối trên bàn chơi (giới hạn bởi `maxSolutions`).
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param revealedIndices Danh sách chỉ số ô cố định ban đầu.
 * @param maxSolutions Ngưỡng dừng đếm (mặc định 2 để kiểm tra tính duy nhất).
 * @returns Số nghiệm tìm được (tối đa bằng `maxSolutions`).
 */
export function countSolutions(
  puzzle: GriductivePuzzle,
  revealedIndices: number[],
  maxSolutions = 2
): number {
  const baseState = buildInitialState(puzzle, revealedIndices);
  const clues = puzzle.cards
    .map((c) => c.clue)
    .filter((c) => c.atom !== "flavor");
  const res = solveWithBudget(puzzle, clues, baseState, {
    maxSolutions,
    nodeBudget: 2_000_000,
  });
  return res.solutionCount;
}

/**
 * Xác minh một bàn chơi có thể giải hoàn toàn từng bước bằng suy luận thuần túy mà không cần đoán mò.
 *
 * @param puzzle Bàn chơi cần kiểm định.
 * @returns `true` nếu luôn tồn tại ít nhất một ô bị ép cho đến khi mở hết toàn bộ lưới.
 */
export function isStepByStepSolvable(puzzle: GriductivePuzzle): boolean {
  const size = puzzle.width * puzzle.height;
  const revealed = new Set<number>(puzzle.initialReveals);

  while (revealed.size < size) {
    const revList = Array.from(revealed);
    const baseState = buildInitialState(puzzle, revList);
    const clues = extractActiveClues(puzzle, revList);
    const forced = findAllForcedCells(puzzle, clues, baseState, 200_000);
    if (forced.length === 0) return false;
    for (const f of forced) {
      revealed.add(f);
    }
  }
  return true;
}
