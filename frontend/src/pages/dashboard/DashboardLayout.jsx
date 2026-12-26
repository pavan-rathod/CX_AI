// ---------------------------
// DASHBOARD LAYOUT WRAPPER
// ---------------------------
import React from "react";
import { Box, Toolbar } from "@mui/material";
import { useSelector } from "react-redux";
import Sidebar from "../../components/common/Sidebar";
import Topbar from "../../components/common/Topbar";
import SnackbarAlert from "../../components/common/SnackbarAlert";
import { useRealtimeFeedback } from "../../hooks/useRealtimeFeedback";
import { isStaff } from "../../utils/helpers";

const DashboardLayout = ({ children }) => {
    const { sidebarOpen } = useSelector((s) => s.ui);
    const { user } = useSelector((s) => s.auth);
    useRealtimeFeedback(isStaff(user?.role)); // live events are staff-only

    return (
        <Box sx={{ display: "flex", width: "100%", minHeight: "100vh", bgcolor: "#f8fafc", overflow: "hidden"}}>
            <Sidebar open={sidebarOpen} />
            <Box className="cx-main" sx={{
                flexGrow: 1,
                width: 0,
                minWidth: 0,
                // ml: sidebarOpen ? 0 : `${DRAWER_WIDTH}px`,
                // transition: "margin .25s",
                minHeight: "100vh",
            }}>
                <Topbar sidebarOpen={sidebarOpen} />
                <Toolbar />
                <Box sx={{ p: 3, width: "100%", boxSizing: "border-box"}}>{children}</Box>
            </Box>
            <SnackbarAlert />
        </Box>
    );
};

export default DashboardLayout;
