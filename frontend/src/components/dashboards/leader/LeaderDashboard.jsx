// -------------------------
// LEADER DASHBOARD
// -------------------------

import React, { useEffect, useState } from "react";
import { Grid, Typography, Box, Card, CardContent,
         ToggleButton, Chip, Alert,
         ToggleButtonGroup} from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { fetchLeaderDashboard, fetchTrends } from "../../../store/slices/dashboardSlice";
import StatCard from "../../common/StatCard";
import SentimentTrendChart from "../../charts/SentimentTrendChart";
import DeptBarChart from "../../charts/DeptBarChart";
import EmotionDonutChart from "../../charts/EmotionDonutChart";
import LoadingSpinner from "../../common/LoadingSpinner";
import { sentimentColor } from "../../../utils/helpers";

const SentimentPill = ({ label, count }) => (
    <Box sx={{ textAlign:"center", p:2, borderRadius:2, bgcolor: `${sentimentColor(label)}12`, flex:1 }}>
        <Typography variant="h5" fontWeight={700} sx={{ color:sentimentColor(label) }}>
            {count || 0}
        </Typography>
        <Typography variant="caption" sx={{ color:sentimentColor(label), fontWeight:600 }}>
            {label}
        </Typography>
    </Box>
);

const LeaderDashboard = () => {
    const dispatch = useDispatch();
    const { leader: data, trends, loading, error } = useSelector((s) => s.dashboard);
    const [period, setPeriod] = useState("7d");

    useEffect(() => {
        dispatch(fetchLeaderDashboard(period === "7d" ? 7 : period === "30d" ? 30 : 90));
        dispatch(fetchTrends(period));
    }, [dispatch, period]);

    if (loading && !data) return <LoadingSpinner message="Loading leader insights..." />;

    const sentiment = data?.sentiment_distribution || {};
    const depts = data?.complaints_by_department || {};
    const agentPerf = data?.agent_performance || {};
    const agentEntries = Object.entries(agentPerf).sort((a,b) => b[1]-a[1]);

    return (
        <Box>
            {/* Header */}
            <Box sx={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start", mb:3}}>
                <Box>
                    <Typography variant="h5" fontWeight={700} mb={0.5}>
                        Leader Insights 
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                        Team performance, complaint trends, and escalation monitoring
                    </Typography>
                </Box>
                <ToggleButtonGroup size="small" exclusive value={period} onChange={(_,v) => v && setPeriod(v)}>
                    {["7d","30d","90d"].map((p) => (
                        <ToggleButton key={p} value={p} sx={{ px:2, fontSize:12 }}>{p}</ToggleButton>
                    ))}
                </ToggleButtonGroup>
            </Box>

            {error && !data && <Alert severity="error" sx={{ mb:2 }}>{error}</Alert>}

            {/* Stat row */}
            <Grid container spacing={2.5} mb={3}>
                <Grid item xs={6} md={3}>
                    <StatCard title="Total Feedback" value={data?.total_feedback || 0}
                    icon="ti-message-dots" color="#4f46e5" subtitle={`Last ${period}`} />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Escalation" value={data?.escalation_count || 0}
                    icon="ti-alert-triangle" color="#ef4444" />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Negative Feedback" value={sentiment["NEGATIVE"] || 0} 
                    icon="ti-mood-sad" color="#f97316" />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Positive Feedback" value={sentiment["POSITIVE"] || 0} 
                    icon="ti-mood-happy" color="#10b981" />
                </Grid>
            </Grid>
            
            {/* Sentiment pills */}
            <Card sx={{ mb:2.5 }}>
                <CardContent sx={{ p:3 }}>
                    <Typography variant="h6" fontWeight={600} mb={2}>
                        Sentiment Distribution 
                    </Typography>
                    <Box sx={{ display:"flex", gap:2 }}>
                        <SentimentPill label="POSITIVE" count={sentiment["POSITIVE"]} />
                        <SentimentPill label="NEGATIVE" count={sentiment["NEGATIVE"]} />
                        <SentimentPill label="NEUTRAL" count={sentiment["NEUTRAL"]} />
                    </Box>
                </CardContent>
            </Card>

            <Grid container spacing={2.5}>
                {/* Sentiment trend */}
                <Grid item xs={12} md={8}>
                    <SentimentTrendChart data={trends?.trend || []} title="Sentiment Trend Over Time" />
                </Grid>

                {/* Escalation & agent summary */}
                <Grid item xs={12} md={4}>
                    <Card sx={{ mb:2.5 }}>
                        <CardContent sx={{ p:3 }}>
                            <Typography variant="h6" fontWeight={600} mb={2}>
                                Escalation Alert 
                            </Typography>
                            <Box sx={{ textAlign:"center", py:2 }}>
                                <Typography variant="h3" fontWeight={700}
                                sx={{ color: (data?.escalation_count || 0) > 5 ? "#ef4444":"#f59e0b" }}>
                                    {data?.escalation_count || 0}
                                </Typography>
                                <Typography variant="body2" color="text.secondary">escalated tickets</Typography>
                                {(data?.escalation_count||0) > 5 && (
                                    <Chip label="⚠️ Requires Attention" size="small"
                                    sx={{ mt:1, bgcolor:"#fee2e2", color:"#ef4444", fontWeight:600 }} />
                                )}
                            </Box>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardContent sx={{ p:3 }}>
                            <Typography variant="h6" fontWeight={600} mb={2}>
                                Agent Resolution Count 
                            </Typography>
                            {agentEntries.length === 0
                                ? <Typography variant="body2" color="text.secondary">No resolved tickets yet</Typography>
                                : agentEntries.slice(0,5).map(([agentId, count], i) => (
                                    <Box key={agentId} sx={{ display:"flex", alignItems:"center", justifyContent:"space-between", py:1, borderBottom:"1px solid #f1f5f9" }}>
                                        <Box sx={{ display:"flex", alignItems:"center", gap:1.5 }}>
                                            <Box sx={{ width:28, height:28, borderRadius:"50%", bgcolor:"#ede9fe", display:"flex", alignItems:"center", justifyContent:"center" }}>
                                                <Typography variant="caption" fontWeight={700} color="#4f46e5">
                                                    {i+1}
                                                </Typography>
                                            </Box>
                                            <Typography variant="body2" fontWeight={500}>
                                                Agent ...{agentId.slice(-6)}
                                            </Typography>
                                        </Box>
                                        <Chip label={`${count} resolved`} size="small"
                                        sx={{ bgcolor:"#d1fae5", color:"#059669", fontWeight:600, fontSize:11 }} />
                                    </Box>
                                ))
                            }
                        </CardContent>
                    </Card>
                </Grid>

                {/* Department breakdown */}
                <Grid item xs={12} md={8}>
                    <DeptBarChart data={depts} title="Complaints by Department" />
                </Grid>
                <Grid item xs={12} md={4}>
                    <EmotionDonutChart data={data?.emotion_distribution || {}} title="Customer Emotions" />
                </Grid>
            </Grid>
        </Box>
    );
};

export default LeaderDashboard;