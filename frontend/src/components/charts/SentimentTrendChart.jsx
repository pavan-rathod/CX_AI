import React from "react";
import { Card, CardContent, Typography, Box } from "@mui/material";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from "recharts";

const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload.length) return null;
    return (
        <Box sx={{ bgcolor:"#fff", border:"1px solid #e2e8f0", borderRadius:2, p:1.5, boxShadow:3 }}>
            <Typography variant="caption" fontWeight={700} display="block" mb={0.5}>
                {label}
            </Typography>
            {payload.map((p) => (
                <Typography key={p.name} variant="caption" display="block" sx={{ color:p.color }}>
                    {p.name}: {p.value}
                </Typography>
            ))}
        </Box>
    );
};

const SentimentTrendChart = ({ data=[], title="Sentiment Trend" }) => (
    <Card>
        <CardContent sx={{ p:3 }}>
            <Typography variant="h6" fontWeight={600} mb={2}>{title}</Typography>
            {data.length === 0
                ? <Box sx={{ height:200, display:"flex", alignItems:"center", justifyContent:"center" }}>
                    <Typography color="text.secondary">No trend data available</Typography>
                  </Box>
                : <ResponsiveContainer width="100%" height={220}>
                    <LineChart data={data} margin={{ top:5, right:20, bottom:5, left:0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                        <XAxis dataKey="day" tick={{ fontSize:11, fill:"#94a3b8" }} tickLine= {false} />
                        <YAxis tick={{ fontSize:11, fill:"#94a3b8" }} tickLine={false} axisLine={false} />
                        <Tooltip content={<CustomTooltip />} />
                        <Legend wrapperStyle={{ fontSize:12 }} />
                        <Line type="monotone" dataKey="POSITIVE" stroke="#10b981" strokeWidth={2.5} dot={false} name="Positive" />
                        <Line type="monotone" dataKey="NEGATIVE" stroke="#ef4444" strokeWidth={2.5} dot={false} name="Negative" />
                        <Line type="monotone" dataKey="NEUTRAL" stroke="#94a3b8" strokeWidth={2} dot={false} name="Neutral" strokeDasharray="4 4" />
                    </LineChart>
                </ResponsiveContainer>
            }
        </CardContent>
    </Card>
);

export default SentimentTrendChart;