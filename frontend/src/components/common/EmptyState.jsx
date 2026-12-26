import React from "react";
import { Box, Typography } from "@mui/material";

const EmptyState = ({ icon = "ti-inbox", title = "No data", subtitle = "" }) => (
    <Box sx={{ textAlign: "center", py: 8, color: "text.secondary" }}>
        <i className={`ti ${icon}`} style={{ fontSize: 48, opacity: 0.3 }} />
        <Typography variant="h6" sx={{ mt: 2, opacity: 0.5 }}>{title}</Typography>
        {subtitle && <Typography variant="body2" sx={{ opacity: 0.4 }}>{subtitle}</Typography>}
    </Box>
);

export default EmptyState;
