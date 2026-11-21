/**
 * Bộ sinh màn chơi thủ tục (procedural generator) có xác định theo seed cho Griductive.
 * Xây dựng bàn chơi theo từng bước suy luận bắt buộc nhằm bảo đảm có nghiệm duy nhất
 * và giải được hoàn toàn mà không cần đoán mò.
 */
import { cluePossible, evaluateClue, traitToVal } from "./clues";
import { getNeighborInDir, getUnitCells, isAdjacent, listGroupUnits } from "./scopes";
import { buildInitialState, findAllForcedCells } from "./solver";
import type {
  ClueAtom,
  Direction,
  Gender,
  GriductivePuzzle,
  LevelId,
  PuzzleCard,
  Trait,
  UnitScope,
} from "./types";

// Thông số cấu hình cho một cấp độ kích thước lưới.
interface LevelSpec {
  // Số cột của lưới.
  width: number;
  // Số hàng của lưới.
  height: number;
  // Chỉ số độ khó hiển thị trên giao diện (1..8).
  difficulty: number;
  // Tỷ lệ mục tiêu của số tội phạm trên tổng số ô.
  criminalRatio: number;
  // Số lượng thẻ thoại trang trí (`flavor`) tối đa mục tiêu trên bàn.
  flavorTarget: number;
}

// Bảng cấu hình chi tiết cho từng cấp độ lưới (`3x3`, `3x4`, `4x4`, `5x5`).
export const LEVEL_SPECS: Record<LevelId, LevelSpec> = {
  "3x3": { width: 3, height: 3, difficulty: 2, criminalRatio: 0.44, flavorTarget: 1 },
  "3x4": { width: 3, height: 4, difficulty: 4, criminalRatio: 0.42, flavorTarget: 2 },
  "4x4": { width: 4, height: 4, difficulty: 6, criminalRatio: 0.44, flavorTarget: 3 },
  "5x5": { width: 5, height: 5, difficulty: 8, criminalRatio: 0.44, flavorTarget: 4 },
};

// Danh sách nhân vật nghi phạm (tên và giới tính) dùng để gán ngẫu nhiên lên thẻ.
const SUSPECT_ROSTER: Array<{ name: string; gender: Gender }> = [
  { name: "Ada", gender: "female" },
  { name: "Bea", gender: "female" },
  { name: "Cody", gender: "male" },
  { name: "Dora", gender: "female" },
  { name: "Eliza", gender: "female" },
  { name: "Franz", gender: "male" },
  { name: "Gus", gender: "male" },
  { name: "Hannah", gender: "female" },
  { name: "Ivy", gender: "female" },
  { name: "Jonas", gender: "male" },
  { name: "Kate", gender: "female" },
  { name: "Liam", gender: "male" },
  { name: "Mona", gender: "female" },
  { name: "Ned", gender: "male" },
  { name: "Owen", gender: "male" },
  { name: "Pete", gender: "male" },
  { name: "Queenie", gender: "female" },
  { name: "Reid", gender: "male" },
  { name: "Senna", gender: "female" },
  { name: "Tara", gender: "female" },
  { name: "Uma", gender: "female" },
  { name: "Vera", gender: "female" },
  { name: "Wade", gender: "male" },
  { name: "Xena", gender: "female" },
  { name: "Zane", gender: "male" },
];

// Danh sách nghề nghiệp khả dụng để phân bổ lên các thẻ trong mỗi bàn chơi.
const PROFESSIONS = [
  "Leader",
  "Manager",
  "Host",
  "Operator",
  "Tuner",
  "Artist",
  "Clerk",
  "Cook",
  "Pilot",
  "Guard",
];

/**
 * Tạo bộ sinh số giả ngẫu nhiên xác định theo thuật toán Mulberry32.
 *
 * @param seed Giá trị hạt giống số nguyên ban đầu.
 * @returns Hàm trả về số thực ngẫu nhiên đều trong khoảng `[0, 1)`.
 */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Xáo trộn mảng theo thuật toán Fisher-Yates mà không làm biến đổi mảng gốc.
 *
 * @param arr Mảng đầu vào cần xáo trộn.
 * @param rng Hàm sinh số ngẫu nhiên trong `[0, 1)`.
 * @returns Bản sao mảng đã được xáo trộn.
 */
function shuffle<T>(arr: T[], rng: () => number): T[] {
  const out = [...arr];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

// Một ứng viên manh mối đúng với đáp án kèm trọng số ưu tiên khi chọn xây dựng bàn chơi.
interface CandidateClue {
  // Biểu thức manh mối hợp lệ trên nghiệm đúng.
  clue: ClueAtom;
  // Trọng số ưu tiên (càng cao càng được ưu tiên chọn).
  weight: number; // higher = preferred puzzle clue style
}

/**
 * Đếm số ô có trạng thái bằng `trait` trong danh sách chỉ số `cells`.
 *
 * @param cells Danh sách chỉ số ô cần đếm.
 * @param traits Mảng nghiệm trạng thái của bàn chơi.
 * @param trait Trạng thái cần đếm (`criminal` hoặc `innocent`).
 * @returns Số lượng ô khớp với `trait`.
 */
function countTraitInCells(
  cells: number[],
  traits: Trait[],
  trait: Trait
): number {
  let n = 0;
  for (const c of cells) if (traits[c] === trait) n++;
  return n;
}

/**
 * Sinh toàn bộ tập ứng viên manh mối đúng sự thật trên nghiệm của `puzzle` và sắp xếp theo trọng số ưu tiên.
 *
 * @param puzzle Bàn chơi đã có nghiệm `traits` và thông tin thẻ cơ bản.
 * @param rng Bộ sinh số giả ngẫu nhiên để đa dạng hóa lựa chọn.
 * @returns Danh sách `CandidateClue` đã xáo trộn và sắp giảm dần theo `weight`.
 */
function buildCandidateClues(
  puzzle: GriductivePuzzle,
  rng: () => number
): CandidateClue[] {
  const { width, height, traits, cards } = puzzle;
  const size = width * height;
  const assignment = Int8Array.from(traits.map((t) => traitToVal(t)));
  const candidates: CandidateClue[] = [];

  const pushIfValid = (clue: ClueAtom, weight: number) => {
    if (evaluateClue(puzzle, clue, assignment)) {
      candidates.push({ clue, weight });
    }
  };

  // Row & Column units
  const lineUnits: UnitScope[] = [
    ...listGroupUnits(puzzle, "row"),
    ...listGroupUnits(puzzle, "col"),
  ];
  const profUnits = listGroupUnits(puzzle, "profession");
  const allBasicUnits: UnitScope[] = [
    ...lineUnits,
    ...profUnits,
    { kind: "corner" },
    { kind: "edge" },
  ];

  // 1. Exact counts on basic units
  for (const unit of allBasicUnits) {
    const cells = getUnitCells(puzzle, unit);
    if (cells.length === 0) continue;
    for (const trait of ["criminal", "innocent"] as const) {
      const cnt = countTraitInCells(cells, traits, trait);
      const isZeroOrFull = cnt === 0 || cnt === cells.length;
      pushIfValid(
        { atom: "number_of_traits_in_unit", unit, trait, count: cnt },
        isZeroOrFull ? 10 : 7
      );
      if (cnt === 2 && cells.length >= 3) {
        pushIfValid(
          { atom: "both_traits_are_neighbors_in_unit", unit, trait },
          9
        );
      }
      if ((unit.kind === "row" || unit.kind === "col") && cnt >= 2 && cnt < cells.length) {
        pushIfValid(
          { atom: "all_traits_connected_in_unit", unit, trait },
          8
        );
      }
      if (cnt > 0 && cnt < cells.length) {
        if (cnt % 2 === 1) {
          pushIfValid({ atom: "odd_number_of_traits_in_unit", unit, trait }, 4);
        } else {
          pushIfValid({ atom: "even_number_of_traits_in_unit", unit, trait }, 4);
        }
        if (cnt >= 1 && cnt <= cells.length - 1) {
          pushIfValid(
            { atom: "min_number_of_traits_in_unit", unit, trait, count: cnt },
            3
          );
          pushIfValid(
            { atom: "max_number_of_traits_in_unit", unit, trait, count: cnt },
            3
          );
        }
      }
    }
  }

  // 2. Neighbor clues & is_one_of_n_traits_in_unit
  for (let p = 0; p < size; p++) {
    const unit: UnitScope = { kind: "neighbor", person: p };
    const nCells = getUnitCells(puzzle, unit);
    for (const trait of ["criminal", "innocent"] as const) {
      const cnt = countTraitInCells(nCells, traits, trait);
      pushIfValid(
        { atom: "number_of_traits_in_unit", unit, trait, count: cnt },
        cnt === 0 || cnt === nCells.length ? 10 : 8
      );
      if (cnt >= 1 && cnt <= 4) {
        const matching = nCells.filter((c) => traits[c] === trait);
        for (const target of matching) {
          pushIfValid(
            {
              atom: "is_one_of_n_traits_in_unit",
              person: target,
              unit,
              trait,
              count: cnt,
            },
            9
          );
        }
      }
    }
  }

  // 3. Directional rays (above/below/left/right) and between clues
  for (let p = 0; p < size; p++) {
    for (const kind of ["above", "below", "left", "right"] as const) {
      const unit: UnitScope = { kind, person: p };
      const cells = getUnitCells(puzzle, unit);
      if (cells.length < 2) continue;
      for (const trait of ["criminal", "innocent"] as const) {
        const cnt = countTraitInCells(cells, traits, trait);
        if (cnt === 0 || cnt === 1 || cnt === cells.length) {
          pushIfValid(
            { atom: "number_of_traits_in_unit", unit, trait, count: cnt },
            7
          );
        }
      }
    }
  }

  // Between pairs in same row or col with gap >= 2
  for (let a = 0; a < size; a++) {
    for (let b = a + 1; b < size; b++) {
      const ar = Math.floor(a / width);
      const ac = a % width;
      const br = Math.floor(b / width);
      const bc = b % width;
      if ((ar === br && bc - ac >= 2) || (ac === bc && br - ar >= 2)) {
        const unit: UnitScope = { kind: "between", a, b };
        const cells = getUnitCells(puzzle, unit);
        for (const trait of ["criminal", "innocent"] as const) {
          const cnt = countTraitInCells(cells, traits, trait);
          pushIfValid(
            { atom: "number_of_traits_in_unit", unit, trait, count: cnt },
            6
          );
        }
      }
    }
  }

  // 4. Unit comparisons (row vs row, col vs col, neighbor vs neighbor)
  const comparePairs = (units: UnitScope[]) => {
    for (let i = 0; i < units.length; i++) {
      for (let j = i + 1; j < units.length; j++) {
        const cA = getUnitCells(puzzle, units[i]);
        const cB = getUnitCells(puzzle, units[j]);
        for (const trait of ["criminal", "innocent"] as const) {
          const nA = countTraitInCells(cA, traits, trait);
          const nB = countTraitInCells(cB, traits, trait);
          if (nA === nB) {
            pushIfValid(
              {
                atom: "equal_number_of_traits_in_units",
                unitA: units[i],
                unitB: units[j],
                trait,
              },
              6
            );
          } else if (nA > nB) {
            pushIfValid(
              {
                atom: "more_traits_in_unit_than_unit",
                unitA: units[i],
                unitB: units[j],
                trait,
              },
              6
            );
          } else {
            pushIfValid(
              {
                atom: "more_traits_in_unit_than_unit",
                unitA: units[j],
                unitB: units[i],
                trait,
              },
              6
            );
          }
        }
      }
    }
  };
  comparePairs(listGroupUnits(puzzle, "row"));
  comparePairs(listGroupUnits(puzzle, "col"));

  // Sample neighbor comparisons
  const sampledPeople = shuffle(
    Array.from({ length: size }, (_, i) => i),
    rng
  ).slice(0, Math.min(8, size));
  comparePairs(sampledPeople.map((p) => ({ kind: "neighbor" as const, person: p })));

  // 5. Shared traits (line x neighbor, line x profession)
  for (const uA of lineUnits) {
    for (const p of sampledPeople) {
      const uB: UnitScope = { kind: "neighbor", person: p };
      const cA = getUnitCells(puzzle, uA);
      const cB = getUnitCells(puzzle, uB);
      const overlap = cA.filter((c) => cB.includes(c));
      if (overlap.length < 2) continue;
      for (const trait of ["criminal", "innocent"] as const) {
        const shared = countTraitInCells(overlap, traits, trait);
        if (shared >= 1) {
          pushIfValid(
            {
              atom: "units_share_n_traits",
              unitA: uA,
              unitB: uB,
              trait,
              count: shared,
            },
            6
          );
        }
      }
    }
  }

  // 6. Only one unit has exactly N traits
  for (const unitType of ["row", "col", "profession"] as const) {
    const units = listGroupUnits(puzzle, unitType);
    for (const trait of ["criminal", "innocent"] as const) {
      const counts = units.map((u) =>
        countTraitInCells(getUnitCells(puzzle, u), traits, trait)
      );
      for (let cnt = 0; cnt <= Math.max(width, height); cnt++) {
        if (counts.filter((x) => x === cnt).length === 1) {
          pushIfValid(
            {
              atom: "only_one_unit_has_exactly_n_traits",
              unitType,
              trait,
              count: cnt,
            },
            7
          );
        }
      }
    }
  }

  // 7. Everyone directly in dir of profession has trait
  const uniqueProfs = Array.from(new Set(cards.map((c) => c.profession)));
  for (const profession of uniqueProfs) {
    const pCells = getUnitCells(puzzle, { kind: "profession", profession });
    for (const dir of ["above", "below", "left", "right"] as const) {
      const targets = pCells
        .map((c) => getNeighborInDir(width, height, c, dir))
        .filter((x): x is number => x !== null);
      if (targets.length < 2) continue;
      for (const trait of ["criminal", "innocent"] as const) {
        if (targets.every((t) => traits[t] === trait)) {
          pushIfValid(
            { atom: "all_dir_to_profession_has_trait", profession, dir, trait },
            8
          );
        }
      }
    }
  }

  // 8. Only one person in unit has exactly N trait neighbors
  for (const unit of lineUnits) {
    const people = getUnitCells(puzzle, unit);
    for (const trait of ["criminal", "innocent"] as const) {
      const nCounts = people.map((p) =>
        countTraitInCells(
          getUnitCells(puzzle, { kind: "neighbor", person: p }),
          traits,
          trait
        )
      );
      for (let cnt = 0; cnt <= 5; cnt++) {
        if (nCounts.filter((x) => x === cnt).length === 1) {
          pushIfValid(
            {
              atom: "only_one_person_in_unit_has_exactly_n_trait_neighbors",
              unit,
              trait,
              count: cnt,
            },
            6
          );
        }
      }
    }
  }

  // 8b. Common neighbors & Same/Different status pairs (Knotwise extensions)
  for (let i = 0; i < Math.min(size, 8); i++) {
    const a = sampledPeople[i % sampledPeople.length];
    const b = sampledPeople[(i + 1) % sampledPeople.length];
    if (a === b) continue;
    if (traits[a] === traits[b]) {
      pushIfValid({ atom: "same_status", a, b }, 7);
    } else {
      pushIfValid({ atom: "different_status", a, b }, 7);
    }
    const commonUnit: UnitScope = { kind: "common_neighbors", a, b };
    const commonCells = getUnitCells(puzzle, commonUnit);
    if (commonCells.length >= 2) {
      for (const trait of ["criminal", "innocent"] as const) {
        const cnt = countTraitInCells(commonCells, traits, trait);
        pushIfValid(
          { atom: "number_of_traits_in_unit", unit: commonUnit, trait, count: cnt },
          cnt === 0 || cnt === commonCells.length ? 9 : 7
        );
      }
    }
  }

  // 9. Direct identity fallback clues (low weight — used only if needed to unlock a stuck step)
  for (let p = 0; p < size; p++) {
    pushIfValid({ atom: "has_trait", person: p, trait: traits[p] }, 1);
  }

  return shuffle(candidates, rng).sort((a, b) => b.weight - a.weight);
}

/**
 * Sinh một bàn chơi Griductive hoàn chỉnh theo cấp độ (`3x3`, `3x4`, `4x4`, `5x5`) và seed,
 * bảo đảm có nghiệm duy nhất và giải được từng bước không cần đoán mò.
 *
 * @param level Cấp độ kích thước lưới cần tạo.
 * @param seed Hạt giống số nguyên xác định cấu trúc bàn chơi.
 * @returns Đối tượng `GriductivePuzzle` hợp lệ và đã xác minh khả năng giải tuần tự.
 */
export function generatePuzzle(level: LevelId, seed: number): GriductivePuzzle {
  const spec = LEVEL_SPECS[level];
  const { width, height, difficulty, criminalRatio, flavorTarget } = spec;
  const size = width * height;

  for (let attempt = 0; attempt < 16; attempt++) {
    const rng = mulberry32(seed + attempt * 7919);

    // 1. Traits
    const crimCount = Math.max(
      2,
      Math.min(size - 2, Math.round(size * criminalRatio + (rng() - 0.5) * 2))
    );
    const traitList: Trait[] = [
      ...Array(crimCount).fill("criminal" as const),
      ...Array(size - crimCount).fill("innocent" as const),
    ];
    const traits = shuffle(traitList, rng);

    // 2. Cards (distinct names + balanced 4-6 professions)
    const roster = shuffle(SUSPECT_ROSTER, rng).slice(0, size);
    const profCount = Math.min(6, Math.max(3, Math.round(size / 3.5)));
    const activeProfs = shuffle(PROFESSIONS, rng).slice(0, profCount);
    const cards: PuzzleCard[] = roster.map((person, idx) => ({
      name: person.name,
      gender: person.gender,
      profession: activeProfs[idx % activeProfs.length],
      clue: { atom: "flavor", flavorId: idx },
    }));

    const puzzle: GriductivePuzzle = {
      id: `${level}-${seed}`,
      level,
      seed,
      width,
      height,
      difficulty,
      traits,
      cards,
      initialReveals: [],
    };

    const candidates = buildCandidateClues(puzzle, rng);
    const usedAtoms = new Set<string>();
    const clueKey = (c: ClueAtom) => JSON.stringify(c);

    // Helper: pick a clue that immediately forces at least one currently-unforced cell
    const pickProductiveClue = (
      revealed: number[],
      currentlyForced: Set<number>,
      allowHasTrait: boolean
    ): ClueAtom | null => {
      const baseState = buildInitialState(puzzle, revealed);
      const activeClues = revealed
        .map((i) => puzzle.cards[i].clue)
        .filter((c) => c.atom !== "flavor");

      const pool = candidates.filter(
        (cand) =>
          !usedAtoms.has(clueKey(cand.clue)) &&
          (allowHasTrait || cand.clue.atom !== "has_trait")
      );

      // Test top candidates to find one that yields >= 1 NEW forced cell
      const maxChecks = Math.min(pool.length, 90);
      for (let i = 0; i < maxChecks; i++) {
        const cand = pool[i].clue;
        const nextForced = findAllForcedCells(
          puzzle,
          [...activeClues, cand],
          baseState,
          80_000
        );
        const gains = nextForced.filter((f) => !currentlyForced.has(f));
        if (gains.length >= 1) {
          return cand;
        }
      }
      return null;
    };

    // Pick initial reveal cell + opening clue (must force >= 1 cell right away)
    const startCell = Math.floor(rng() * size);
    // Prefer an opener clue with weight >= 7
    const openerClue = pickProductiveClue([startCell], new Set(), false);
    if (!openerClue) continue;

    puzzle.cards[startCell].clue = openerClue;
    usedAtoms.add(clueKey(openerClue));
    puzzle.initialReveals = [startCell];

    const revealed = new Set<number>([startCell]);
    const assigned = new Set<number>([startCell]);
    let failed = false;
    let flavorUsed = 0;

    // Step-by-step constructive reveal & clue assignment
    while (revealed.size < size) {
      const revList = Array.from(revealed);
      const baseState = buildInitialState(puzzle, revList);
      const activeClues = revList
        .map((i) => puzzle.cards[i].clue)
        .filter((c) => c.atom !== "flavor");

      const forced = findAllForcedCells(puzzle, activeClues, baseState, 120_000);
      if (forced.length === 0) {
        failed = true;
        break;
      }

      const forcedSet = new Set(forced);
      // Reveal one forced cell at a time (or batch remaining if all remaining are forced!)
      const remainingUnrevealed = size - revealed.size;
      if (forced.length === remainingUnrevealed) {
        // Every remaining cell is already uniquely forced! Assign flavor/extra clues cleanly.
        for (const cell of forced) {
          if (!assigned.has(cell)) {
            if (flavorUsed < flavorTarget) {
              puzzle.cards[cell].clue = { atom: "flavor", flavorId: cell };
              flavorUsed++;
            } else {
              const extra = candidates.find(
                (c) =>
                  !usedAtoms.has(clueKey(c.clue)) && c.clue.atom !== "has_trait"
              );
              puzzle.cards[cell].clue = extra
                ? extra.clue
                : { atom: "flavor", flavorId: cell };
              if (extra) usedAtoms.add(clueKey(extra.clue));
            }
            assigned.add(cell);
          }
          revealed.add(cell);
        }
        break;
      }

      // Pick next forced cell to act as clue carrier
      const nextCell = forced[Math.floor(rng() * forced.length)];
      revealed.add(nextCell);

      // Decide whether nextCell gets a productive clue (or flavor if other forced cells remain!)
      let chosen: ClueAtom | null = null;
      if (forced.length >= 3 && flavorUsed < flavorTarget && rng() < 0.3) {
        chosen = { atom: "flavor", flavorId: nextCell };
        flavorUsed++;
      } else {
        chosen = pickProductiveClue(
          Array.from(revealed),
          forcedSet,
          false
        );
        if (!chosen && forced.length === 1) {
          // Last forced cell needs to unlock further; allow has_trait fallback
          chosen = pickProductiveClue(Array.from(revealed), forcedSet, true);
        }
      }

      if (!chosen) {
        if (forced.length > 1) {
          chosen = { atom: "flavor", flavorId: nextCell };
        } else {
          failed = true;
          break;
        }
      }

      puzzle.cards[nextCell].clue = chosen;
      if (chosen.atom !== "flavor") usedAtoms.add(clueKey(chosen));
      assigned.add(nextCell);
    }

    if (!failed && revealed.size === size) {
      // Ensure non-adjacent opener clues aren't trivial if avoidable; return verified puzzle
      return puzzle;
    }
  }

  throw new Error(`Failed to generate valid ${level} puzzle for seed ${seed}`);
}

/**
 * Kiểm tra tính nhất quán của một manh mối đối với một trạng thái gán bán phần.
 *
 * @param puzzle Dữ liệu bàn chơi.
 * @param clue Manh mối cần kiểm tra.
 * @param partial Mảng trạng thái bán phần (`-1` = chưa biết, `0` = vô tội, `1` = tội phạm).
 * @returns `true` nếu manh mối vẫn còn khả năng thỏa mãn với `partial`.
 */
export function isClueConsistent(
  puzzle: GriductivePuzzle,
  clue: ClueAtom,
  partial: Int8Array
): boolean {
  return cluePossible(puzzle, clue, partial, false);
}
