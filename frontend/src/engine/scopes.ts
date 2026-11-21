/**
 * Các hàm hình học lưới và phân giải phạm vi vùng (`UnitScope`) thành tập chỉ số ô cụ thể
 * phục vụ đánh giá manh mối, sinh câu đố, hiển thị Spotlight và chuyển đổi mã tọa độ ô.
 */
import type { Direction, GriductivePuzzle, GroupUnitType, UnitScope } from "./types";

/**
 * Chuyển chỉ số cột (bắt đầu từ 0) sang ký tự chữ cái in hoa (`0 -> "A"`, `1 -> "B"`, ...).
 *
 * @param colIndexZeroBased Chỉ số cột tính từ 0.
 * @returns Ký tự chữ cái đại diện cho cột.
 */
export function colLetter(colIndexZeroBased: number): string {
  return String.fromCharCode(65 + colIndexZeroBased);
}

/**
 * Chuyển chỉ số ô 1 chiều (row-major) sang mã tọa độ dạng `"A1"`, `"B2"`, ...
 *
 * @param index Chỉ số ô bắt đầu từ 0.
 * @param width Số cột của lưới.
 * @returns Mã tọa độ ô theo chuẩn chữ cái cột + số hàng bắt đầu từ 1.
 */
export function positionCode(index: number, width: number): string {
  const row = Math.floor(index / width);
  const col = index % width;
  return `${colLetter(col)}${row + 1}`;
}

/**
 * Kiểm tra hai ô có kề nhau theo 8 hướng (bao gồm cả đường chéo) hay không.
 *
 * @param width Số cột của lưới.
 * @param a Chỉ số ô thứ nhất.
 * @param b Chỉ số ô thứ hai.
 * @returns `true` nếu hai ô khác nhau và khoảng cách hàng/cột tối đa bằng 1.
 */
export function isAdjacent(width: number, a: number, b: number): boolean {
  if (a === b) return false;
  const ar = Math.floor(a / width);
  const ac = a % width;
  const br = Math.floor(b / width);
  const bc = b % width;
  return Math.abs(ar - br) <= 1 && Math.abs(ac - bc) <= 1;
}

/**
 * Kiểm tra hai ô có kề cạnh trực giao (trên, dưới, trái, phải; không tính chéo) hay không.
 *
 * @param width Số cột của lưới.
 * @param a Chỉ số ô thứ nhất.
 * @param b Chỉ số ô thứ hai.
 * @returns `true` nếu khoảng cách Manhattan giữa hai ô đúng bằng 1.
 */
export function isOrthogonalAdjacent(width: number, a: number, b: number): boolean {
  const ar = Math.floor(a / width);
  const ac = a % width;
  const br = Math.floor(b / width);
  const bc = b % width;
  return Math.abs(ar - br) + Math.abs(ac - bc) === 1;
}

/**
 * Tìm chỉ số ô liền kề trực tiếp theo một hướng cho trước.
 *
 * @param width Số cột của lưới.
 * @param height Số hàng của lưới.
 * @param index Chỉ số ô xuất phát.
 * @param dir Hướng cần lấy ô liền kề (`above`, `below`, `left`, `right`).
 * @returns Chỉ số ô liền kề nếu nằm trong biên lưới, ngược lại trả về `null`.
 */
export function getNeighborInDir(
  width: number,
  height: number,
  index: number,
  dir: Direction
): number | null {
  const r = Math.floor(index / width);
  const c = index % width;
  switch (dir) {
    case "above":
      return r > 0 ? (r - 1) * width + c : null;
    case "below":
      return r + 1 < height ? (r + 1) * width + c : null;
    case "left":
      return c > 0 ? r * width + (c - 1) : null;
    case "right":
      return c + 1 < width ? r * width + (c + 1) : null;
  }
}

/**
 * Phân giải một phạm vi `UnitScope` thành danh sách các chỉ số ô thuộc vùng đó trên bàn chơi.
 *
 * @param puzzle Dữ liệu bàn chơi hiện tại.
 * @param unit Phạm vi vùng cần phân giải.
 * @returns Mảng các chỉ số ô nằm trong phạm vi `unit`.
 */
export function getUnitCells(puzzle: GriductivePuzzle, unit: UnitScope): number[] {
  const { width, height, cards } = puzzle;
  const size = width * height;
  const cells: number[] = [];

  switch (unit.kind) {
    case "row": {
      const r = unit.row - 1;
      if (r < 0 || r >= height) return cells;
      for (let c = 0; c < width; c++) cells.push(r * width + c);
      return cells;
    }
    case "col": {
      const c = unit.col - 1;
      if (c < 0 || c >= width) return cells;
      for (let r = 0; r < height; r++) cells.push(r * width + c);
      return cells;
    }
    case "neighbor": {
      const pr = Math.floor(unit.person / width);
      const pc = unit.person % width;
      for (let dr = -1; dr <= 1; dr++) {
        for (let dc = -1; dc <= 1; dc++) {
          if (dr === 0 && dc === 0) continue;
          const nr = pr + dr;
          const nc = pc + dc;
          if (nr >= 0 && nr < height && nc >= 0 && nc < width) {
            cells.push(nr * width + nc);
          }
        }
      }
      return cells;
    }
    case "common_neighbors": {
      const nA = getUnitCells(puzzle, { kind: "neighbor", person: unit.a });
      const nB = new Set(getUnitCells(puzzle, { kind: "neighbor", person: unit.b }));
      return nA.filter((c) => nB.has(c));
    }
    case "between": {
      const ar = Math.floor(unit.a / width);
      const ac = unit.a % width;
      const br = Math.floor(unit.b / width);
      const bc = unit.b % width;
      if (ar === br) {
        const lo = Math.min(ac, bc) + 1;
        const hi = Math.max(ac, bc);
        for (let c = lo; c < hi; c++) cells.push(ar * width + c);
      } else if (ac === bc) {
        const lo = Math.min(ar, br) + 1;
        const hi = Math.max(ar, br);
        for (let r = lo; r < hi; r++) cells.push(r * width + ac);
      }
      return cells;
    }
    case "profession": {
      for (let i = 0; i < size; i++) {
        if (cards[i]?.profession === unit.profession) cells.push(i);
      }
      return cells;
    }
    case "corner": {
      const set = new Set<number>([
        0,
        width - 1,
        (height - 1) * width,
        height * width - 1,
      ]);
      return Array.from(set).sort((x, y) => x - y);
    }
    case "edge": {
      for (let i = 0; i < size; i++) {
        const r = Math.floor(i / width);
        const c = i % width;
        if (r === 0 || r === height - 1 || c === 0 || c === width - 1) {
          cells.push(i);
        }
      }
      return cells;
    }
    case "above": {
      const pr = Math.floor(unit.person / width);
      const pc = unit.person % width;
      for (let r = 0; r < pr; r++) cells.push(r * width + pc);
      return cells;
    }
    case "below": {
      const pr = Math.floor(unit.person / width);
      const pc = unit.person % width;
      for (let r = pr + 1; r < height; r++) cells.push(r * width + pc);
      return cells;
    }
    case "left": {
      const pr = Math.floor(unit.person / width);
      const pc = unit.person % width;
      for (let c = 0; c < pc; c++) cells.push(pr * width + c);
      return cells;
    }
    case "right": {
      const pr = Math.floor(unit.person / width);
      const pc = unit.person % width;
      for (let c = pc + 1; c < width; c++) cells.push(pr * width + c);
      return cells;
    }
  }
}

/**
 * Lấy danh sách các ô làm mốc tham chiếu (anchor) của một phạm vi `UnitScope`.
 *
 * @param unit Phạm vi vùng cần kiểm tra.
 * @returns Mảng chỉ số ô mốc (ví dụ người trung tâm của `neighbor`/`above`, hoặc cặp đầu mút của `between`), rỗng nếu không có mốc.
 */
export function getUnitAnchorCells(unit: UnitScope): number[] {
  switch (unit.kind) {
    case "neighbor":
    case "above":
    case "below":
    case "left":
    case "right":
      return [unit.person];
    case "between":
    case "common_neighbors":
      return [unit.a, unit.b];
    default:
      return [];
  }
}

/**
 * Liệt kê tất cả các đơn vị `UnitScope` cùng loại (`row`, `col`, hoặc `profession`) trên bàn chơi.
 *
 * @param puzzle Dữ liệu bàn chơi hiện tại.
 * @param unitType Loại phân hoạch cần liệt kê.
 * @returns Danh sách các phạm vi `UnitScope` tương ứng trên lưới.
 */
export function listGroupUnits(
  puzzle: GriductivePuzzle,
  unitType: GroupUnitType
): UnitScope[] {
  switch (unitType) {
    case "row":
      return Array.from({ length: puzzle.height }, (_, i) => ({
        kind: "row",
        row: i + 1,
      }));
    case "col":
      return Array.from({ length: puzzle.width }, (_, i) => ({
        kind: "col",
        col: i + 1,
      }));
    case "profession": {
      const seen = new Set<string>();
      const out: UnitScope[] = [];
      for (const card of puzzle.cards) {
        if (!seen.has(card.profession)) {
          seen.add(card.profession);
          out.push({ kind: "profession", profession: card.profession });
        }
      }
      return out;
    }
  }
}
