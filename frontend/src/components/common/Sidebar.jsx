/**
 * SIDEBAR - role-aware navigation. Every path below has a matching route in App.jsx.
 */
import React from "react";
import { Drawer, Box, List, ListItemButton, ListItemText, Typography, Avatar, Divider, ListItemIcon } from "@mui/material";
import { useLocation, useNavigate } from "react-router-dom";
import { useSelector } from "react-redux";

export const DRAWER_WIDTH = 240;

const DASH = {
    customer: { label: "My Dashboard", icon: "ti-layout-dashboard", path: "/dashboard/customer" },
    agent: { label: "Agent Desk", icon: "ti-layout-dashboard", path: "/dashboard/agent" },
    leader: { label: "Team Overview", icon: "ti-users", path: "/dashboard/leader" },
    executive: { label: "Executive", icon: "ti-presentation-analytics", path: "/dashboard/executive" },
};
const TICKETS = { label: "Tickets", icon: "ti-ticket", path: "/dashboard/tickets" };
const FEEDBACK = { label: "Feedback", icon: "ti-message-dots", path: "/dashboard/feedback" };
const KB = { label: "Knowledge Base", icon: "ti-book", path: "/dashboard/kb" };
const INSIGHTS = { label: "Insights Studio", icon: "ti-report-analytics", path: "/dashboard/insights" };
const SETTINGS = { label: "Settings", icon: "ti-settings", path: "/dashboard/settings" };

const navByRole = {
    customer: [DASH.customer, FEEDBACK, TICKETS],
    agent: [DASH.agent, TICKETS, FEEDBACK, KB],
    team_leader: [DASH.leader, INSIGHTS, TICKETS, FEEDBACK, KB],
    manager: [DASH.leader, INSIGHTS, TICKETS, FEEDBACK, KB],
    executive: [DASH.executive, INSIGHTS, DASH.leader, TICKETS, FEEDBACK, KB],
    admin: [DASH.executive, INSIGHTS, DASH.leader, TICKETS, FEEDBACK, KB],
};

const Sidebar = ({ open }) => {
    const { user } = useSelector((s) => s.auth);
    const location = useLocation();
    const navigate = useNavigate();
    const role = user?.role || "customer";
    const navItems = [...(navByRole[role] || navByRole.customer), SETTINGS];

    return (
        <Drawer
            variant="persistent"
            open={open}
            sx={(theme) => ({
                width: open ? DRAWER_WIDTH : 0,
                flexShrink: 0,
                overflowX: "hidden",
                whiteSpace: "nowrap",
                
                transition: theme.transitions.create("width", {
                    easing: theme.transitions.easing.sharp,
                    duration: open
                        ? theme.transitions.duration.enteringScreen
                        : theme.transitions.duration.leavingScreen,
                }),

                "& .MuiDrawer-paper": {
                    width: DRAWER_WIDTH,
                    boxSizing: "border-box",
                    background: "linear-gradient(180deg,#1e1b4b 0%,#312e81 100%)",
                    color: "#e0e7ff",
                    border: "none",
                },
            })}
        >
            {/* Brand */}
            <Box sx={{ p: 3, pb: 2 }}>
                <Typography variant="h6" fontWeight={700} sx={{ color: "#fff", letterSpacing: 0.5 }}>
                    <i className="ti ti-brain" style={{ marginRight: 8, color: "#818cf8" }} />
                    CX AI
                </Typography>
                <Typography variant="caption" sx={{ color: "#a5b4fc", opacity: 0.8 }}>
                    Customer Intelligence
                </Typography>
            </Box>

            {/* User pill */}
            <Box sx={{ mx: 2, mb: 2, p: 1.5, bgcolor: "rgba(255,255,255,.08)", borderRadius: 2, display: "flex", alignItems: "center", gap: 1.5 }}>
                <Avatar sx={{ width: 32, height: 32, bgcolor: "#4f46e5", fontSize: 13, fontWeight: 700 }}>
                    {user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || "U"}
                </Avatar>
                <Box sx={{ overflow: "hidden" }}>
                    <Typography variant="caption" fontWeight={600} sx={{ color: "#e0e7ff", display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {user?.full_name || user?.email}
                    </Typography>
                    <Typography variant="caption" sx={{ color: "#a5b4fc", textTransform: "capitalize", fontSize: 10 }}>
                        {role.replace("_", " ")}
                    </Typography>
                </Box>
            </Box>

            <Divider sx={{ borderColor: "rgba(255,255,255,.1)", mx: 2, mb: 1 }} />

            {/* Nav */}
            <List dense sx={{ px: 1 }}>
                {navItems.map((item) => {
                    const active = location.pathname === item.path || (item.path === INSIGHTS.path && location.pathname.startsWith(INSIGHTS.path));
                    return (
                        <ListItemButton
                            key={item.path}
                            onClick={() => navigate(item.path)}
                            sx={{
                                borderRadius: 2, mb: 0.5, py: 1,
                                bgcolor: active ? "rgba(255,255,255,.15)" : "transparent",
                                "&:hover": { bgcolor: "rgba(255,255,255,.1)" },
                            }}
                        >
                            <ListItemIcon sx={{ minWidth: 36 }}>
                                <i className={`ti ${item.icon}`} style={{ fontSize: 18, color: active ? "#a5b4fc" : "#94a3b8" }} />
                            </ListItemIcon>
                            <ListItemText
                                primary={item.label}
                                primaryTypographyProps={{ fontSize: 13, fontWeight: active ? 600 : 400, color: active ? "#e0e7ff" : "#94a3b8" }}
                            />
                            {active && <Box sx={{ width: 3, height: 18, bgcolor: "#818cf8", borderRadius: 4 }} />}
                        </ListItemButton>
                    );
                })}
            </List>

            <Box sx={{ flexGrow: 1 }} />
            <Box sx={{ p: 2 }}>
                <Typography variant="caption" sx={{ color: "#6366f1", display: "block", textAlign: "center" }}>
                    CX AI v1.0.0
                </Typography>
            </Box>
        </Drawer>
    );
};

export default Sidebar;
