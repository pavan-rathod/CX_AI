import React from "react";
import { Box, Chip, Typography } from "@mui/material";
import {
    ResponsiveContainer, PieChart, Pie, Cell, Tooltip, AreaChart, Area, XAxis, YAxis, CartesianGrid, BarChart, Bar,
} from "recharts";
import { sentimentColor } from "../../utils/helpers";
import EmptyState from "../common/EmptyState";
import { EMOTION_COLORS, PRIORITY_COLORS, periodLabel, shorten, titleCase } from "./palette";

const AXIS = { fontSize: 12, fill: "#64748b" };

export const SentimentDonut = ({ distribution = [], nss = 0 }) => {
    const data = distribution.filter((d) => d.count > 0);
    return (
        <Box>
            <Box sx={{ position: "relative", height: 230 }}>
                <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                        <Pie data={data} dataKey="count" nameKey="label" innerRadius={66} outerRadius={98} paddingAngle={2} stroke="none">
                            {data.map((d) => <Cell key={d.label} fill={sentimentColor(d.label)} />)}
                        </Pie>
                        <Tooltip formatter={(v, name, p) => [`${v} (${p.payload.pct}%)`, titleCase(String(name).toLowerCase())]} />
                    </PieChart>
                </ResponsiveContainer>
                <Box sx={{ position: "absolute", top: "50%", left: "50%", transform: "translate(-50%,-50%)", textAlign: "center", pointerEvents: "none" }}>
                    <Typography variant="h4" fontWeight={800} sx={{ color: nss >= 0 ? "#10b981" : "#ef4444", lineHeight: 1 }}>
                        {nss > 0 ? "+" : ""}{nss}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">Net sentiment</Typography>
                </Box>
            </Box>
            <Box sx={{ display: "flex", gap: 1, justifyContent: "center", flexWrap: "wrap", mt: 1 }}>
                {distribution.map((d) => (
                    <Chip key={d.label} size="small" label={`${titleCase(d.label.toLowerCase())} ${d.pct}%`}
                        sx={{ bgcolor: `${sentimentColor(d.label)}20`, color: sentimentColor(d.label), fontWeight: 700 }} />
                ))}
            </Box>
        </Box>
    );
};

export const TrendChart = ({ trend }) => {
    const points = (trend?.points || []).map((p) => ({ ...p, label: periodLabel(p.period, trend.granularity) }));
    if (points.length < 2) {
        return <EmptyState icon="ti-calendar-off" title="No time trend" subtitle="Include a date column to see how sentiment changes over time" />;
    }
    return (
        <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={points} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={AXIS} interval="preserveStartEnd" />
                <YAxis tick={AXIS} allowDecimals={false} />
                <Tooltip />
                <Area type="monotone" dataKey="negative" name="Negative" stackId="1" stroke="#ef4444" fill="#ef4444" fillOpacity={0.75} />
                <Area type="monotone" dataKey="neutral" name="Neutral" stackId="1" stroke="#94a3b8" fill="#94a3b8" fillOpacity={0.6} />
                <Area type="monotone" dataKey="positive" name="Positive" stackId="1" stroke="#10b981" fill="#10b981" fillOpacity={0.75} />
            </AreaChart>
        </ResponsiveContainer>
    );
};

export const EmotionBars = ({ data = [] }) => {
    const rows = data.filter((d) => d.count > 0).map((d) => ({ name: titleCase(d.emotion), key: d.emotion, count: d.count, pct: d.pct }));
    if (!rows.length) return <EmptyState icon="ti-mood-empty" title="No emotions detected" />;
    return (
        <ResponsiveContainer width="100%" height={Math.max(180, rows.length * 34)}>
            <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 24, left: 8, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis type="number" tick={AXIS} allowDecimals={false} />
                <YAxis type="category" dataKey="name" tick={AXIS} width={100} />
                <Tooltip formatter={(v, n, p) => [`${v} (${p.payload.pct}%)`, "Comments"]} />
                <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                    {rows.map((r) => <Cell key={r.key} fill={EMOTION_COLORS[r.key] || "#94a3b8"} />)}
                </Bar>
            </BarChart>
        </ResponsiveContainer>
    );
};

export const IssueBars = ({ issues = [] }) => {
    const rows = issues.slice(0, 8).map((i) => ({ name: shorten(i.label, 36), full: i.label, negative: i.negative, priority: i.priority, churn: i.churn_intent }));
    if (!rows.length) return <EmptyState icon="ti-circle-check" title="No problems found" subtitle="No negative feedback was detected" />;
    return (
        <ResponsiveContainer width="100%" height={Math.max(220, rows.length * 42)}>
            <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 28, left: 8, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis type="number" tick={AXIS} allowDecimals={false} />
                <YAxis type="category" dataKey="name" tick={{ ...AXIS, fontSize: 12 }} width={230} />
                <Tooltip formatter={(v, n, p) => [`${v} negative comments (${p.payload.priority} priority, ${p.payload.churn} may leave)`, p.payload.full]} />
                <Bar dataKey="negative" radius={[0, 6, 6, 0]}>
                    {rows.map((r) => <Cell key={r.full} fill={PRIORITY_COLORS[r.priority] || "#94a3b8"} />)}
                </Bar>
            </BarChart>
        </ResponsiveContainer>
    );
};

export const SegmentBars = ({ dimension }) => {
    const rows = (dimension?.values || []).map((v) => ({ ...v, name: shorten(v.value, 22) }));
    if (!rows.length) return null;
    return (
        <ResponsiveContainer width="100%" height={Math.max(160, rows.length * 38)}>
            <BarChart data={rows} layout="vertical" stackOffset="expand" margin={{ top: 4, right: 20, left: 8, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis type="number" tick={AXIS} tickFormatter={(v) => `${Math.round(v * 100)}%`} />
                <YAxis type="category" dataKey="name" tick={AXIS} width={110} />
                <Tooltip />
                <Bar dataKey="negative" name="Negative" stackId="s" fill="#ef4444" />
                <Bar dataKey="neutral" name="Neutral" stackId="s" fill="#94a3b8" />
                <Bar dataKey="positive" name="Positive" stackId="s" fill="#10b981" radius={[0, 6, 6, 0]} />
            </BarChart>
        </ResponsiveContainer>
    );
};
