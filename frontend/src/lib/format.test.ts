import { describe, expect, it } from "vitest";

import { formatBRL, parseMoneyToCents } from "./format";

describe("money formatting", () => {
  it("converts decimal input to integer cents", () => {
    expect(parseMoneyToCents("125,90")).toBe(12_590);
  });

  it("rejects zero, negative, and non-numeric amounts", () => {
    expect(() => parseMoneyToCents("0")).toThrow();
    expect(() => parseMoneyToCents("-5")).toThrow();
    expect(() => parseMoneyToCents("abc")).toThrow();
  });

  it("formats cents as Brazilian currency", () => {
    expect(formatBRL(12_590)).toContain("125,90");
  });
});
