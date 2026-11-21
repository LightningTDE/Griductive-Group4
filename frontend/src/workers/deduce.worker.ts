/**
 * Web Worker thực thi các tác vụ tính toán logic trên luồng nền (sinh màn chơi,
 * kiểm tra phán quyết và tìm gợi ý) nhằm tránh chặn luồng giao diện chính.
 */
import { findHintCore, validateVerdict } from "../engine/solver";
import { generatePuzzle } from "../engine/generator";
import type { GriductivePuzzle, LevelId, Trait } from "../engine/types";

// Hợp nhất các kiểu thông điệp yêu cầu gửi từ luồng chính tới Web Worker.
type WorkerRequest =
  | { id: number; type: "init"; puzzle: GriductivePuzzle }
  | { id: number; type: "validate"; revealed: number[]; cell: number; verdict: Trait }
  | { id: number; type: "hint"; revealed: number[] }
  | { id: number; type: "generate"; level: LevelId; seed: number };

// Bàn chơi hiện đang được nạp trong bộ nhớ của worker.
let currentPuzzle: GriductivePuzzle | null = null;

/**
 * Lắng nghe và xử lý yêu cầu từ luồng chính, sau đó gửi kết quả hoặc thông báo lỗi theo `id`.
 *
 * @param event Sự kiện thông điệp chứa payload `WorkerRequest`.
 */
self.onmessage = (event: MessageEvent<WorkerRequest>) => {
  const msg = event.data;
  try {
    if (msg.type === "init") {
      currentPuzzle = msg.puzzle;
      self.postMessage({ id: msg.id, ok: true });
      return;
    }
    if (msg.type === "generate") {
      const puzzle = generatePuzzle(msg.level, msg.seed);
      currentPuzzle = puzzle;
      self.postMessage({ id: msg.id, puzzle });
      return;
    }
    if (!currentPuzzle) {
      self.postMessage({ id: msg.id, error: "Puzzle not initialized" });
      return;
    }
    if (msg.type === "validate") {
      const outcome = validateVerdict(
        currentPuzzle,
        msg.revealed,
        msg.cell,
        msg.verdict
      );
      self.postMessage({ id: msg.id, outcome });
      return;
    }
    if (msg.type === "hint") {
      const hint = findHintCore(currentPuzzle, msg.revealed);
      self.postMessage({ id: msg.id, hint });
    }
  } catch (err) {
    self.postMessage({
      id: msg.id,
      error: err instanceof Error ? err.message : String(err),
    });
  }
};
