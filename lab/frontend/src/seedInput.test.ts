import { describe, expect, it } from "vitest";

import { parseSeedList } from "./seedInput";

describe("parseSeedList", () => {
  it("analyse listes et plages sans doublon", () => {
    expect(parseSeedList("11, 22, 33")).toEqual([11, 22, 33]);
    expect(parseSeedList("101-105")).toEqual([101, 102, 103, 104, 105]);
    expect(parseSeedList("1, 2-4, 2")).toEqual([1, 2, 3, 4]);
    expect(parseSeedList("  ")).toEqual([]);
  });
});
