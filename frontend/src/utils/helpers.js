export const sentimentColor = (label) => ({
    POSITIVE: "#10b981", NEGATIVE: "#ef4444", NEUTRAL: "#94a3b8",
}[label] || "#94a3b8");

export const sentimentBg = (label) => ({
    POSITIVE: "#d1fae5", NEGATIVE: "#fee2e2", NEUTRAL: "#f1f5f9",
}[label] || "#f1f5f9");

export const severityColor = (s) => ({
    LOW: "#10b981", MEDIUM: "#f59e0b", HIGH: "#ef4444", CRITICAL: "#7c3aed",
}[s] || "#94a3b8");

export const statusColor = (s) => ({
    open: "#f59e0b", in_progress: "#3b82f6", escalated: "#ef4444",
    resolved: "#10b981", closed: "#94a3b8",
}[s] || "#94a3b8");

export const roleHomePath = (role) => ({
    customer: "/dashboard/customer",
    agent: "/dashboard/agent",
    team_leader: "/dashboard/leader",
    manager: "/dashboard/leader",
    executive: "/dashboard/executive",
    admin: "/dashboard/executive",
}[role] || "/dashboard/customer");

export const fmtDate = (iso) => {
    if (!iso) return "-";
    return new Date(iso).toLocaleDateString("en-US", { month:"short", day:"numeric", year:"numeric" });
};

export const fmtDateTime = (iso) => {
    if (!iso) return "-";
    return new Date(iso).toLocaleString("en-US", { month:"short", day:"numeric", hour:"2-digit", minute:"2-digit" });
};

export const fmtPercent = (v) => `${((v || 0) * 100).toFixed(1)}%`;

export const riskColor = (score) => 
    score >= 0.7 ? "#ef4444" : score >= 0.4 ? "#f59e0b" : "#10b981";

export const riskLabel = (score) =>
    score >= 0.7 ? "HIGH" : score >= 0.4 ? "MEDIUM" : "LOW";
// Role groups (kept in sync with the backend's require_role lists)
export const AGENT_ROLES = ["agent", "team_leader", "manager", "executive", "admin"];
export const LEADER_ROLES = ["team_leader", "manager", "executive", "admin"];
export const EXECUTIVE_ROLES = ["executive", "admin"];
export const KB_EDITOR_ROLES = ["manager", "admin"];
export const isStaff = (role) => AGENT_ROLES.includes(role);
