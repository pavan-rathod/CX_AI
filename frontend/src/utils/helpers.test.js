import { riskLabel, roleHomePath, fmtPercent, isStaff } from "./helpers";

test("riskLabel thresholds match the backend", () => {
    expect(riskLabel(0.9)).toBe("HIGH");
    expect(riskLabel(0.5)).toBe("MEDIUM");
    expect(riskLabel(0.1)).toBe("LOW");
});

test("roleHomePath sends each role to its dashboard", () => {
    expect(roleHomePath("agent")).toBe("/dashboard/agent");
    expect(roleHomePath("executive")).toBe("/dashboard/executive");
    expect(roleHomePath(undefined)).toBe("/dashboard/customer");
});

test("fmtPercent and isStaff", () => {
    expect(fmtPercent(0.256)).toBe("25.6%");
    expect(isStaff("customer")).toBe(false);
    expect(isStaff("agent")).toBe(true);
});
