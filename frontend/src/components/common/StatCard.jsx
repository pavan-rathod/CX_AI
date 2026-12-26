import React from "react";
import { Card, CardContent, Typography, Box, Avatar } from "@mui/material";

const StatCard = ({ title, value, subtitle, icon, color = "#4f46e5", trend }) => (
    <Card sx={{ height: "100%" }}>
        <CardContent sx={{ p: 3 }}>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                <Box>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>{title}</Typography>
                    <Typography variant="h4" fontWeight={700} color="text.primary">{value}</Typography>
                    {subtitle && (
                        <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: "block" }}>{subtitle}</Typography>
                    )}
                    {trend !== undefined && (
                        <Typography variant="caption" sx={{ color: trend >= 0 ? "#10b981" : "#ef4444", fontWeight: 600 }}>
                            {trend >= 0 ? "▲" : "▼"} {Math.abs(trend)}% vs last period
                        </Typography>
                    )}
                </Box>
                <Avatar sx={{ bgcolor: `${color}18`, width: 48, height: 48 }}>
                    <i className={`ti ${icon}`} style={{ fontSize: 22, color }} />
                </Avatar>
            </Box>
        </CardContent>
    </Card>
);

export default StatCard;
