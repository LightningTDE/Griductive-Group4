import { describe, expect, it } from "vitest";
import { generatePuzzle } from "../generator";
import { isStepByStepSolvable, countSolutions, findHintCore } from "../solver";
import type { LevelId } from "../types";

describe("procedural no-guessing puzzle generator", () => {
  const levels: Array<{ level: LevelId; w: number; h: number }> = [
    { level: "3x3", w: 3, h: 3 },
    { level: "3x4", w: 3, h: 4 },
    { level: "4x4", w: 4, h: 4 },
    { level: "5x5", w: 5, h: 5 },
  ];

  const seeds = [20261113, 1001, 2002, 3003, 4004];

  for (const { level, w, h } of levels) {
    it(`generates unique-solution, step-by-step solvable ${level} puzzles across 5 seeds`, () => {
      for (const seed of seeds) {
        const puzzle = generatePuzzle(level, seed);
        expect(puzzle.width).toBe(w);
        expect(puzzle.height).toBe(h);
        expect(puzzle.cards).toHaveLength(w * h);
        expect(puzzle.traits).toHaveLength(w * h);
        expect(puzzle.initialReveals.length).toBeGreaterThanOrEqual(1);
        expect(countSolutions(puzzle, puzzle.initialReveals, 2)).toBe(1);
        expect(isStepByStepSolvable(puzzle)).toBe(true);
        const firstHint = findHintCore(puzzle, puzzle.initialReveals);
        expect(firstHint).not.toBeNull();
      }
    });
  }
});
