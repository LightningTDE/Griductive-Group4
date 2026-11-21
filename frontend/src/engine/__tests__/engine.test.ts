import { describe, expect, it } from "vitest";
import { getUnitCells, isAdjacent, positionCode } from "../scopes";
import { cluePossible, evaluateClue, formatClueSegments } from "../clues";
import { findHintCore, validateVerdict, validateVerdictPublicOnly } from "../solver";
import type { GriductivePuzzle, Trait } from "../types";

function makeBoard(width: number, height: number, traits: Trait[]): GriductivePuzzle {
  const names = [
    "Ada", "Bea", "Cody", "Dora",
    "Eliza", "Franz", "Gus", "Hannah",
    "Ivy", "Jonas", "Kate", "Liam",
    "Mona", "Ned", "Owen", "Pete",
  ];
  const profs = ["Leader", "Manager", "Cook", "Pilot"];
  const cards = Array.from({ length: width * height }, (_, i) => ({
    name: names[i] ?? `P${i}`,
    profession: profs[i % profs.length],
    gender: (i % 2 === 0 ? "female" : "male") as "female" | "male",
    clue: { atom: "flavor", flavorId: i } as const,
  }));
  return {
    id: "test-puzzle",
    level: "3x3",
    seed: 1,
    width,
    height,
    difficulty: 1,
    traits,
    cards,
    initialReveals: [0],
  };
}

describe("scopes & coordinates", () => {
  it("computes position codes A1..C3", () => {
    expect(positionCode(0, 3)).toBe("A1");
    expect(positionCode(2, 3)).toBe("C1");
    expect(positionCode(3, 3)).toBe("A2");
    expect(positionCode(8, 3)).toBe("C3");
  });

  it("computes 8-way neighbors, corners, edges, between, and directional scopes", () => {
    const puzzle = makeBoard(3, 3, Array(9).fill("innocent"));
    expect(getUnitCells(puzzle, { kind: "neighbor", person: 4 })).toEqual([0, 1, 2, 3, 5, 6, 7, 8]);
    expect(getUnitCells(puzzle, { kind: "neighbor", person: 0 })).toEqual([1, 3, 4]);
    expect(getUnitCells(puzzle, { kind: "corner" })).toEqual([0, 2, 6, 8]);
    expect(getUnitCells(puzzle, { kind: "edge" })).toEqual([0, 1, 2, 3, 5, 6, 7, 8]);
    expect(getUnitCells(puzzle, { kind: "between", a: 0, b: 2 })).toEqual([1]);
    expect(getUnitCells(puzzle, { kind: "between", a: 0, b: 6 })).toEqual([3]);
    expect(getUnitCells(puzzle, { kind: "above", person: 7 })).toEqual([1, 4]);
    expect(getUnitCells(puzzle, { kind: "right", person: 3 })).toEqual([4, 5]);
    expect(isAdjacent(3, 0, 4)).toBe(true);
    expect(isAdjacent(3, 0, 2)).toBe(false);
  });
});

describe("clue evaluation & partial pruning", () => {
  it("evaluates exact counts and prunes impossible partial boards", () => {
    // 3x3: row 1 has 2 criminals (0, 1), 2 is innocent
    const traits: Trait[] = [
      "criminal", "criminal", "innocent",
      "innocent", "innocent", "innocent",
      "innocent", "innocent", "innocent",
    ];
    const puzzle = makeBoard(3, 3, traits);
    const clue = { atom: "number_of_traits_in_unit", unit: { kind: "row", row: 1 }, trait: "criminal", count: 2 } as const;

    const full = Int8Array.from(traits.map((t) => (t === "criminal" ? 1 : 0)));
    expect(evaluateClue(puzzle, clue, full)).toBe(true);

    // Partial: all 3 in row 1 marked innocent -> impossible for count 2
    const impossible = new Int8Array(9).fill(-1);
    impossible[0] = 0;
    impossible[1] = 0;
    impossible[2] = 0;
    expect(cluePossible(puzzle, clue, impossible)).toBe(false);

    // Partial: only cell 0 known criminal -> still possible
    const stillPossible = new Int8Array(9).fill(-1);
    stillPossible[0] = 1;
    expect(cluePossible(puzzle, clue, stillPossible)).toBe(true);
  });

  it("formats bilingual EN and VI clue strings with spotlight tokens", () => {
    const puzzle = makeBoard(3, 3, Array(9).fill("innocent"));
    const clue = {
      atom: "number_of_traits_in_unit",
      unit: { kind: "col", col: 3 },
      trait: "criminal",
      count: 0,
    } as const;
    const en = formatClueSegments(puzzle, clue, "en").map((s) => s.text).join("");
    const vi = formatClueSegments(puzzle, clue, "vi").map((s) => s.text).join("");
    expect(en.toLowerCase()).toContain("no criminals");
    expect(en).toContain("C");
    expect(vi.toLowerCase()).toContain("không có tội phạm");
    expect(vi).toContain("C");
  });
});

describe("CSP solver & no-guessing validation", () => {
  it("distinguishes forced-correct, ruled-out, and not-provable", () => {
    // 3x3 board where cell 0 reveals: "No criminals in row 1" -> cells 1,2 forced innocent!
    // Cell 3..8 are completely unconstrained yet.
    const traits: Trait[] = [
      "innocent", "innocent", "innocent",
      "criminal", "innocent", "innocent",
      "innocent", "criminal", "innocent",
    ];
    const puzzle = makeBoard(3, 3, traits);
    puzzle.cards[0].clue = {
      atom: "number_of_traits_in_unit",
      unit: { kind: "row", row: 1 },
      trait: "criminal",
      count: 0,
    };

    const revealed = [0];
    expect(validateVerdict(puzzle, revealed, 1, "innocent")).toEqual({ status: "forced-correct" });
    expect(validateVerdict(puzzle, revealed, 1, "criminal")).toEqual({ status: "ruled-out" });
    expect(validateVerdict(puzzle, revealed, 3, "criminal")).toEqual({ status: "not-provable" });
    expect(validateVerdict(puzzle, revealed, 3, "innocent")).toEqual({ status: "not-provable" });
  });

  it("finds a minimal clue set and forced target in findHintCore", () => {
    const traits: Trait[] = [
      "innocent", "innocent", "innocent",
      "criminal", "innocent", "innocent",
      "innocent", "criminal", "innocent",
    ];
    const puzzle = makeBoard(3, 3, traits);
    puzzle.cards[0].clue = {
      atom: "number_of_traits_in_unit",
      unit: { kind: "row", row: 1 },
      trait: "criminal",
      count: 0,
    };
    const hint = findHintCore(puzzle, [0]);
    expect(hint).not.toBeNull();
    expect(hint!.clueCards).toEqual([0]);
    expect([1, 2]).toContain(hint!.target);
  });

  it("enforces Information Hiding in validateVerdictPublicOnly without reading puzzle.traits", () => {
    const puzzle = makeBoard(3, 3, [
      "innocent", "innocent", "innocent",
      "criminal", "innocent", "innocent",
      "innocent", "criminal", "innocent",
    ]);
    puzzle.cards[0].clue = {
      atom: "number_of_traits_in_unit",
      unit: { kind: "row", row: 1 },
      trait: "criminal",
      count: 0,
    };

    // Deliberately corrupt hidden labels on unrevealed cells — public-only validator must ignore them!
    for (let i = 1; i < 9; i++) {
      puzzle.traits[i] = "criminal";
    }

    const revealedMap: Record<number, Trait> = { 0: "innocent" };
    expect(validateVerdictPublicOnly(puzzle, revealedMap, 1, "innocent")).toEqual({
      status: "forced-correct",
    });
    expect(validateVerdictPublicOnly(puzzle, revealedMap, 1, "criminal")).toEqual({
      status: "ruled-out",
    });
    expect(validateVerdictPublicOnly(puzzle, revealedMap, 3, "criminal")).toEqual({
      status: "not-provable",
    });
    expect(validateVerdictPublicOnly(puzzle, revealedMap, 3, "innocent")).toEqual({
      status: "not-provable",
    });
  });
});
