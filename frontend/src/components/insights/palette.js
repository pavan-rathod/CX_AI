// Shared colours and small helpers for Insights Studio
export const PRIORITY_COLORS = { Immediate: "#ef4444", High: "#f97316", Medium: "#f59e0b", Monitor: "#94a3b8" };
export const EMOTION_COLORS = {
    anger: "#ef4444", frustration: "#f97316", disappointment: "#a855f7", urgency: "#eab308",
    happiness: "#10b981", excitement: "#06b6d4", satisfaction: "#22c55e", neutral: "#94a3b8",
};

export const titleCase = (s) => (s || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
export const shorten = (s, n = 34) => (s && s.length > n ? `${s.slice(0, n - 1)}\u2026` : s || "");

export const periodLabel = (period, granularity) => {
    const d = new Date(period);
    if (Number.isNaN(d.getTime())) return period;
    return granularity === "month"
        ? d.toLocaleDateString("en-US", { month: "short", year: "numeric" })
        : d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
};
