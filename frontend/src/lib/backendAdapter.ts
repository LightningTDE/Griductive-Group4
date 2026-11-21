/**
 * Adapter chuyển đổi dữ liệu và HTTP client giao tiếp với Python DPLL Backend.
 * Chuyển đổi cấu trúc `GriductivePuzzle` / `ClueAtom` sang payload JSON cho API
 * và định nghĩa toàn bộ kiểu DTO phản hồi của trò chơi.
 */
import { formatClueText } from "@/engine/clues";
import {
  colLetter,
  getNeighborInDir,
  getUnitCells,
  listGroupUnits,
  positionCode,
} from "@/engine/scopes";
import type {
  ClueAtom,
  GriductivePuzzle,
  Trait,
  UnitScope,
} from "@/engine/types";

// Nhãn phán quyết viết hoa theo quy ước API của backend.
export type ApiVerdict = "CRIMINAL" | "INNOCENT";

// Thống kê hoạt động của bộ giải DPLL SAT trả về từ backend.
export interface DPLLStatsDto {
  // Tổng số lần gọi bộ giải SAT.
  sat_calls: number;
  // Số nhánh quyết định (branching decisions).
  decisions: number;
  // Số phép lan truyền đơn vị (unit propagations).
  propagations: number;
  // Số lần quay lui (backtracks).
  backtracks: number;
  // Thời gian thực thi bộ giải tính bằng giây.
  runtime_sec: number;
}

// Tóm tắt kích thước cơ sở tri thức CNF hiện tại trên backend.
export interface KBSummaryDto {
  // Số biến mệnh đề chính (tương ứng số ô trên lưới).
  num_primary_vars: number;
  // Số biến phụ Tseitin / bộ đếm tuần tự được sinh thêm.
  num_aux_vars: number;
  // Tổng số mệnh đề CNF đang hoạt động trong cơ sở tri thức.
  num_clauses: number;
}

// Thông tin công khai của một thẻ nghi phạm trong snapshot trạng thái từ backend.
export interface PublicCardDto {
  // Mã tọa độ ô (ví dụ `"A1"`).
  cell_id: string;
  // Tên nhân vật.
  name: string;
  // Nghề nghiệp nhân vật.
  profession: string;
  // Cờ cho biết thẻ đã được lật hay chưa.
  is_revealed: boolean;
  // Trạng thái đã được chứng minh, hoặc `null` nếu thẻ chưa mở.
  known_status: ApiVerdict | null;
  // Lời khai đã mở trên thẻ, hoặc `null` nếu chưa được tiết lộ.
  revealed_clue: {
    clue_id: string;
    owner_cell: string;
    clue_type: string;
    display_text: string;
    referenced_cells: string[];
  } | null;
}

// Snapshot trạng thái công khai của bàn chơi do backend trả về.
export interface GameSnapshotDto {
  // Trạng thái lưới và danh sách thẻ công khai.
  state: {
    puzzle_id: string;
    grid_size: number;
    grid_width: number;
    grid_height: number;
    ordered_cells: string[];
    cards: Record<string, PublicCardDto>;
  };
  // Tóm tắt quy mô cơ sở tri thức CNF sau thao tác.
  kb_summary: KBSummaryDto;
  // `true` khi toàn bộ các ô trên lưới đã được giải xong.
  is_solved: boolean;
}

// Phản hồi của endpoint gửi phán quyết người chơi (`/api/game/verdict`).
export interface VerdictResponseDto extends GameSnapshotDto {
  // Kết quả kiểm định logic của phán quyết.
  result: "ACCEPTED" | "NOT_PROVABLE" | "CONTRADICTED" | "INCONSISTENT";
  // Trạng thái bị ép logic (nếu xác định được) của ô mục tiêu.
  forced_status: "CRIMINAL" | "INNOCENT" | "UNKNOWN" | "INCONSISTENT";
  // Thông điệp giải thích ngắn từ backend.
  message: string;
  // Thống kê DPLL của bước kiểm định này.
  stats: DPLLStatsDto;
}

// Phản hồi của endpoint xin gợi ý (`/api/game/hint`).
export interface HintResponseDto {
  // Cho biết hiện có bước gợi ý hợp lệ hay không.
  has_hint: boolean;
  // Mã ô nghi phạm mục tiêu có thể chứng minh tiếp theo.
  target_cell: string | null;
  // Trạng thái suy luận được cho ô mục tiêu.
  inferred_status: ApiVerdict | null;
  // Danh sách `clue_id` của các thẻ manh mối hỗ trợ suy luận.
  supporting_clue_ids: string[];
  // Danh sách mã ô được các manh mối hỗ trợ nhắc tới.
  referenced_cells: string[];
  // Thống kê DPLL khi tìm lõi gợi ý.
  stats: DPLLStatsDto;
}

// Mô tả một bước suy luận trong vết giải tự động (deduction trace).
export interface DeductionTraceStepDto {
  // Số thứ tự bước suy luận (bắt đầu từ 1).
  step_number: number;
  // Danh sách mã manh mối đang hoạt động tại bước này.
  active_clue_ids: string[];
  // Mã ô mục tiêu được chứng minh ở bước này.
  target_cell: string;
  // Danh sách truy vấn SAT đã thực hiện.
  sat_queries: string[];
  // Phán quyết được suy luận ra cho ô mục tiêu.
  verdict: ApiVerdict;
  // Mã manh mối mới được mở sau khi lật ô (nếu có).
  newly_revealed_clue_id: string | null;
  // Thống kê DPLL riêng cho bước suy luận này.
  step_stats: DPLLStatsDto;
}

// Phản hồi của endpoint giải tự động 1 bước (`/api/game/auto-step`).
export interface AutoStepResponseDto extends GameSnapshotDto {
  // Thông tin bước suy luận vừa thực thi, hoặc `null` nếu không thể tiến thêm.
  step: DeductionTraceStepDto | null;
  // Trạng thái kết thúc nếu tiến trình giải dừng lại (`SOLVED`, `STUCK_AMBIGUOUS`, ...).
  terminal_state: "SOLVED" | "STUCK_AMBIGUOUS" | "INCONSISTENT_KB" | "TIMEOUT" | null;
}

// Phản hồi của endpoint giải tự động toàn bàn (`/api/game/auto-solve`).
export interface AutoSolveResponseDto extends GameSnapshotDto {
  // Trạng thái kết thúc của quá trình giải tự động.
  terminal_state: "SOLVED" | "STUCK_AMBIGUOUS" | "INCONSISTENT_KB" | "TIMEOUT";
  // Toàn bộ danh sách các bước suy luận đã thực hiện.
  traces: DeductionTraceStepDto[];
  // Tổng hợp thống kê DPLL cho cả phiên giải.
  total_stats: DPLLStatsDto;
}

// Phản hồi của endpoint kiểm toán tính duy nhất nghiệm (`/api/game/audit`).
export interface AuditResponseDto {
  // Mã định danh bàn chơi được kiểm toán.
  puzzle_id: string;
  // `true` nếu toàn bộ hệ manh mối chỉ có đúng một nghiệm duy nhất.
  is_unique: boolean;
  // `true` nếu hệ manh mối tồn tại ít nhất một nghiệm thỏa mãn.
  has_solution: boolean;
  // `true` nếu nghiệm khớp hoàn toàn với kiểm chứng ngữ nghĩa.
  semantic_verified: boolean;
  // Thống kê DPLL trong quá trình kiểm toán.
  stats: DPLLStatsDto;
}

// Phản hồi của endpoint lưu màn chơi hiện tại ra tệp JSON (`/api/game/save`).
export interface SaveLevelResponseDto {
  // Cờ xác nhận thao tác lưu thành công.
  saved: boolean;
  // Tên tệp JSON đã được ghi.
  filename: string;
  // Đường dẫn đầy đủ của tệp lưu trên máy chủ.
  path: string;
  // Mã bàn chơi đã lưu.
  puzzle_id: string;
}

/**
 * Chuyển đổi nhãn `Trait` nội bộ sang `ApiVerdict` viết hoa của backend.
 *
 * @param t Trạng thái nghi phạm (`"criminal"` hoặc `"innocent"`).
 * @returns `"CRIMINAL"` hoặc `"INNOCENT"`.
 */
function toApiTrait(t: Trait): ApiVerdict {
  return t === "criminal" ? "CRIMINAL" : "INNOCENT";
}

/**
 * Chuyển đổi phạm vi vùng `UnitScope` sang cấu trúc đối tượng region của backend.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param unit Phạm vi vùng cần tuần tự hóa.
 * @returns Đối tượng mô tả region tương thích schema JSON của backend.
 */
function unitToRegion(puzzle: GriductivePuzzle, unit: UnitScope): Record<string, unknown> {
  const code = (idx: number) => positionCode(idx, puzzle.width);
  switch (unit.kind) {
    case "row":
      return { region_type: "ROW", row_index: unit.row };
    case "col":
      return { region_type: "COL", col_letter: colLetter(unit.col - 1) };
    case "neighbor":
      return { region_type: "NEIGHBORS", center_cell: code(unit.person) };
    case "common_neighbors":
      return {
        region_type: "COMMON_NEIGHBORS",
        center_cell: code(unit.a),
        second_cell: code(unit.b),
      };
    case "between":
      return {
        region_type: "BETWEEN",
        center_cell: code(unit.a),
        second_cell: code(unit.b),
      };
    case "corner":
      return { region_type: "CORNERS" };
    case "edge":
      return { region_type: "EDGES" };
    case "profession":
      return { region_type: "PROFESSION", profession: unit.profession };
    case "above":
    case "below":
    case "left":
    case "right":
      return {
        region_type: "DIRECTION",
        center_cell: code(unit.person),
        direction: unit.kind,
      };
  }
}

/**
 * Chuyển đổi một manh mối `ClueAtom` của thẻ `ownerIdx` sang payload JSON cho Python backend.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param ownerIdx Chỉ số ô sở hữu lời khai.
 * @param clue Biểu thức manh mối cần chuyển đổi.
 * @returns Đối tượng JSON mô tả manh mối theo định dạng API backend.
 */
function clueToBackendPayload(
  puzzle: GriductivePuzzle,
  ownerIdx: number,
  clue: ClueAtom
): Record<string, unknown> {
  const code = (idx: number) => positionCode(idx, puzzle.width);
  const ownerCell = code(ownerIdx);
  const clueId = `clue_${ownerCell}`;
  const displayText = formatClueText(puzzle, clue, "en");

  switch (clue.atom) {
    case "flavor":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "FLAVOR",
        display_text: displayText,
      };
    case "has_trait":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "FACT",
        target_cells: [code(clue.person)],
        fact_status: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "same_status":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "SAME",
        target_cells: [code(clue.a), code(clue.b)],
        display_text: displayText,
      };
    case "different_status":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "DIFFERENT",
        target_cells: [code(clue.a), code(clue.b)],
        display_text: displayText,
      };
    case "all_traits_connected_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "CONNECTED",
        region: unitToRegion(puzzle, clue.unit),
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "number_of_traits_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "EXACTLY",
        region: unitToRegion(puzzle, clue.unit),
        count_k: clue.count,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "min_number_of_traits_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "AT_LEAST",
        region: unitToRegion(puzzle, clue.unit),
        count_k: clue.count,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "max_number_of_traits_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "AT_MOST",
        region: unitToRegion(puzzle, clue.unit),
        count_k: clue.count,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "odd_number_of_traits_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "PARITY",
        region: unitToRegion(puzzle, clue.unit),
        parity_val: 1,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "even_number_of_traits_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "PARITY",
        region: unitToRegion(puzzle, clue.unit),
        parity_val: 0,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "more_traits_in_unit_than_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "COMPARE_REGION",
        region: unitToRegion(puzzle, clue.unitA),
        secondary_region: unitToRegion(puzzle, clue.unitB),
        compare_op: ">",
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "equal_number_of_traits_in_units":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "COMPARE_REGION",
        region: unitToRegion(puzzle, clue.unitA),
        secondary_region: unitToRegion(puzzle, clue.unitB),
        compare_op: "==",
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "is_one_of_n_traits_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "IS_ONE_OF",
        target_cells: [code(clue.person)],
        region: unitToRegion(puzzle, clue.unit),
        count_k: clue.count,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "both_traits_are_neighbors_in_unit":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "BOTH_NEIGHBORS",
        region: unitToRegion(puzzle, clue.unit),
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "units_share_n_traits":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "SHARE_COUNT",
        region: unitToRegion(puzzle, clue.unitA),
        secondary_region: unitToRegion(puzzle, clue.unitB),
        count_k: clue.count,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    case "only_one_unit_has_exactly_n_traits":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "EXACTLY_ONE_GROUP",
        count_k: clue.count,
        target_trait: toApiTrait(clue.trait),
        subset_groups: listGroupUnits(puzzle, clue.unitType).map((u) =>
          getUnitCells(puzzle, u).map(code)
        ),
        display_text: displayText,
      };
    case "only_one_person_in_unit_has_exactly_n_trait_neighbors":
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "EXACTLY_ONE_GROUP",
        count_k: clue.count,
        target_trait: toApiTrait(clue.trait),
        subset_groups: getUnitCells(puzzle, clue.unit).map((p) =>
          getUnitCells(puzzle, { kind: "neighbor", person: p }).map(code)
        ),
        display_text: displayText,
      };
    case "all_dir_to_profession_has_trait": {
      const profCells = getUnitCells(puzzle, {
        kind: "profession",
        profession: clue.profession,
      });
      const targets = profCells
        .map((c) => getNeighborInDir(puzzle.width, puzzle.height, c, clue.dir))
        .filter((x): x is number => x !== null)
        .map(code);
      return {
        clue_id: clueId,
        owner_cell: ownerCell,
        clue_type: "EXACTLY",
        region: { region_type: "EXPLICIT", explicit_cells: targets },
        count_k: targets.length,
        target_trait: toApiTrait(clue.trait),
        display_text: displayText,
      };
    }
  }
}

/**
 * Xây dựng payload JSON đầy đủ để đăng ký một bàn chơi `GriductivePuzzle` lên Python backend.
 *
 * @param puzzle Dữ liệu bàn chơi cần đăng ký.
 * @returns Đối tượng payload tương thích endpoint `POST /api/game/register`.
 */
export function buildRegisterPayload(puzzle: GriductivePuzzle) {
  const initialSet = new Set(puzzle.initialReveals);
  return {
    puzzle_id: puzzle.id,
    level: puzzle.level,
    seed: puzzle.seed,
    title: `Griductive ${puzzle.level} #${puzzle.seed}`,
    grid_size: Math.max(puzzle.width, puzzle.height),
    grid_width: puzzle.width,
    grid_height: puzzle.height,
    cells: puzzle.cards.map((card, idx) => ({
      cell_id: positionCode(idx, puzzle.width),
      name: card.name,
      profession: card.profession,
      is_initial: initialSet.has(idx),
      solution: toApiTrait(puzzle.traits[idx]),
      clue: clueToBackendPayload(puzzle, idx, card.clue),
    })),
  };
}

/**
 * Chuyển đổi mã tọa độ ô dạng `"A1"`, `"C2"` sang chỉ số mảng 1 chiều (row-major).
 *
 * @param cellCode Mã tọa độ ô theo chữ cái cột + số hàng từ 1.
 * @param width Số cột của lưới.
 * @returns Chỉ số ô bắt đầu từ 0.
 */
export function cellCodeToIndex(cellCode: string, width: number): number {
  const col = cellCode.charCodeAt(0) - 65;
  const row = Number(cellCode.slice(1)) - 1;
  return row * width + col;
}

// Đường dẫn gốc (base URL) của Python DPLL Backend API.
const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");

/**
 * Gửi yêu cầu HTTP JSON tới backend và kiểm tra mã trạng thái phản hồi.
 *
 * @param path Đường dẫn endpoint tương đối so với `API_BASE`.
 * @param init Tùy chọn `RequestInit` cho `fetch`.
 * @returns Dữ liệu JSON đã giải mã theo kiểu `T`.
 */
async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new Error(`API ${res.status}: ${detail}`);
  }
  return (await res.json()) as T;
}

/**
 * Tập phương thức gọi REST API của Python DPLL Backend cho đăng ký bàn chơi,
 * gửi phán quyết, xin gợi ý, giải tự động, kiểm toán tính duy nhất và lưu màn chơi.
 */
export const backendApi = {
  // Trả về base URL hiện đang cấu hình của backend.
  getBaseUrl: () => API_BASE,
  // Đăng ký một bàn chơi mới lên backend và nhận snapshot khởi đầu.
  registerPuzzle: (puzzle: GriductivePuzzle) =>
    requestJson<GameSnapshotDto>("/api/game/register", {
      method: "POST",
      body: JSON.stringify(buildRegisterPayload(puzzle)),
    }),
  // Đặt lại bàn chơi hiện tại về trạng thái các ô mở ban đầu.
  restartPuzzle: () =>
    requestJson<GameSnapshotDto>("/api/game/restart", { method: "POST" }),
  // Gửi phán quyết cho một ô và nhận kết quả kiểm định DPLL.
  submitVerdict: (cellId: string, verdict: ApiVerdict) =>
    requestJson<VerdictResponseDto>("/api/game/verdict", {
      method: "POST",
      body: JSON.stringify({ cell_id: cellId, verdict }),
    }),
  // Yêu cầu backend tìm một bước gợi ý tối giản tiếp theo.
  getHint: () => requestJson<HintResponseDto>("/api/game/hint", { method: "POST" }),
  // Yêu cầu backend thực thi tự động một bước suy luận bắt buộc.
  autoStep: () =>
    requestJson<AutoStepResponseDto>("/api/game/auto-step", { method: "POST" }),
  // Yêu cầu backend giải tự động toàn bộ bàn chơi hiện tại.
  autoSolve: () =>
    requestJson<AutoSolveResponseDto>("/api/game/auto-solve", { method: "POST" }),
  // Kiểm toán tính duy nhất nghiệm và xác minh ngữ nghĩa cho bàn chơi hiện tại.
  auditUniqueness: () => requestJson<AuditResponseDto>("/api/game/audit"),
  // Lưu bàn chơi hiện tại ra tệp JSON trên máy chủ.
  saveLevel: () =>
    requestJson<SaveLevelResponseDto>("/api/game/save", { method: "POST" }),
};
