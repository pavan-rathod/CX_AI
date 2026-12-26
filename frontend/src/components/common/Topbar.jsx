import React, { useState } from "react";
import { AppBar, Toolbar, IconButton, Typography, Box, Badge, Menu, MenuItem, Avatar, Divider, Tooltip, Chip } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { useNavigate } from "react-router-dom";
import { toggleSidebar, markAllRead } from "../../store/slices/uiSlice";
import { logout } from "../../store/slices/authSlice";
import { disconnectSocket } from "../../services/socketService";
import { DRAWER_WIDTH } from "./Sidebar";

const severityIcon = (type) => ({ error: "🔴", warning: "🟡", info: "🔵", success: "🟢" }[type] || "⚪️");

const Topbar = ({ sidebarOpen }) => {
    const dispatch = useDispatch();
    const navigate = useNavigate();
    const { user } = useSelector((s) => s.auth);
    const { notifications } = useSelector((s) => s.ui);
    const unread = notifications.filter((n) => !n.read).length;

    const [accountAnchor, setAccountAnchor] = useState(null);
    const [notifAnchor, setNotifAnchor] = useState(null);

    const handleLogout = () => {
        setAccountAnchor(null);
        disconnectSocket();
        dispatch(logout());
        navigate("/login");
    };

    return (
        <AppBar
            position="fixed"
            elevation={0}
            sx={{
                width: sidebarOpen ? `calc(100% - ${DRAWER_WIDTH}px)` : "100%",
                ml: sidebarOpen ? `${DRAWER_WIDTH}px` : 0,
                bgcolor: "#fff",
                borderBottom: "1px solid #e2e8f0",
                transition: "width .25s, margin .25s",
            }}
        >
            <Toolbar sx={{ gap: 1 }}>
                <IconButton onClick={() => dispatch(toggleSidebar())} size="small">
                    <i className="ti ti-menu-2" style={{ fontSize: 20, color: "#64748b" }} />
                </IconButton>

                <Box sx={{ flexGrow: 1 }} />

                {/* Notification bell */}
                <Tooltip title="Notifications">
                    <IconButton onClick={(e) => { setNotifAnchor(e.currentTarget); dispatch(markAllRead()); }}>
                        <Badge badgeContent={unread} color="error" max={9}>
                            <i className="ti ti-bell" style={{ fontSize: 20, color: "#64748b" }} />
                        </Badge>
                    </IconButton>
                </Tooltip>

                <Menu
                    anchorEl={notifAnchor}
                    open={Boolean(notifAnchor)}
                    onClose={() => setNotifAnchor(null)}
                    PaperProps={{ sx: { width: 320, maxHeight: 400, borderRadius: 2 } }}
                >
                    <Box sx={{ px: 2, py: 1.5 }}>
                        <Typography variant="subtitle2" fontWeight={700}>Notifications</Typography>
                    </Box>
                    <Divider />
                    {notifications.length === 0
                        ? <MenuItem disabled><Typography variant="body2" color="text.secondary">No notifications</Typography></MenuItem>
                        : notifications.slice(0, 8).map((n) => (
                            <MenuItem key={n.id} sx={{ py: 1.5, gap: 1.5, alignItems: "flex-start", whiteSpace: "normal" }}>
                                <Box sx={{ fontSize: 16 }}>{severityIcon(n.type)}</Box>
                                <Box>
                                    <Typography variant="body2" fontWeight={600}>{n.title}</Typography>
                                    <Typography variant="caption" color="text.secondary">{n.message}</Typography>
                                </Box>
                            </MenuItem>
                        ))}
                </Menu>

                {/* User avatar menu */}
                <Tooltip title="Account">
                    <IconButton onClick={(e) => setAccountAnchor(e.currentTarget)} sx={{ p: 0.5 }}>
                        <Avatar sx={{ width: 34, height: 34, bgcolor: "#4f46e5", fontSize: 13, fontWeight: 700 }}>
                            {user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || "U"}
                        </Avatar>
                    </IconButton>
                </Tooltip>

                <Menu
                    anchorEl={accountAnchor}
                    open={Boolean(accountAnchor)}
                    onClose={() => setAccountAnchor(null)}
                    PaperProps={{ sx: { borderRadius: 2, mt: 1, minWidth: 200 } }}
                >
                    <Box sx={{ px: 2, py: 1.5 }}>
                        <Typography variant="body2" fontWeight={600}>{user?.full_name || "User"}</Typography>
                        <Typography variant="caption" color="text.secondary" display="block">{user?.email}</Typography>
                        <Chip
                            label={user?.role?.replace("_", " ")}
                            size="small"
                            sx={{ mt: 0.5, bgcolor: "#ede9fe", color: "#4f46e5", fontWeight: 600, fontSize: 10, textTransform: "capitalize" }}
                        />
                    </Box>
                    <Divider />
                    <MenuItem onClick={() => { setAccountAnchor(null); navigate("/dashboard/settings"); }}>
                        <i className="ti ti-settings" style={{ marginRight: 10, color: "#64748b" }} />
                        Settings
                    </MenuItem>
                    <MenuItem onClick={handleLogout} sx={{ color: "#ef4444" }}>
                        <i className="ti ti-logout" style={{ marginRight: 10 }} />
                        Logout
                    </MenuItem>
                </Menu>
            </Toolbar>
        </AppBar>
    );
};

export default Topbar;
