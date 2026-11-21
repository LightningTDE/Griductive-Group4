/**
 * Module xử lý ngữ nghĩa, phạm vi, nhóm màu Spotlight và định dạng văn bản song ngữ Anh – Việt
 * cho toàn bộ các loại manh mối (`ClueAtom`) trong Griductive.
 */
import {
  colLetter,
  getNeighborInDir,
  getUnitAnchorCells,
  getUnitCells,
  isAdjacent,
  isOrthogonalAdjacent,
  listGroupUnits,
} from "./scopes";
import type {
  ClueAtom,
  Direction,
  GriductivePuzzle,
  Locale,
  SpotlightGroup,
  Trait,
  UnitScope,
} from "./types";

// Một đoạn văn bản con khi hiển thị lời khai trên thẻ, có thể gắn màu và chỉ số nhóm Spotlight.
export interface ClueSegment {
  // Chuỗi nội dung hiển thị của đoạn văn bản.
  text: string;
  // Biến CSS màu nhấn dùng khi thẻ đang ở trạng thái Spotlight.
  color?: string;
  // Chỉ số nhóm `SpotlightGroup` tương ứng để lọc tương tác khi người chơi nhấp vào cụm từ.
  groupIndex?: number;
}

// Bảng ánh xạ vai trò Spotlight mặc định sang biến màu CSS.
const ROLE_COLORS = {
  anchor: "var(--kw-hl-amber)",
  subject: "var(--kw-hl-blue)",
  target: "var(--kw-hl-violet)",
  person: "var(--kw-hl-violet)",
} as const;

// Bảng màu dự phòng cho các nhóm Spotlight bổ sung hoặc nhóm so sánh đa đơn vị.
const GROUP_PALETTE = [
  "var(--kw-hl-blue)",
  "var(--kw-hl-amber)",
  "var(--kw-hl-violet)",
  "var(--kw-hl-indigo)",
  "var(--kw-sky)",
  "var(--kw-plum)",
  "var(--kw-honey)",
];

// Bảng dịch tên nghề nghiệp từ tiếng Anh sang tiếng Việt.
const PROFESSION_VI: Record<string, string> = {
  Leader: "Trưởng nhóm",
  Manager: "Quản lý",
  Host: "Chủ nhà",
  Operator: "Vận hành",
  Tuner: "Thợ chỉnh đàn",
  Artist: "Họa sĩ",
  Clerk: "Thư ký",
  Teacher: "Giáo viên",
  Farmer: "Nông dân",
  Guard: "Bảo vệ",
  Cook: "Đầu bếp",
  Pilot: "Phi công",
  Mechanic: "Thợ máy",
  Doctor: "Bác sĩ",
  Detective: "Thám tử",
  Painter: "Họa sĩ",
  Builder: "Thợ xây",
  Officer: "Cảnh sát",
  Scientist: "Nhà khoa học",
  Judge: "Thẩm phán",
  Singer: "Ca sĩ",
  Student: "Sinh viên",
  Coder: "Lập trình viên",
};

// Bảng dạng số nhiều tiếng Anh của tên nghề nghiệp dùng khi ghép câu manh mối.
const PROFESSION_PLURAL_EN: Record<string, string> = {
  Leader: "Leaders",
  Manager: "Managers",
  Host: "Hosts",
  Operator: "Operators",
  Tuner: "Tuners",
  Artist: "Artists",
  Clerk: "Clerks",
  Teacher: "Teachers",
  Farmer: "Farmers",
  Guard: "Guards",
  Cook: "Cooks",
  Pilot: "Pilots",
  Mechanic: "Mechanics",
  Doctor: "Doctors",
  Detective: "Detectives",
  Painter: "Painters",
  Builder: "Builders",
  Officer: "Officers",
  Scientist: "Scientists",
  Judge: "Judges",
  Singer: "Singers",
  Student: "Students",
  Coder: "Coders",
};

/**
 * Dịch tên nghề nghiệp sang ngôn ngữ đích (`vi` hoặc giữ nguyên tiếng Anh cho `en`).
 *
 * @param prof Tên nghề nghiệp gốc bằng tiếng Anh.
 * @param locale Mã ngôn ngữ hiển thị.
 * @returns Chuỗi tên nghề đã được bản địa hóa.
 */
export function translateProfession(prof: string, locale: Locale): string {
  if (locale === "vi") return PROFESSION_VI[prof] ?? prof;
  return prof;
}

/**
 * Chuyển tên nghề nghiệp tiếng Anh sang dạng số nhiều.
 *
 * @param prof Tên nghề nghiệp số ít bằng tiếng Anh.
 * @returns Dạng số nhiều tương ứng.
 */
function pluralProfessionEn(prof: string): string {
  return PROFESSION_PLURAL_EN[prof] ?? `${prof}s`;
}

/**
 * Chuyển nhãn trạng thái `Trait` sang giá trị nhị phân (`1` = tội phạm, `0` = vô tội).
 *
 * @param trait Trạng thái nghi phạm.
 * @returns `1` nếu là `"criminal"`, `0` nếu là `"innocent"`.
 */
export function traitToVal(trait: Trait): 0 | 1 {
  return trait === "criminal" ? 1 : 0;
}

/**
 * Tính khoảng số lượng tối thiểu và tối đa có thể đạt được của `traitVal` trên tập ô `cells`
 * dựa trên trạng thái bán phần `state` (`-1` là ô chưa gán).
 *
 * @param cells Danh sách chỉ số ô trong phạm vi đếm.
 * @param traitVal Giá trị nhị phân mục tiêu (`0` hoặc `1`).
 * @param state Mảng trạng thái hiện tại của lưới.
 * @returns Cặp `[min, max]` biểu diễn cận dưới và cận trên số ô khớp `traitVal`.
 */
function countRange(
  cells: number[],
  traitVal: 0 | 1,
  state: Int8Array
): [min: number, max: number] {
  let min = 0;
  let unknown = 0;
  for (const c of cells) {
    const v = state[c];
    if (v === traitVal) min++;
    else if (v === -1) unknown++;
  }
  return [min, min + unknown];
}

/**
 * Tính khoảng `[min, max]` số ô khớp `traitVal` trên phần giao của hai tập ô `cellsA` và `cellsB`.
 *
 * @param cellsA Tập chỉ số ô của vùng thứ nhất.
 * @param cellsB Tập chỉ số ô của vùng thứ hai.
 * @param traitVal Giá trị nhị phân mục tiêu (`0` hoặc `1`).
 * @param state Mảng trạng thái hiện tại của lưới.
 * @returns Cặp `[min, max]` số ô chung có thể mang giá trị `traitVal`.
 */
function shareRange(
  cellsA: number[],
  cellsB: number[],
  traitVal: 0 | 1,
  state: Int8Array
): [min: number, max: number] {
  const setB = new Set(cellsB);
  const intersection = cellsA.filter((c) => setB.has(c));
  return countRange(intersection, traitVal, state);
}

/**
 * Đánh giá chính xác một manh mối trên phép gán đầy đủ (không còn ô `-1`).
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clue Manh mối cần kiểm tra.
 * @param assignment Mảng gán đầy đủ giá trị `0`/`1` cho toàn bộ lưới.
 * @returns `true` nếu manh mối được thỏa mãn trên phép gán này.
 */
export function evaluateClue(
  puzzle: GriductivePuzzle,
  clue: ClueAtom,
  assignment: Int8Array
): boolean {
  return cluePossible(puzzle, clue, assignment, true);
}

/**
 * Kiểm tra một manh mối có còn khả năng thỏa mãn với phép gán bán phần `state` (`-1` = chưa biết) hay không.
 * Khi `exact = true`, hàm kiểm tra nghiêm ngặt như trên phép gán hoàn chỉnh.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clue Manh mối cần đánh giá.
 * @param state Mảng trạng thái hiện tại của lưới.
 * @param exact Bật kiểm tra chính xác hoàn toàn (mặc định `false`).
 * @returns `true` nếu tồn tại khả năng thỏa mãn manh mối từ `state`.
 */
export function cluePossible(
  puzzle: GriductivePuzzle,
  clue: ClueAtom,
  state: Int8Array,
  exact = false
): boolean {
  switch (clue.atom) {
    case "flavor":
      return true;

    case "has_trait": {
      const target = traitToVal(clue.trait);
      const cur = state[clue.person];
      return cur === -1 ? !exact : cur === target;
    }

    case "same_status": {
      const a = state[clue.a];
      const b = state[clue.b];
      if (exact && (a === -1 || b === -1)) return false;
      if (a === -1 || b === -1) return true;
      return a === b;
    }

    case "different_status": {
      const a = state[clue.a];
      const b = state[clue.b];
      if (exact && (a === -1 || b === -1)) return false;
      if (a === -1 || b === -1) return true;
      return a !== b;
    }

    case "all_traits_connected_in_unit": {
      const tv = traitToVal(clue.trait);
      const cells = getUnitCells(puzzle, clue.unit);
      const confirmed = cells.filter((c) => state[c] === tv);
      if (confirmed.length <= 1) return true;
      const traversable = new Set(
        cells.filter((c) =>
          exact ? state[c] === tv : state[c] === tv || state[c] === -1
        )
      );
      if (!traversable.has(confirmed[0])) return false;
      const seen = new Set<number>([confirmed[0]]);
      const q: number[] = [confirmed[0]];
      while (q.length > 0) {
        const cur = q.shift()!;
        for (const nxt of traversable) {
          if (!seen.has(nxt) && isOrthogonalAdjacent(puzzle.width, cur, nxt)) {
            seen.add(nxt);
            q.push(nxt);
          }
        }
      }
      return confirmed.every((c) => seen.has(c));
    }

    case "number_of_traits_in_unit": {
      const [lo, hi] = countRange(
        getUnitCells(puzzle, clue.unit),
        traitToVal(clue.trait),
        state
      );
      return clue.count >= lo && clue.count <= hi;
    }

    case "min_number_of_traits_in_unit": {
      const [, hi] = countRange(
        getUnitCells(puzzle, clue.unit),
        traitToVal(clue.trait),
        state
      );
      return hi >= clue.count;
    }

    case "max_number_of_traits_in_unit": {
      const [lo] = countRange(
        getUnitCells(puzzle, clue.unit),
        traitToVal(clue.trait),
        state
      );
      return lo <= clue.count;
    }

    case "odd_number_of_traits_in_unit": {
      const [lo, hi] = countRange(
        getUnitCells(puzzle, clue.unit),
        traitToVal(clue.trait),
        state
      );
      if (lo === hi) return lo % 2 === 1;
      return true;
    }

    case "even_number_of_traits_in_unit": {
      const [lo, hi] = countRange(
        getUnitCells(puzzle, clue.unit),
        traitToVal(clue.trait),
        state
      );
      if (lo === hi) return lo % 2 === 0;
      return true;
    }

    case "more_traits_in_unit_than_unit": {
      const tv = traitToVal(clue.trait);
      const [loA, hiA] = countRange(getUnitCells(puzzle, clue.unitA), tv, state);
      const [loB, hiB] = countRange(getUnitCells(puzzle, clue.unitB), tv, state);
      // Note: if unitA and unitB overlap, hiA > loB is a sound necessary condition;
      // on complete boards loA===hiA and loB===hiB so it is exact.
      return hiA > loB && (exact ? loA > loB : true);
    }

    case "equal_number_of_traits_in_units": {
      const tv = traitToVal(clue.trait);
      const [loA, hiA] = countRange(getUnitCells(puzzle, clue.unitA), tv, state);
      const [loB, hiB] = countRange(getUnitCells(puzzle, clue.unitB), tv, state);
      return Math.max(loA, loB) <= Math.min(hiA, hiB);
    }

    case "is_one_of_n_traits_in_unit": {
      const tv = traitToVal(clue.trait);
      const cells = getUnitCells(puzzle, clue.unit);
      if (!cells.includes(clue.person)) return false;
      const pv = state[clue.person];
      if (pv !== -1 && pv !== tv) return false;
      const [lo, hi] = countRange(cells, tv, state);
      const effLo = pv === -1 ? lo + 1 : lo;
      return clue.count >= effLo && clue.count <= hi;
    }

    case "both_traits_are_neighbors_in_unit": {
      const tv = traitToVal(clue.trait);
      const cells = getUnitCells(puzzle, clue.unit);
      const [lo, hi] = countRange(cells, tv, state);
      if (2 < lo || 2 > hi) return false;
      const known = cells.filter((c) => state[c] === tv);
      if (known.length > 2) return false;
      if (known.length === 2) {
        return isAdjacent(puzzle.width, known[0], known[1]);
      }
      if (known.length === 1) {
        const anchor = known[0];
        const hasCandidate = cells.some(
          (c) =>
            c !== anchor &&
            (state[c] === -1 || state[c] === tv) &&
            isAdjacent(puzzle.width, anchor, c)
        );
        return hasCandidate;
      }
      if (exact) return false;
      // At least one pair of non-opposite cells in unit must be adjacent
      for (let i = 0; i < cells.length; i++) {
        if (state[cells[i]] === 1 - tv) continue;
        for (let j = i + 1; j < cells.length; j++) {
          if (state[cells[j]] === 1 - tv) continue;
          if (isAdjacent(puzzle.width, cells[i], cells[j])) return true;
        }
      }
      return false;
    }

    case "units_share_n_traits": {
      const tv = traitToVal(clue.trait);
      const cellsA = getUnitCells(puzzle, clue.unitA);
      const cellsB = getUnitCells(puzzle, clue.unitB);
      const [lo, hi] = shareRange(cellsA, cellsB, tv, state);
      return clue.count >= lo && clue.count <= hi;
    }

    case "only_one_unit_has_exactly_n_traits": {
      const tv = traitToVal(clue.trait);
      const units = listGroupUnits(puzzle, clue.unitType);
      let definiteMatches = 0;
      let possibleMatches = 0;
      for (const u of units) {
        const [lo, hi] = countRange(getUnitCells(puzzle, u), tv, state);
        if (lo === hi && lo === clue.count) definiteMatches++;
        if (clue.count >= lo && clue.count <= hi) possibleMatches++;
      }
      if (definiteMatches > 1 || possibleMatches === 0) return false;
      if (exact) return definiteMatches === 1;
      return true;
    }

    case "all_dir_to_profession_has_trait": {
      const tv = traitToVal(clue.trait);
      const profCells = getUnitCells(puzzle, {
        kind: "profession",
        profession: clue.profession,
      });
      for (const c of profCells) {
        const target = getNeighborInDir(puzzle.width, puzzle.height, c, clue.dir);
        if (target === null) continue;
        const val = state[target];
        if (val !== -1 && val !== tv) return false;
        if (exact && val !== tv) return false;
      }
      return true;
    }

    case "only_one_person_in_unit_has_exactly_n_trait_neighbors": {
      const tv = traitToVal(clue.trait);
      const people = getUnitCells(puzzle, clue.unit);
      let definiteMatches = 0;
      let possibleMatches = 0;
      for (const p of people) {
        const nCells = getUnitCells(puzzle, { kind: "neighbor", person: p });
        const [lo, hi] = countRange(nCells, tv, state);
        if (lo === hi && lo === clue.count) definiteMatches++;
        if (clue.count >= lo && clue.count <= hi) possibleMatches++;
      }
      if (definiteMatches > 1 || possibleMatches === 0) return false;
      if (exact) return definiteMatches === 1;
      return true;
    }
  }
}

/**
 * Trả về danh sách tất cả chỉ số ô nằm trong phạm vi ảnh hưởng (bao gồm cả ô mốc) của một manh mối.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clue Manh mối cần trích xuất phạm vi ô.
 * @returns Mảng chỉ số các ô liên quan tới `clue` (không trùng lặp).
 */
export function clueScope(puzzle: GriductivePuzzle, clue: ClueAtom): number[] {
  const set = new Set<number>();
  const addUnit = (u: UnitScope) => {
    for (const c of getUnitCells(puzzle, u)) set.add(c);
    for (const a of getUnitAnchorCells(u)) set.add(a);
  };
  switch (clue.atom) {
    case "flavor":
      return [];
    case "has_trait":
      return [clue.person];
    case "same_status":
    case "different_status":
      return [clue.a, clue.b];
    case "all_traits_connected_in_unit":
    case "number_of_traits_in_unit":
    case "min_number_of_traits_in_unit":
    case "max_number_of_traits_in_unit":
    case "odd_number_of_traits_in_unit":
    case "even_number_of_traits_in_unit":
    case "both_traits_are_neighbors_in_unit":
    case "only_one_person_in_unit_has_exactly_n_trait_neighbors":
      addUnit(clue.unit);
      return Array.from(set);
    case "is_one_of_n_traits_in_unit":
      addUnit(clue.unit);
      set.add(clue.person);
      return Array.from(set);
    case "more_traits_in_unit_than_unit":
    case "equal_number_of_traits_in_units":
    case "units_share_n_traits":
      addUnit(clue.unitA);
      addUnit(clue.unitB);
      return Array.from(set);
    case "only_one_unit_has_exactly_n_traits":
      for (const u of listGroupUnits(puzzle, clue.unitType)) addUnit(u);
      return Array.from(set);
    case "all_dir_to_profession_has_trait": {
      const profCells = getUnitCells(puzzle, {
        kind: "profession",
        profession: clue.profession,
      });
      for (const c of profCells) {
        set.add(c);
        const nb = getNeighborInDir(puzzle.width, puzzle.height, c, clue.dir);
        if (nb !== null) set.add(nb);
      }
      return Array.from(set);
    }
  }
}

/**
 * Tách một phạm vi `UnitScope` thành nhóm ô mốc (`anchor`) và nhóm ô đối tượng (`subject`).
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param unit Phạm vi vùng cần phân tách.
 * @returns Danh sách các nhóm vai trò khác rỗng (`anchor` và/hoặc `subject`).
 */
function unitRoleGroups(
  puzzle: GriductivePuzzle,
  unit: UnitScope
): Array<{ role: "anchor" | "subject"; cells: number[] }> {
  const anchors = getUnitAnchorCells(unit);
  const anchorSet = new Set(anchors);
  const subject = getUnitCells(puzzle, unit).filter((c) => !anchorSet.has(c));
  const out: Array<{ role: "anchor" | "subject"; cells: number[] }> = [];
  if (anchors.length > 0) out.push({ role: "anchor", cells: anchors });
  if (subject.length > 0) out.push({ role: "subject", cells: subject });
  return out;
}

/**
 * Tính danh sách các nhóm tô sáng Spotlight kèm màu phân biệt cho một manh mối.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clue Manh mối cần tạo nhóm Spotlight.
 * @returns Mảng `SpotlightGroup` xác định tập ô và màu viền tương ứng cho từng cụm ngữ nghĩa.
 */
export function getSpotlightGroups(
  puzzle: GriductivePuzzle,
  clue: ClueAtom
): SpotlightGroup[] {
  const raw: Array<{ role: SpotlightGroup["role"]; cells: number[] }> = [];

  switch (clue.atom) {
    case "flavor":
      return [];
    case "has_trait":
      raw.push({ role: "person", cells: [clue.person] });
      break;
    case "same_status":
    case "different_status":
      raw.push({ role: "anchor", cells: [clue.a] });
      raw.push({ role: "target", cells: [clue.b] });
      break;
    case "all_traits_connected_in_unit":
    case "number_of_traits_in_unit":
    case "min_number_of_traits_in_unit":
    case "max_number_of_traits_in_unit":
    case "odd_number_of_traits_in_unit":
    case "even_number_of_traits_in_unit":
    case "both_traits_are_neighbors_in_unit":
      raw.push(...unitRoleGroups(puzzle, clue.unit));
      break;
    case "only_one_person_in_unit_has_exactly_n_trait_neighbors":
      raw.push({ role: "subject", cells: getUnitCells(puzzle, clue.unit) });
      break;
    case "is_one_of_n_traits_in_unit":
      raw.push(...unitRoleGroups(puzzle, clue.unit));
      raw.push({ role: "person", cells: [clue.person] });
      break;
    case "more_traits_in_unit_than_unit":
    case "equal_number_of_traits_in_units":
    case "units_share_n_traits":
      raw.push(...unitRoleGroups(puzzle, clue.unitA));
      raw.push(...unitRoleGroups(puzzle, clue.unitB));
      break;
    case "only_one_unit_has_exactly_n_traits":
      for (const u of listGroupUnits(puzzle, clue.unitType)) {
        raw.push({ role: "group", cells: getUnitCells(puzzle, u) });
      }
      break;
    case "all_dir_to_profession_has_trait": {
      const profCells = getUnitCells(puzzle, {
        kind: "profession",
        profession: clue.profession,
      });
      const targets: number[] = [];
      for (const c of profCells) {
        const nb = getNeighborInDir(puzzle.width, puzzle.height, c, clue.dir);
        if (nb !== null) targets.push(nb);
      }
      raw.push({ role: "subject", cells: profCells });
      if (targets.length > 0) raw.push({ role: "target", cells: targets });
      break;
    }
  }

  const usedColors = new Set<string>();
  return raw.map((g, idx) => {
    const preferred =
      g.role === "group" ? undefined : ROLE_COLORS[g.role];
    const color =
      preferred && !usedColors.has(preferred)
        ? preferred
        : GROUP_PALETTE.find((c) => !usedColors.has(c)) ??
          GROUP_PALETTE[idx % GROUP_PALETTE.length];
    usedColors.add(color);
    return { role: g.role, cells: g.cells, color };
  });
}

/**
 * Trả về từ vựng tiếng Anh cho trạng thái `trait` ở dạng số ít hoặc số nhiều.
 *
 * @param trait Trạng thái nghi phạm.
 * @param plural `true` để lấy dạng số nhiều.
 * @returns Chuỗi mô tả trạng thái bằng tiếng Anh.
 */
function traitWordEn(trait: Trait, plural: boolean): string {
  if (trait === "criminal") return plural ? "criminals" : "criminal";
  return plural ? "innocents" : "innocent";
}

/**
 * Trả về cụm từ tiếng Việt mô tả trạng thái `trait`.
 *
 * @param trait Trạng thái nghi phạm.
 * @returns `"tội phạm"` hoặc `"người vô tội"`.
 */
function traitWordVi(trait: Trait): string {
  return trait === "criminal" ? "tội phạm" : "người vô tội";
}

/**
 * Định dạng cụm từ mô tả một phạm vi `UnitScope` thành các đoạn `ClueSegment` gắn màu Spotlight.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param unit Phạm vi vùng cần diễn đạt.
 * @param locale Ngôn ngữ hiển thị (`"en"` hoặc `"vi"`).
 * @param groups Danh sách nhóm Spotlight đã tính cho toàn bộ manh mối.
 * @param offset Chỉ số nhóm bắt đầu tiêu thụ trong `groups`.
 * @returns Các đoạn văn bản `segments` và chỉ số `nextOffset` kế tiếp trong `groups`.
 */
function unitPhrase(
  puzzle: GriductivePuzzle,
  unit: UnitScope,
  locale: Locale,
  groups: SpotlightGroup[],
  offset = 0
): { segments: ClueSegment[]; nextOffset: number } {
  const name = (idx: number) => puzzle.cards[idx]?.name ?? `#${idx + 1}`;
  const hasAnchor = getUnitAnchorCells(unit).length > 0;
  let anchorIdx = -1;
  let subjectIdx = -1;
  let nextOffset = offset;

  if (hasAnchor && groups[offset]?.role === "anchor") {
    anchorIdx = offset;
    nextOffset++;
    if (groups[nextOffset]?.role === "subject") {
      subjectIdx = nextOffset;
      nextOffset++;
    }
  } else if (groups[offset]?.role === "subject") {
    subjectIdx = offset;
    nextOffset++;
  }

  const anchorColor = anchorIdx >= 0 ? groups[anchorIdx]?.color : undefined;
  const subjectColor = subjectIdx >= 0 ? groups[subjectIdx]?.color : undefined;
  const anchorGroup = anchorIdx >= 0 ? anchorIdx : undefined;
  const subjectGroup = subjectIdx >= 0 ? subjectIdx : undefined;

  let segments: ClueSegment[];
  switch (unit.kind) {
    case "row":
      segments = [
        {
          text: locale === "vi" ? `hàng ${unit.row}` : `row ${unit.row}`,
          color: subjectColor,
          groupIndex: subjectGroup,
        },
      ];
      break;
    case "col":
      segments = [
        {
          text:
            locale === "vi"
              ? `cột ${colLetter(unit.col - 1)}`
              : `column ${colLetter(unit.col - 1)}`,
          color: subjectColor,
          groupIndex: subjectGroup,
        },
      ];
      break;
    case "neighbor":
      segments =
        locale === "vi"
          ? [
              {
                text: "hàng xóm",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
              { text: " của " },
              {
                text: name(unit.person),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
            ]
          : [
              {
                text: `${name(unit.person)}'s`,
                color: anchorColor,
                groupIndex: anchorGroup,
              },
              { text: " " },
              {
                text: "neighbors",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
            ];
      break;
    case "common_neighbors":
      segments =
        locale === "vi"
          ? [
              {
                text: "hàng xóm chung",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
              { text: " của " },
              {
                text: name(unit.a),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
              { text: " và " },
              {
                text: name(unit.b),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
            ]
          : [
              {
                text: "neighbors in common",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
              { text: " of " },
              {
                text: name(unit.a),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
              { text: " and " },
              {
                text: name(unit.b),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
            ];
      break;
    case "between":
      segments =
        locale === "vi"
          ? [
              {
                text: "khoảng giữa",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
              { text: " " },
              {
                text: name(unit.a),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
              { text: " và " },
              {
                text: name(unit.b),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
            ]
          : [
              {
                text: "in between",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
              { text: " " },
              {
                text: name(unit.a),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
              { text: " and " },
              {
                text: name(unit.b),
                color: anchorColor,
                groupIndex: anchorGroup,
              },
            ];
      break;
    case "profession":
      segments = [
        {
          text:
            locale === "vi"
              ? `nhóm ${translateProfession(unit.profession, "vi")}`
              : pluralProfessionEn(unit.profession),
          color: subjectColor,
          groupIndex: subjectGroup,
        },
      ];
      break;
    case "corner":
      segments = [
        {
          text: locale === "vi" ? "4 góc" : "the corners",
          color: subjectColor,
          groupIndex: subjectGroup,
        },
      ];
      break;
    case "edge":
      segments = [
        {
          text: locale === "vi" ? "các ô viền" : "the edges",
          color: subjectColor,
          groupIndex: subjectGroup,
        },
      ];
      break;
    case "above":
      segments =
        locale === "vi"
          ? [
              { text: "phía trên", color: subjectColor, groupIndex: subjectGroup },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ]
          : [
              { text: "above", color: subjectColor, groupIndex: subjectGroup },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ];
      break;
    case "below":
      segments =
        locale === "vi"
          ? [
              { text: "phía dưới", color: subjectColor, groupIndex: subjectGroup },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ]
          : [
              { text: "below", color: subjectColor, groupIndex: subjectGroup },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ];
      break;
    case "left":
      segments =
        locale === "vi"
          ? [
              { text: "bên trái", color: subjectColor, groupIndex: subjectGroup },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ]
          : [
              {
                text: "to the left of",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ];
      break;
    case "right":
      segments =
        locale === "vi"
          ? [
              { text: "bên phải", color: subjectColor, groupIndex: subjectGroup },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ]
          : [
              {
                text: "to the right of",
                color: subjectColor,
                groupIndex: subjectGroup,
              },
              { text: " " },
              { text: name(unit.person), color: anchorColor, groupIndex: anchorGroup },
            ];
      break;
  }

  return { segments, nextOffset };
}

// Danh sách các câu thoại trang trí (không mang ràng buộc logic) bằng tiếng Anh.
const FLAVOR_LINES_EN = [
  "The drum brushes are drying. Our opening set may be unusually patient.",
  "Your ticket includes the music, not a portrait with wet percussion.",
  "I tune pianos. Paintbrush auditions are outside my usual remit.",
  "The poster is free with admission. Please do not tap it to check the rhythm.",
  "We open at eight, unless the lobby clock decides otherwise.",
  "Coffee is complimentary; alibis cost extra.",
  "Someone rearranged the sheet music alphabetically by suspicion.",
  "I was practicing scales in the hallway — ask the potted fern.",
];

// Danh sách các câu thoại trang trí (không mang ràng buộc logic) bằng tiếng Việt.
const FLAVOR_LINES_VI = [
  "Chổi đánh trống vẫn đang phơi. Tiết mục mở màn chắc sẽ chậm rãi bất thường.",
  "Vé vào cửa chỉ gồm nhạc sống, không kèm chân dung với bộ gõ ướt sơn.",
  "Tôi chỉ chỉnh dây đàn piano. Chuyện kiểm tra cọ vẽ nằm ngoài phận sự.",
  "Áp phích phát miễn phí ở cửa. Xin đừng gõ lên đó để bắt nhịp.",
  "Quán mở lúc tám giờ, trừ khi đồng hồ ngoài sảnh nghĩ khác.",
  "Cà phê miễn phí; chứng cứ ngoại phạm tính riêng.",
  "Ai đó đã xếp lại bản nhạc theo thứ tự bảng chữ cái của độ khả nghi.",
  "Tôi đang tập gam ngoài hành lang — cứ hỏi chậu dương xỉ mà xem.",
];

/**
 * Diễn đạt hướng liền kề trực tiếp (`above`, `below`, `left`, `right`) theo ngôn ngữ đích.
 *
 * @param dir Hướng trực giao cần diễn đạt.
 * @param locale Mã ngôn ngữ (`"en"` hoặc `"vi"`).
 * @returns Cụm từ chỉ hướng tương ứng.
 */
function dirPhrase(dir: Direction, locale: Locale): string {
  if (locale === "vi") {
    switch (dir) {
      case "above":
        return "ngay phía trên";
      case "below":
        return "ngay phía dưới";
      case "left":
        return "ngay bên trái";
      case "right":
        return "ngay bên phải";
    }
  }
  switch (dir) {
    case "above":
      return "directly above";
    case "below":
      return "directly below";
    case "left":
      return "directly left of";
    case "right":
      return "directly right of";
  }
}

/**
 * Chuyển đổi một manh mối `ClueAtom` thành mảng đoạn văn bản `ClueSegment` song ngữ
 * kèm màu sắc và chỉ số nhóm Spotlight tương tác.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clue Manh mối cần định dạng.
 * @param locale Mã ngôn ngữ hiển thị (`"en"` hoặc `"vi"`).
 * @returns Danh sách các đoạn `ClueSegment` tạo thành câu lời khai hoàn chỉnh.
 */
export function formatClueSegments(
  puzzle: GriductivePuzzle,
  clue: ClueAtom,
  locale: Locale
): ClueSegment[] {
  const groups = getSpotlightGroups(puzzle, clue);
  const findRoleIdx = (role: SpotlightGroup["role"]) =>
    groups.findIndex((g) => g.role === role);
  const name = (idx: number) => puzzle.cards[idx]?.name ?? `#${idx + 1}`;

  switch (clue.atom) {
    case "flavor": {
      const lines = locale === "vi" ? FLAVOR_LINES_VI : FLAVOR_LINES_EN;
      return [{ text: lines[clue.flavorId % lines.length] }];
    }

    case "has_trait": {
      const pIdx = findRoleIdx("person");
      const pColor = pIdx >= 0 ? groups[pIdx]?.color : undefined;
      return locale === "vi"
        ? [
            { text: name(clue.person), color: pColor, groupIndex: pIdx >= 0 ? pIdx : undefined },
            {
              text:
                clue.trait === "criminal"
                  ? " là tội phạm"
                  : " là người vô tội",
            },
          ]
        : [
            { text: name(clue.person), color: pColor, groupIndex: pIdx >= 0 ? pIdx : undefined },
            {
              text:
                clue.trait === "criminal"
                  ? " is a criminal"
                  : " is innocent",
            },
          ];
    }

    case "same_status": {
      const aIdx = 0;
      const bIdx = 1;
      return locale === "vi"
        ? [
            { text: name(clue.a), color: groups[aIdx]?.color, groupIndex: aIdx },
            { text: " và " },
            { text: name(clue.b), color: groups[bIdx]?.color, groupIndex: bIdx },
            { text: " cùng phe với nhau" },
          ]
        : [
            { text: name(clue.a), color: groups[aIdx]?.color, groupIndex: aIdx },
            { text: " and " },
            { text: name(clue.b), color: groups[bIdx]?.color, groupIndex: bIdx },
            { text: " have the same status" },
          ];
    }

    case "different_status": {
      const aIdx = 0;
      const bIdx = 1;
      return locale === "vi"
        ? [
            { text: name(clue.a), color: groups[aIdx]?.color, groupIndex: aIdx },
            { text: " và " },
            { text: name(clue.b), color: groups[bIdx]?.color, groupIndex: bIdx },
            { text: " khác phe nhau" },
          ]
        : [
            { text: name(clue.a), color: groups[aIdx]?.color, groupIndex: aIdx },
            { text: " and " },
            { text: name(clue.b), color: groups[bIdx]?.color, groupIndex: bIdx },
            { text: " have different statuses" },
          ];
    }

    case "all_traits_connected_in_unit": {
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      return locale === "vi"
        ? [
            { text: `Tất cả ${traitWordVi(clue.trait)} ở ` },
            ...up,
            { text: " đều nối liền nhau" },
          ]
        : [
            { text: `All ${traitWordEn(clue.trait, true)} in ` },
            ...up,
            { text: " are connected" },
          ];
    }

    case "number_of_traits_in_unit": {
      if (clue.unit.kind === "common_neighbors") {
        const aName = name(clue.unit.a);
        const bName = name(clue.unit.b);
        const aIdx = groups.findIndex((g) => g.role === "anchor");
        const sIdx = groups.findIndex((g) => g.role === "subject");
        const aColor = aIdx >= 0 ? groups[aIdx]?.color : undefined;
        const sColor = sIdx >= 0 ? groups[sIdx]?.color : undefined;
        const aGroup = aIdx >= 0 ? aIdx : undefined;
        const sGroup = sIdx >= 0 ? sIdx : undefined;
        if (locale === "vi") {
          return clue.count === 0
            ? [
                { text: aName, color: aColor, groupIndex: aGroup },
                { text: " và " },
                { text: bName, color: aColor, groupIndex: aGroup },
                { text: " không có " },
                { text: "hàng xóm chung", color: sColor, groupIndex: sGroup },
                { text: ` nào là ${traitWordVi(clue.trait)}` },
              ]
            : [
                { text: aName, color: aColor, groupIndex: aGroup },
                { text: " và " },
                { text: bName, color: aColor, groupIndex: aGroup },
                { text: ` có đúng ${clue.count} ` },
                { text: "hàng xóm chung", color: sColor, groupIndex: sGroup },
                { text: ` là ${traitWordVi(clue.trait)}` },
              ];
        }
        return clue.count === 0
          ? [
              { text: aName, color: aColor, groupIndex: aGroup },
              { text: " and " },
              { text: bName, color: aColor, groupIndex: aGroup },
              { text: ` have no ${traitWordEn(clue.trait, false)} ` },
              { text: "neighbors in common", color: sColor, groupIndex: sGroup },
            ]
          : [
              { text: aName, color: aColor, groupIndex: aGroup },
              { text: " and " },
              { text: bName, color: aColor, groupIndex: aGroup },
              { text: ` have ${clue.count} ${traitWordEn(clue.trait, false)} ` },
              {
                text: clue.count === 1 ? "neighbor in common" : "neighbors in common",
                color: sColor,
                groupIndex: sGroup,
              },
            ];
      }
      if (clue.unit.kind === "neighbor") {
        const pName = name(clue.unit.person);
        const aIdx = groups.findIndex((g) => g.role === "anchor");
        const sIdx = groups.findIndex((g) => g.role === "subject");
        const aColor = aIdx >= 0 ? groups[aIdx]?.color : undefined;
        const sColor = sIdx >= 0 ? groups[sIdx]?.color : undefined;
        const aGroup = aIdx >= 0 ? aIdx : undefined;
        const sGroup = sIdx >= 0 ? sIdx : undefined;
        if (locale === "vi") {
          return clue.count === 0
            ? [
                { text: pName, color: aColor, groupIndex: aGroup },
                { text: " không có " },
                { text: "hàng xóm", color: sColor, groupIndex: sGroup },
                { text: ` nào là ${traitWordVi(clue.trait)}` },
              ]
            : [
                { text: pName, color: aColor, groupIndex: aGroup },
                { text: ` có đúng ${clue.count} ` },
                { text: "hàng xóm", color: sColor, groupIndex: sGroup },
                { text: ` là ${traitWordVi(clue.trait)}` },
              ];
        }
        return clue.count === 0
          ? [
              { text: pName, color: aColor, groupIndex: aGroup },
              { text: ` has no ${traitWordEn(clue.trait, false)} ` },
              { text: "neighbors", color: sColor, groupIndex: sGroup },
            ]
          : [
              { text: pName, color: aColor, groupIndex: aGroup },
              { text: ` has exactly ${clue.count} ${traitWordEn(clue.trait, false)} ` },
              {
                text: clue.count === 1 ? "neighbor" : "neighbors",
                color: sColor,
                groupIndex: sGroup,
              },
            ];
      }
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      if (locale === "vi") {
        return clue.count === 0
          ? [
              { text: `Không có ${traitWordVi(clue.trait)} nào ở ` },
              ...up,
            ]
          : [
              { text: `Có đúng ${clue.count} ${traitWordVi(clue.trait)} ở ` },
              ...up,
            ];
      }
      if (clue.count === 0) {
        return [
          { text: `No ${traitWordEn(clue.trait, true)} in ` },
          ...up,
        ];
      }
      return [
        {
          text: `Exactly ${clue.count} ${traitWordEn(
            clue.trait,
            clue.count !== 1
          )} in `,
        },
        ...up,
      ];
    }

    case "min_number_of_traits_in_unit": {
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      return locale === "vi"
        ? [{ text: `Có ít nhất ${clue.count} ${traitWordVi(clue.trait)} ở ` }, ...up]
        : [
            {
              text: `At least ${clue.count} ${traitWordEn(
                clue.trait,
                clue.count !== 1
              )} in `,
            },
            ...up,
          ];
    }

    case "max_number_of_traits_in_unit": {
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      return locale === "vi"
        ? [{ text: `Có tối đa ${clue.count} ${traitWordVi(clue.trait)} ở ` }, ...up]
        : [
            {
              text: `At most ${clue.count} ${traitWordEn(
                clue.trait,
                clue.count !== 1
              )} in `,
            },
            ...up,
          ];
    }

    case "odd_number_of_traits_in_unit": {
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      return locale === "vi"
        ? [{ text: `Số ${traitWordVi(clue.trait)} ở ` }, ...up, { text: " là số lẻ" }]
        : [
            { text: `An odd number of ${traitWordEn(clue.trait, true)} in ` },
            ...up,
          ];
    }

    case "even_number_of_traits_in_unit": {
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      return locale === "vi"
        ? [{ text: `Số ${traitWordVi(clue.trait)} ở ` }, ...up, { text: " là số chẵn" }]
        : [
            { text: `An even number of ${traitWordEn(clue.trait, true)} in ` },
            ...up,
          ];
    }

    case "more_traits_in_unit_than_unit": {
      const resA = unitPhrase(puzzle, clue.unitA, locale, groups, 0);
      const resB = unitPhrase(puzzle, clue.unitB, locale, groups, resA.nextOffset);
      return locale === "vi"
        ? [
            { text: `Số ${traitWordVi(clue.trait)} ở ` },
            ...resA.segments,
            { text: " nhiều hơn ở " },
            ...resB.segments,
          ]
        : [
            { text: `More ${traitWordEn(clue.trait, true)} in ` },
            ...resA.segments,
            { text: " than " },
            ...resB.segments,
          ];
    }

    case "equal_number_of_traits_in_units": {
      const resA = unitPhrase(puzzle, clue.unitA, locale, groups, 0);
      const resB = unitPhrase(puzzle, clue.unitB, locale, groups, resA.nextOffset);
      if (clue.unitA.kind === "neighbor" && clue.unitB.kind === "neighbor") {
        const aName = name(clue.unitA.person);
        const bName = name(clue.unitB.person);
        const aSubjIdx = groups.findIndex((g) => g.role === "subject");
        const bSubjIdx = groups.findIndex(
          (g, idx) => idx > aSubjIdx && g.role === "subject"
        );
        return locale === "vi"
          ? [
              {
                text: aName,
                color: aSubjIdx >= 0 ? groups[aSubjIdx]?.color : undefined,
                groupIndex: aSubjIdx >= 0 ? aSubjIdx : undefined,
              },
              { text: " và " },
              {
                text: bName,
                color: bSubjIdx >= 0 ? groups[bSubjIdx]?.color : undefined,
                groupIndex: bSubjIdx >= 0 ? bSubjIdx : undefined,
              },
              { text: ` có số hàng xóm là ${traitWordVi(clue.trait)} bằng nhau` },
            ]
          : [
              {
                text: aName,
                color: aSubjIdx >= 0 ? groups[aSubjIdx]?.color : undefined,
                groupIndex: aSubjIdx >= 0 ? aSubjIdx : undefined,
              },
              { text: " and " },
              {
                text: bName,
                color: bSubjIdx >= 0 ? groups[bSubjIdx]?.color : undefined,
                groupIndex: bSubjIdx >= 0 ? bSubjIdx : undefined,
              },
              {
                text: ` have an equal number of ${traitWordEn(clue.trait, false)} neighbors`,
              },
            ];
      }
      return locale === "vi"
        ? [
            ...resA.segments,
            { text: " và " },
            ...resB.segments,
            { text: ` có cùng số ${traitWordVi(clue.trait)}` },
          ]
        : [
            ...resA.segments,
            { text: " and " },
            ...resB.segments,
            { text: ` have equal ${traitWordEn(clue.trait, true)}` },
          ];
    }

    case "is_one_of_n_traits_in_unit": {
      const pName = name(clue.person);
      const resU = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      const pIdx = groups.findIndex(
        (g, idx) => idx >= resU.nextOffset && g.role === "person"
      );
      const pColor = pIdx >= 0 ? groups[pIdx]?.color : undefined;
      const pGroup = pIdx >= 0 ? pIdx : undefined;
      if (clue.unit.kind === "neighbor") {
        const hostName = name(clue.unit.person);
        const aIdx = groups.findIndex((g) => g.role === "anchor");
        const sIdx = groups.findIndex((g) => g.role === "subject");
        const aColor = aIdx >= 0 ? groups[aIdx]?.color : undefined;
        const sColor = sIdx >= 0 ? groups[sIdx]?.color : undefined;
        const aGroup = aIdx >= 0 ? aIdx : undefined;
        const sGroup = sIdx >= 0 ? sIdx : undefined;
        return locale === "vi"
          ? [
              { text: pName, color: pColor, groupIndex: pGroup },
              { text: ` là 1 trong ${clue.count} ` },
              { text: "hàng xóm", color: sColor, groupIndex: sGroup },
              { text: ` ${traitWordVi(clue.trait)} của ` },
              { text: hostName, color: aColor, groupIndex: aGroup },
            ]
          : [
              { text: pName, color: pColor, groupIndex: pGroup },
              { text: ` is one of ` },
              { text: `${hostName}'s`, color: aColor, groupIndex: aGroup },
              { text: ` ${clue.count} ${traitWordEn(clue.trait, false)} ` },
              {
                text: clue.count === 1 ? "neighbor" : "neighbors",
                color: sColor,
                groupIndex: sGroup,
              },
            ];
      }
      return locale === "vi"
        ? [
            { text: pName, color: pColor, groupIndex: pGroup },
            { text: ` là 1 trong ${clue.count} ${traitWordVi(clue.trait)} ở ` },
            ...resU.segments,
          ]
        : [
            { text: pName, color: pColor, groupIndex: pGroup },
            {
              text: ` is one of ${clue.count} ${traitWordEn(
                clue.trait,
                clue.count !== 1
              )} in `,
            },
            ...resU.segments,
          ];
    }

    case "both_traits_are_neighbors_in_unit": {
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      return locale === "vi"
        ? [
            { text: `2 ${traitWordVi(clue.trait)} ở ` },
            ...up,
            { text: " là hàng xóm của nhau" },
          ]
        : [
            { text: `Both ${traitWordEn(clue.trait, true)} in ` },
            ...up,
            { text: " are neighbors" },
          ];
    }

    case "units_share_n_traits": {
      const resA = unitPhrase(puzzle, clue.unitA, locale, groups, 0);
      const resB = unitPhrase(puzzle, clue.unitB, locale, groups, resA.nextOffset);
      return locale === "vi"
        ? [
            ...resA.segments,
            { text: " và " },
            ...resB.segments,
            { text: ` cùng chứa ${clue.count} ${traitWordVi(clue.trait)}` },
          ]
        : [
            ...resA.segments,
            { text: " and " },
            ...resB.segments,
            {
              text: ` share ${clue.count} ${traitWordEn(
                clue.trait,
                clue.count !== 1
              )}`,
            },
          ];
    }

    case "only_one_unit_has_exactly_n_traits": {
      const unitLabel =
        locale === "vi"
          ? clue.unitType === "row"
            ? "hàng"
            : clue.unitType === "col"
              ? "cột"
              : "nghề"
          : clue.unitType === "row"
            ? "row"
            : clue.unitType === "col"
              ? "column"
              : "profession";
      return locale === "vi"
        ? [
            {
              text: `Chỉ duy nhất một ${unitLabel} có đúng ${clue.count} ${traitWordVi(
                clue.trait
              )}`,
            },
          ]
        : [
            {
              text: `Only one ${unitLabel} has exactly ${clue.count} ${traitWordEn(
                clue.trait,
                clue.count !== 1
              )}`,
            },
          ];
    }

    case "all_dir_to_profession_has_trait": {
      const profLabel =
        locale === "vi"
          ? translateProfession(clue.profession, "vi")
          : clue.profession;
      const sIdx = groups.findIndex((g) => g.role === "subject");
      const tIdx = groups.findIndex((g) => g.role === "target");
      const sColor = sIdx >= 0 ? groups[sIdx]?.color : undefined;
      const tColor = tIdx >= 0 ? groups[tIdx]?.color : undefined;
      return locale === "vi"
        ? [
            { text: `Mọi người đứng ${dirPhrase(clue.dir, "vi")} ` },
            { text: profLabel, color: sColor, groupIndex: sIdx >= 0 ? sIdx : undefined },
            { text: " " },
            {
              text: `đều là ${traitWordVi(clue.trait)}`,
              color: tColor,
              groupIndex: tIdx >= 0 ? tIdx : undefined,
            },
          ]
        : [
            { text: `Everyone ${dirPhrase(clue.dir, "en")} a ` },
            { text: profLabel, color: sColor, groupIndex: sIdx >= 0 ? sIdx : undefined },
            { text: " " },
            {
              text: `is ${clue.trait === "criminal" ? "a criminal" : "innocent"}`,
              color: tColor,
              groupIndex: tIdx >= 0 ? tIdx : undefined,
            },
          ];
    }

    case "only_one_person_in_unit_has_exactly_n_trait_neighbors": {
      const { segments: up } = unitPhrase(puzzle, clue.unit, locale, groups, 0);
      return locale === "vi"
        ? [
            { text: "Chỉ duy nhất một người ở " },
            ...up,
            {
              text: ` có đúng ${clue.count} hàng xóm là ${traitWordVi(
                clue.trait
              )}`,
            },
          ]
        : [
            { text: "Only one person in " },
            ...up,
            {
              text: ` has exactly ${clue.count} ${traitWordEn(
                clue.trait,
                false
              )} ${clue.count === 1 ? "neighbor" : "neighbors"}`,
            },
          ];
    }
  }
}

/**
 * Chuyển đổi một manh mối `ClueAtom` thành chuỗi văn bản thuần hoàn chỉnh theo ngôn ngữ đích.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clue Manh mối cần định dạng.
 * @param locale Mã ngôn ngữ hiển thị (`"en"` hoặc `"vi"`).
 * @returns Chuỗi lời khai dạng văn bản thuần.
 */
export function formatClueText(
  puzzle: GriductivePuzzle,
  clue: ClueAtom,
  locale: Locale
): string {
  return formatClueSegments(puzzle, clue, locale)
    .map((s) => s.text)
    .join("");
}
