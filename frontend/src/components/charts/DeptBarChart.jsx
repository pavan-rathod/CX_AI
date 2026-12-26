import React from "react";
import { Card, CardContent, Typography, Box } from "@mui/material";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell } from "recharts";

const COLORS = ["#4f46e5","#7c3aed","#2563eb","#0891b2","#059669","#d97706","#dc2626"];

const DeptBarChart = ({ data = {}, title = "Complaints by Department" }) => {
    const chartData = Object.entries(data)
        .map(([name, value]) => ({ name: name || "Unknown", value }))
        .sort((a, b) => b.value - a.value);

    return (
        <Card>
        <CardContent sx={{ p:3 }}>
            <Typography variant="h6" fontWeight={600} mb={2}>{title}</Typography>
            {chartData.length === 0
                ? <Box sx={{ height:200, display:"flex", alignItems:"center", justifyContent:"center" }}>
                   <Typography color="text.secondary">No data available</Typography> 
                </Box>
                : <ResponsiveContainer width="100%" height={220} >
                    <BarChart data={chartData} margin={{ top:5, right:20, bottom:30, left:0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                        <XAxis dataKey="name" tick={{ fontSize:10, fill:"#64748b" }} tickLine={false} angle={-25} textAnchor="end" />
                        <YAxis tick={{ fontSize:11, fill:"#94a3b8" }} tickLine={false} axisLine={false} />
                        <Tooltip cursor={{ fill:"#f1f5f9" }} />
                        <Bar dataKey="value" radius={[6,6,0,0]} name="Complaints">
                            {chartData.map((_, i) => (
                                <Cell key={i} fill={COLORS[i % COLORS.length]} />
                            ))}
                        </Bar>
                    </BarChart>
                </ResponsiveContainer>
            }
        </CardContent>
        </Card>
    );
};

export default DeptBarChart;