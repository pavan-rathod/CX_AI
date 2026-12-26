// --------------------------
// EXECUTIVE DASHBOARD 
// --------------------------
import React, { useEffect, useState } from "react";
import { Grid, Typography, Box, Card, CardContent, Chip,
         ToggleButton, ToggleButtonGroup, Table, TableBody,
         TableCell, TableContainer, TableHead, TableRow, Alert } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { fetchExecutiveDashboard, fetchTrends } from "../../../store/slices/dashboardSlice";
import StatCard from "../../common/StatCard";
import SentimentTrendChart from "../../charts/SentimentTrendChart";
import ChurnGaugeChart from "../../charts/ChurnGaugeChart";
import LoadingSpinner from "../../common/LoadingSpinner";
import { riskColor, riskLabel, fmtPercent, fmtDate } from "../../../utils/helpers";

const RiskBadge = ({ score }) => (
    <Chip label={`${riskLabel(score)} ${fmtPercent(score)}`} size="small"
    sx={{ bgcolor:`${riskColor(score)}18`, color:riskColor(score),
    fontWeight:700, fontSize:11 }} />
);

const ExecutiveDashboard = () => {
    const dispatch = useDispatch();
    const { executive: data, trends, loading, error } = useSelector((s) => s.dashboard);
    const [period, setPeriod] = useState("30d");

    useEffect(() => {
        dispatch(fetchExecutiveDashboard(period === "7d" ? 7 : period === "30d" ? 30 : 90));
        dispatch(fetchTrends(period));
    }, [dispatch, period]);

    if (loading && !data) return <LoadingSpinner message="Loading executive intelligence..." />;

    const churnUsers = data?.high_churn_risk_users || [];
    const churnCount = data?.churn_risk_count || 0;
    const criticalCount = data?.critical_ticket_count || 0;
    const totalFeedback = data?.total_feedback_in_period || 0;
    const sentimentTrend = trends?.trend || [];
    const topDepts = (data?.top_departments || []).map((d) => d.department);

    return (
        <Box>
            {/* Header */}
            <Box sx={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start", mb:3 }}>
                <Box>
                    <Typography variant="h5" fontWeight={700} mb={0.5}>Executive Intelligence</Typography>
                    <Typography variant="body2" color="text.secondary">
                        Strategic business insights, churn risk, and revenue health
                    </Typography>
                </Box>
                <ToggleButtonGroup size="small" exclusive value={period}
                onChange={(_,v) => v && setPeriod(v)}>
                    {["7d","30d","90d"].map((p) => (
                        <ToggleButton key={p} value={p} sx={{ px:2, fontSize:12 }}>{p}</ToggleButton>
                    ))}
                </ToggleButtonGroup>
            </Box>

            {error && !data && <Alert severity="error" sx={{ mb:2 }}>{error}</Alert>}

            {/* Risk alert */}
            {churnCount >= 5 && (
                <Alert severity="error" sx={{ mb:2.5, borderRadius:2 }}
                icon={<i className="ti ti-alert-triangle" style={{ fontSize:20 }} />}>
                    <strong>{churnCount} customers</strong> are at high churn risk this period. Immediate retention action is recommended.
                </Alert>
            )}

            {/* KPI cards */}
            <Grid container spacing={2.5} mb={3}>
                <Grid item xs={6} md={3}>
                    <StatCard title="High Churn Risk" value={churnCount}
                    icon="ti-user-minus" color="#ef4444" subtitle={`Last ${period}`} />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Critical Tickets" value={criticalCount} 
                    icon="ti-alert-circle" color="#7c3aed" />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Total Feedback" value={totalFeedback}
                    icon="ti-message-dots" color="#4f46e5" subtitle={`Last ${period}`} />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Churn Risk Score"
                    value={churnUsers.length > 0
                        ? fmtPercent(churnUsers[0]?.score || 0) : "N/A"}
                    icon="ti-trending-up" color="#f59e0b"
                    subtitle="Top customer risk"/>
                </Grid>
            </Grid>

            <Grid container spacing={2.5}>
                {/* Sentiment trend */}
                <Grid item xs={12} md={8}>
                    <SentimentTrendChart data={sentimentTrend} title="Customer Sentiment Trend" />
                </Grid>

                {/* Churn gauge */}
                <Grid item xs={12} md={4}>
                    <ChurnGaugeChart data={churnUsers} title="Churn Risk Radar" />
                </Grid>

                {/* Churn risk table */}
                <Grid item xs={12}>
                    <Card>
                        <CardContent sx={{ p:3 }}>
                            <Box sx={{ display:"flex", alignItems:"center", gap:1.5, mb:2 }}>
                                <Typography variant="h6" fontWeight={600}>High-Risk Customer List</Typography>
                                {churnCount > 0 && (
                                    <Chip label={`${churnCount} at risk`} size="small" 
                                    sx={{ bgcolor:"#fee2e2", color:"#ef4444", fontWeight:700 }} />
                                )}
                            </Box>
                            {churnUsers.length === 0
                                ? (
                                    <Box sx={{ textAlign:"center", py:6 }} >
                                        <i className="ti ti-shield-check"
                                        style={{ fontSize:42, color:"#10b981", opacity:.6 }} />
                                        <Typography color="text.secondary" sx={{ mt:1 }}>
                                            No high-risk users detected - customer health looks good!
                                        </Typography>
                                    </Box>
                                )
                                : (
                                    <TableContainer>
                                        <Table size="small">
                                            <TableHead>
                                                <TableRow>
                                                    <TableCell>#</TableCell>
                                                    <TableCell>User ID</TableCell>
                                                    <TableCell>Churn Risk</TableCell>
                                                    <TableCell>Risk Level</TableCell>
                                                    <TableCell>Top Reasons</TableCell>
                                                    <TableCell>Predicted</TableCell>
                                                </TableRow>
                                            </TableHead>

                                            <TableBody>
                                                {churnUsers.slice(0,15).map((pred, i) => (
                                                    <TableRow key={pred.id || i} hover>
                                                        <TableCell>
                                                            <Typography variant="caption" color="text.secondary">
                                                                {i+1}
                                                            </Typography>
                                                        </TableCell>

                                                        <TableCell>
                                                            <Typography variant="body2" fontFamily="monospace" fontWeight={500}>
                                                                ...{pred.user_id?.slice(-10) || "-"}
                                                            </Typography>
                                                        </TableCell>

                                                        <TableCell>
                                                            <Box sx={{ display:"flex", alignItems:"center", gap:1 }}>
                                                                <Box sx={{ flex:1, height:6, borderRadius:3, bgcolor:"#f1f5f9", maxWidth:80 }}>
                                                                    <Box sx={{ width:`${(pred.score||0)*100}%`, height:"100%", borderRadius:3, bgcolor:riskColor(pred.score) }} />
                                                                </Box>
                                                                <Typography variant="caption" fontWeight={700}
                                                                sx={{ color:riskColor(pred.score)}}>
                                                                    {fmtPercent(pred.score)}
                                                                </Typography>
                                                            </Box>
                                                        </TableCell>

                                                        <TableCell><RiskBadge score={pred.score || 0} /></TableCell>
                                                        <TableCell>
                                                            {(pred.top_reasons || []).slice(0,2).map((r, ri) => (
                                                                <Chip key={ri} label={r} size="small" variant="outlined"
                                                                sx={{ mr:0.5, fontSize:10 }} />
                                                            ))}
                                                            {!pred.top_reasons?.length && (
                                                                <Typography variant="caption" color="text.secondary">-</Typography>
                                                            )}
                                                        </TableCell>

                                                        <TableCell>
                                                            <Typography variant="caption" color="text.secondary">
                                                                {fmtDate(pred.predicted_at)}
                                                            </Typography>
                                                        </TableCell>
                                                    </TableRow>
                                                ))}
                                            </TableBody>
                                        </Table>
                                    </TableContainer>
                                )
                            }
                        </CardContent>
                    </Card>
                </Grid>

                {/* AI Strategic Recommendation */}
                <Grid item xs={12}>
                    <Card sx={{ background:"linear-gradient(135deg,#1e1b4b,#312e81)", color:"#e0e7ff" }}>
                        <CardContent sx={{ p:3 }}>
                            <Box sx={{ display:"flex", alignItems:"center", gap:1.5, mb:2 }}>
                                <i className="ti ti-brain" style={{ fontSize:22, color:"#a5b4fc" }} />
                                <Typography variant="h6" fontWeight={700} sx={{ color:"#fff" }}>
                                    AI Strategic Recommendations 
                                </Typography>

                                <Chip label="Rule-based insights" size="small"
                                sx={{ bgcolor:"rgba(255,255,255,.1)", color:"#a5b4fc", fontWeight:600, fontSize:10 }} />
                            </Box>

                            <Grid container spacing={2}>
                                {[
                                    {
                                        icon:"ti-user-heart", title:"Retention Priority",
                                        text: churnCount > 0
                                            ? `${churnCount} customers show high churn signals. Proactive outreach (a personal call or a tailored offer) is recommended.`
                                            : "No customers are currently flagged as high churn risk. Keep monitoring sentiment trends.",
                                        color:"#f87171",
                                    },
                                    {
                                        icon:"ti-trending-up", title:"Sentiment Recovery",
                                        text: topDepts.length > 0
                                            ? `Most complaints in this period come from ${topDepts.join(", ")}. Prioritise SLA improvements and root-cause fixes there.`
                                            : "No complaint hot-spots detected in this period.",
                                        color:"#60a5fa",
                                    },
                                    {
                                        icon:"ti-building", title:"Operational Focus",
                                        text:`${criticalCount} critical tickets require executive escalation. 
                                        Recommend daily standups with department heads until resolved.`,
                                        color:"#34d399",
                                    },
                                ].map((rec) => (
                                    <Grid key={rec.title} item xs={12} md={4}>
                                        <Box sx={{ p:2, bgcolor:"rgba(255,255,255,.07)", borderRadius:2, border:"1px solid rgba(255,255,255,.1)", height:"100%" }}>
                                            <Box sx={{ display:"flex", alignItems:"center", gap:1, mb:1 }}>
                                                <i className={`ti ${rec.icon}`}
                                                style={{ fontSize:18, color:rec.color}} />
                                                <Typography variant="body2" fontWeight={700} sx={{ color:"#e0e7ff" }}>
                                                    {rec.title}
                                                </Typography>
                                            </Box>
                                            <Typography variant="caption" sx={{ color:"#a5b4fc", lineHeight:1.6 }}>
                                                {rec.text}
                                            </Typography>
                                        </Box>
                                    </Grid>
                                ))}
                            </Grid>
                        </CardContent>
                    </Card>
                </Grid>
            </Grid>
        </Box>
    );
};

export default ExecutiveDashboard;