/**
 * Công cụ CLI sinh ngẫu nhiên các tệp màn chơi JSON chuẩn backend từ bộ sinh Frontend.
 * Hỗ trợ kiểm thử tích hợp và chạy thực nghiệm hàng loạt trên GitHub Actions hoặc cục bộ.
 */
import fs from "node:fs";
import path from "node:path";
import { generatePuzzle } from "@/engine/generator";
import type { LevelId } from "@/engine/types";
import { buildRegisterPayload } from "@/lib/backendAdapter";

// Danh sách cấp độ hợp lệ được hỗ trợ bởi bộ sinh bàn chơi.
const VALID_LEVELS: LevelId[] = ["3x3", "3x4", "4x4", "5x5"];

// Đọc giá trị một tham số dòng lệnh dạng `--key value` hoặc `--key=value`.
function getArg(args: string[], flag: string): string | undefined {
  for (let i = 0; i < args.length; i++) {
    const cur = args[i];
    if (cur === flag && i + 1 < args.length) return args[i + 1];
    if (cur.startsWith(`${flag}=`)) return cur.slice(flag.length + 1);
  }
  return undefined;
}

// Sinh chuỗi hạt giống giả ngẫu nhiên xác định từ một seed gốc.
function nextSeed(seed: number, step: number): number {
  let x = (seed + Math.imul(step + 1, 0x9e3779b1)) >>> 0;
  x ^= x >>> 16;
  x = Math.imul(x, 0x85ebca6b) >>> 0;
  x ^= x >>> 13;
  x = Math.imul(x, 0xc2b2ae35) >>> 0;
  x ^= x >>> 16;
  return ((x >>> 0) % 900_000_000) + 100_000;
}

/**
 * Thực thi sinh màn chơi ngẫu nhiên theo cấu hình CLI và xuất tệp JSON kèm manifest.
 */
function main(): void {
  const args = process.argv.slice(2);
  const outArg = getArg(args, "--out") ?? path.resolve(process.cwd(), "../tmp_levels");
  const levelsArg = getArg(args, "--levels") ?? "3x3,3x4,4x4,5x5";
  const countArg = Number.parseInt(getArg(args, "--count") ?? "1", 10);
  const baseSeedArg = getArg(args, "--seed");

  const count = Number.isFinite(countArg) && countArg > 0 ? countArg : 1;
  const baseSeed =
    baseSeedArg !== undefined && baseSeedArg !== ""
      ? Number.parseInt(baseSeedArg, 10)
      : Math.floor(Date.now() % 900_000_000) + 100_000;

  if (!Number.isFinite(baseSeed)) {
    throw new Error(`Invalid --seed value: ${baseSeedArg}`);
  }

  const levels = levelsArg
    .split(",")
    .map((s) => s.trim())
    .filter((s): s is LevelId => VALID_LEVELS.includes(s as LevelId));

  if (levels.length === 0) {
    throw new Error(`No valid levels specified. Allowed: ${VALID_LEVELS.join(", ")}`);
  }

  const outDir = path.resolve(outArg);
  fs.mkdirSync(outDir, { recursive: true });

  const manifest: Array<{ level: LevelId; seed: number; puzzle_id: string; file: string }> = [];
  let step = 0;

  for (const level of levels) {
    for (let i = 0; i < count; i++) {
      const seed = nextSeed(baseSeed, step++);
      const puzzle = generatePuzzle(level, seed);
      const payload = buildRegisterPayload(puzzle);
      const filename = `${level}_${seed}.json`;
      const fullPath = path.join(outDir, filename);
      fs.writeFileSync(fullPath, `${JSON.stringify(payload, null, 2)}\n`, "utf-8");
      manifest.push({
        level,
        seed,
        puzzle_id: payload.puzzle_id,
        file: filename,
      });
      console.log(`[generate_levels] Generated ${filename} (${payload.puzzle_id})`);
    }
  }

  fs.writeFileSync(
    path.join(outDir, "seeds.manifest"),
    `${JSON.stringify({ base_seed: baseSeed, count_per_level: count, items: manifest }, null, 2)}\n`,
    "utf-8"
  );
  console.log(
    `[generate_levels] Done: ${manifest.length} puzzle(s) in ${outDir} (base_seed=${baseSeed})`
  );
}

main();
