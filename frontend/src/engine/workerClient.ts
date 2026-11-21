/**
 * Lớp client bọc Web Worker suy luận (`deduce.worker.ts`) với cơ chế tự động
 * dự phòng chạy trực tiếp trên luồng chính khi trình duyệt không hỗ trợ Worker.
 */
import { findHintCore, validateVerdict } from "./solver";
import { generatePuzzle } from "./generator";
import type {
  GriductivePuzzle,
  HintResult,
  LevelId,
  Trait,
  ValidationOutcome,
} from "./types";

// Client bất đồng bộ giao tiếp với `deduce.worker.ts` theo mô hình request/response gắn `id`.
export class DeduceWorkerClient {
  // Thể hiện Web Worker đang hoạt động, hoặc `null` nếu chạy chế độ dự phòng.
  private worker: Worker | null = null;
  // Bộ đếm tăng dần dùng để gán mã định danh cho từng yêu cầu gửi tới worker.
  private reqId = 0;
  // Bảng ánh xạ `id` yêu cầu sang hàm `resolve`/`reject` của Promise đang chờ.
  private pending = new Map<
    number,
    { resolve: (val: unknown) => void; reject: (err: Error) => void }
  >();
  // Bản sao bàn chơi hiện tại phục vụ chế độ dự phòng trên luồng chính.
  private puzzle: GriductivePuzzle | null = null;

  // Khởi tạo Web Worker nếu môi trường trình duyệt hỗ trợ và đăng ký trình lắng nghe phản hồi.
  constructor() {
    if (typeof window !== "undefined" && typeof Worker !== "undefined") {
      try {
        this.worker = new Worker(
          new URL("../workers/deduce.worker.ts", import.meta.url),
          { type: "module" }
        );
        this.worker.onmessage = (event) => {
          const { id, error, ...rest } = event.data as {
            id: number;
            error?: string;
          } & Record<string, unknown>;
          const entry = this.pending.get(id);
          if (!entry) return;
          this.pending.delete(id);
          if (error) entry.reject(new Error(error));
          else entry.resolve(rest);
        };
        this.worker.onerror = () => {
          this.worker?.terminate();
          this.worker = null;
        };
      } catch {
        this.worker = null;
      }
    }
  }

  /**
   * Gửi một yêu cầu bất đồng bộ sang worker và chờ phản hồi khớp `id`.
   *
   * @param payload Nội dung yêu cầu gửi cho worker.
   * @returns Promise chứa dữ liệu phản hồi, hoặc `null` nếu worker không khả dụng.
   */
  private call<T>(payload: Record<string, unknown>): Promise<T> | null {
    if (!this.worker) return null;
    const id = ++this.reqId;
    return new Promise<T>((resolve, reject) => {
      this.pending.set(id, {
        resolve: resolve as (v: unknown) => void,
        reject,
      });
      this.worker!.postMessage({ ...payload, id });
    });
  }

  /**
   * Nạp bàn chơi hiện tại vào bộ nhớ client và đồng bộ sang worker.
   *
   * @param puzzle Dữ liệu bàn chơi cần khởi tạo.
   */
  async init(puzzle: GriductivePuzzle): Promise<void> {
    this.puzzle = puzzle;
    const p = this.call<{ ok: boolean }>({ type: "init", puzzle });
    if (p) await p.catch(() => undefined);
  }

  /**
   * Sinh bàn chơi mới theo cấp độ và seed, ưu tiên thực thi trên worker.
   *
   * @param level Cấp độ kích thước lưới (`3x3`, `3x4`, `4x4`, `5x5`).
   * @param seed Giá trị hạt giống ngẫu nhiên xác định.
   * @returns Bàn chơi mới đã được khởi tạo và đảm bảo giải được từng bước.
   */
  async generate(level: LevelId, seed: number): Promise<GriductivePuzzle> {
    const p = this.call<{ puzzle: GriductivePuzzle }>({
      type: "generate",
      level,
      seed,
    });
    if (p) {
      try {
        const res = await p;
        this.puzzle = res.puzzle;
        return res.puzzle;
      } catch {
        // fallback below
      }
    }
    const puzzle = generatePuzzle(level, seed);
    this.puzzle = puzzle;
    return puzzle;
  }

  /**
   * Kiểm tra tính hợp lệ logic của một phán quyết dựa trên danh sách ô đã mở.
   *
   * @param revealed Danh sách chỉ số các ô đã được tiết lộ.
   * @param cell Chỉ số ô nghi phạm đang phán quyết.
   * @param verdict Nhãn phán quyết người chơi chọn (`criminal` hoặc `innocent`).
   * @returns Kết quả kiểm định (`forced-correct`, `ruled-out`, hoặc `not-provable`).
   */
  async validate(
    revealed: number[],
    cell: number,
    verdict: Trait
  ): Promise<ValidationOutcome> {
    const p = this.call<{ outcome: ValidationOutcome }>({
      type: "validate",
      revealed,
      cell,
      verdict,
    });
    if (p) {
      try {
        const res = await p;
        return res.outcome;
      } catch {
        // fallback below
      }
    }
    if (!this.puzzle) throw new Error("Puzzle not initialized");
    return validateVerdict(this.puzzle, revealed, cell, verdict);
  }

  /**
   * Tìm gợi ý suy luận tiếp theo gồm tập thẻ manh mối tối giản và ô mục tiêu.
   *
   * @param revealed Danh sách chỉ số các ô đã được tiết lộ.
   * @returns Đối tượng gợi ý `HintResult` hoặc `null` nếu không có ô nào bị ép.
   */
  async findHint(revealed: number[]): Promise<HintResult | null> {
    const p = this.call<{ hint: HintResult | null }>({
      type: "hint",
      revealed,
    });
    if (p) {
      try {
        const res = await p;
        return res.hint ?? null;
      } catch {
        // fallback below
      }
    }
    if (!this.puzzle) throw new Error("Puzzle not initialized");
    return findHintCore(this.puzzle, revealed);
  }

  // Kết thúc Web Worker và dọn dẹp các yêu cầu đang chờ.
  dispose(): void {
    this.worker?.terminate();
    this.worker = null;
    this.pending.clear();
  }
}
