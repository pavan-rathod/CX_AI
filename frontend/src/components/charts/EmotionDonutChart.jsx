import React from "react";
import { Card, CardContent, Typography, Box } from "@mui/material";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from "recharts";

const EMOTION_COLORS = {
    anger:"#ef4444", frustration:"#f97316", happiness:"#10b981",
    excitement:"#06b6d4", satisfaction:"#4f46e5", disappointment:"#8b5cf6", urgency:"#f59e0b",
};

const EmotionDonutChart = ({ data = {}, title="Emotion Breakdown" }) => {
    const chartData = Object.entries(data).map(([name, value]) => ({
        name: name.charAt(0).toUpperCase() + name.slice(1),
        value: parseFloat((value * 100).toFixed(1)),
        color: EMOTION_COLORS[name] || "#94a3b8",
    })).filter((d) => d.value > 0);

    return (
        <Card>
            <CardContent sx={{ p:3 }}>
                <Typography variant="h6" fontWeight={600} mb={2}>{title}</Typography>
                {chartData.length === 0
                    ? <Box sx={{ height:200, display:"flex", alignItems:"center", justifyContent:"center" }}>
                        <Typography color="text.secondary">No emotion data</Typography>
                      </Box>
                    : <ResponsiveContainer width="100%" height={220}>
                        <PieChart>
                            <Pie data={chartData} cx="50%" innerRadius={55} outerRadius={85} paddingAngle={3} dataKey="value">
                                {chartData.map((entry, i) => (
                                    <Cell key={i} fill={entry.color} stroke="none" />
                                ))}
                            </Pie>
                            <Tooltip formatter={(v) => `${v}%`} />
                            <Legend iconType="circle" wrapperStyle={{ fontSize:11 }} />
                        </PieChart>
                    </ResponsiveContainer>
                }
            </CardContent>
        </Card>
    );
};

export default EmotionDonutChart;