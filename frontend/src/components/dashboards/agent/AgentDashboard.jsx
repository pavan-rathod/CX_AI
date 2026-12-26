// ---------------------------
// AGENT DASHBOARD
// ---------------------------
import React, { useEffect, useState } from "react";
import { Grid, Typography, Box, Card, CardContent, Chip, Button, Table, 
         TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, 
         CircularProgress, Alert, Divider } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { fetchAgentDashboard } from "../../../store/slices/dashboardSlice";
import { analyzeSentiment } from "../../../store/slices/feedbackSlice";
import StatCard from "../../common/StatCard";
import SentimentBadge from "../../common/SentimentBadge";
import SeverityBadge from "../../common/SeverityBadge";
import LoadingSpinner from "../../common/LoadingSpinner";
import EmptyState from "../../common/EmptyState";
import { statusColor, fmtDateTime } from "../../../utils/helpers";
import api from "../../../services/api";

const AgentDashboard = () => {
    const dispatch = useDispatch();
    const { agent: data, loading, error } = useSelector((s) => s.dashboard);
    const { analysis } = useSelector((s) => s.feedback);

    const [copilotText, setCopilotText] = useState("");
    const [resolution, setResolution] = useState(null);
    const [resolving, setResolving] = useState(false);
    const [analyzing, setAnalyzing] = useState(false);

    useEffect(() => {dispatch(fetchAgentDashboard()); }, [dispatch]);

    const handleAnalyze = async () => {
        if (!copilotText.trim()) return;
        setAnalyzing(true);
        await dispatch(analyzeSentiment(copilotText));
        setAnalyzing(false);
    };

    const handleResolve = async () => {
        if (!copilotText.trim()) return;
        setResolving(true);
        try {
            const { data: res } = await api.post("/rag/resolve", { text: copilotText });
            setResolution(res.data?.resolution);
        } catch { setResolution(null); }
        setResolving(false);
    };

    if (loading && !data) return <LoadingSpinner message="Loading agent dashboard..." />;

    const tickets = data?.assigned_tickets || [];
    const stats = data?.stats || {};
    const urgent = data?.urgent_feedback || [];

    return (
        <Box>
            <Typography variant="h5" fontWeight={700} mb={0.5}>
                Agent Dashboard 
            </Typography>
            <Typography variant="body2" color="text.secondary" mb={3}>
                Manage tickets and use AI Copilot for instant resolutions
            </Typography>
            {error && !data && <Alert severity="error" sx={{ mb:2 }}>{error}</Alert>}

            {/* Stats */}
            <Grid container spacing={2.5} mb={3}>
                <Grid item xs={6} md={3}>
                    <StatCard title="Open Tickets" value={stats.open || 0} icon="ti-ticket" color="#f59e0b" />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Escalated" value={stats.escalated || 0} icon="ti-alert-triangle" color="#ef4444" />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Resolved Today" value={stats.resolved_today || 0} icon="ti-circle-check" color="#10b981" />
                </Grid>
                <Grid item xs={6} md={3}>
                    <StatCard title="Active Tickets" value={tickets.length} icon="ti-clipboard-list" color="#4f46e5" />
                </Grid>
            </Grid>

            <Grid container spacing={2.5}>
                {/* Ticket queue */}
                <Grid item xs={12} lg={7}>
                    <Card>
                        <CardContent sx={{ p:3}}>
                            <Typography variant="h6" fontWeight={600} mb={2}>Assigned Tickets</Typography>
                            {tickets.length === 0
                                ? <EmptyState icon="ti-ticket" title="No tickets assigned" subtitle="Tickets will appear here when assigned" />
                                : <TableContainer>
                                    <Table size="small">
                                        <TableHead>
                                            <TableRow>
                                                <TableCell>Subject</TableCell>
                                                <TableCell>Status</TableCell>
                                                <TableCell>Severity</TableCell>
                                                <TableCell>Department</TableCell>
                                                <TableCell>Created</TableCell>
                                            </TableRow>
                                        </TableHead>
                                        <TableBody>
                                            {tickets.map((t) => (
                                                <TableRow key={t.id} hover>
                                                    <TableCell>
                                                        <Typography variant="body2" fontWeight={500}
                                                        sx={{ maxWidth:200, overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap"}}>
                                                            {t.subject || "No subject"}
                                                        </Typography>
                                                    </TableCell>

                                                    <TableCell>
                                                        <Chip label={t.status?.replace("_"," ")} size="small"
                                                        sx={{ bgcolor:`${statusColor(t.status)}18`,
                                                              color:statusColor(t.status), fontWeight:600,
                                                              fontSize:10, textTransform:"capitalize" }} />
                                                    </TableCell>
                                                    <TableCell><SeverityBadge label={t.severity} /></TableCell>
                                                    <TableCell>
                                                        <Typography variant="caption" color="text.secondary">
                                                            {t.department || "-"}
                                                        </Typography>
                                                    </TableCell>
                                                    <TableCell>
                                                        <Typography variant="caption" color="text.secondary">
                                                            {fmtDateTime(t.created_at)}
                                                        </Typography>
                                                    </TableCell>
                                                </TableRow>
                                            ))}
                                        </TableBody>
                                    </Table>
                                </TableContainer>
                            }
                        </CardContent>
                    </Card>

                    {/* Urgent negative feedback */}
                    {urgent.length > 0 && (
                        <Card sx={{ mt:2.5 }}>
                            <CardContent>
                                <Box sx={{ display:"flex", alignItems:"center", gap:1, mb:2 }}>
                                    <Typography variant="h6" fontWeight={600}>Urgent Negative Feedback</Typography>
                                    <Chip label={urgent.length} size="small"
                                    sx={{ bgcolor:"#fee2e2", color:"#ef4444", fontWeight:700 }} />
                                </Box>
                                {urgent.map((f) => (
                                    <Box key={f.id} sx={{ p:1.5, mb:1, bgcolor:"#fff5f5", borderRadius:2, border:"1px solid #fecaca" }}>
                                        <Box sx={{ display:"flex", justifyContent:"space-between", mb:0.5 }}>
                                            <SentimentBadge label={f.sentiment_label} />
                                            <Typography variant="caption" color="text.secondary">
                                                {fmtDateTime(f.created_at)}
                                            </Typography>
                                        </Box>
                                        <Typography variant="body2" sx={{ mt:0.5 }}>
                                            {f.raw_text?.slice(0,100)}...
                                        </Typography>
                                    </Box>
                                ))}
                            </CardContent>
                        </Card>
                    )}
                </Grid>

                {/* AI Copilot panel */}
                <Grid item xs={12} lg={5}>
                    <Card sx={{ position:"sticky", top:80 }}>
                        <CardContent sx={{ p:3 }}>
                            <Box sx={{ display:"flex", alignItems:"center", gap:1, mb:2 }}>
                                <i className="ti ti-robot" style={{ fontSize:22, color:"#4f46e5" }} />
                                <Typography variant="h6" fontWeight={600}>AI Copilot</Typography>
                                <Chip label="BETA" size="small" 
                                sx={{ bgcolor:"#ede9fe", color:"#4f46e5", fontWeight:700, fontSize:10 }} />
                            </Box>
                            <Typography variant="caption" color="text.secondary" display="block" mb={2}>
                                Paste a customer complaint to get instant AI analysis and resolution
                            </Typography>
                            <TextField fullWidth multiline rows={4} placeholder="Paste a customer complaint here..." 
                            value={copilotText} onChange={(e) => setCopilotText(e.target.value)} sx={{ mb:1.5 }} size="small"/>

                            <Box sx={{ display:"flex", gap:1, mb:2 }}>
                                <Button variant="outlined" size="small" onClick={handleAnalyze}
                                disabled={analyzing || !copilotText.trim()} sx={{ flex:1 }}>
                                    {analyzing ? <CircularProgress size={14} sx={{ mr:1 }} /> : null}
                                    Analyse Sentiment 
                                </Button>
                                <Button variant="contained" size="small" onClick={handleResolve}
                                disabled={resolving || !copilotText.trim()} sx={{ flex:1 }}>
                                    {resolving ? <CircularProgress size={14} sx={{ mr:1, color:"#fff" }} /> : null}
                                    Generate Resolution 
                                </Button>
                            </Box>

                            {/* Sentiment analysis result */}
                            {analysis && (
                                <Box sx={{ p:2, bgcolor:"#f8fafc", borderRadius:2, mb:2 }}>
                                    <Typography variant="caption" fontWeight={700} color="text.secondary" display="block" mb={1}>SENTIMENT ANALYSIS</Typography>
                                    <Box sx={{ display:"flex", gap:1, flexWrap:"wrap", mb:1 }}>
                                        <SentimentBadge label={analysis.sentiment_label} />
                                        <Chip label={`${((analysis.sentiment_score || 0)*100).toFixed(0)}% confidence`}
                                        size="small" variant="outlined" sx={{ fontSize:11 }} />
                                        {analysis.emotion && (
                                            <Chip label={analysis.emotion} size="small" 
                                            sx={{ bgcolor:"#ede9fe", color:"#4f46e5", fontSize:11, textTransform:"capitalize" }} />
                                        )}
                                    </Box>
                                    {analysis.stub && (
                                        <Alert severity="info" sx={{ mt:1, py:0, fontSize:11 }}>
                                            Built-in rule-based engine. Set NLP_USE_TRANSFORMERS=true (or USE_NLP_SERVICE=true) for transformer models.
                                        </Alert>
                                    )}
                                </Box>
                            )}

                            {/* Resolution result */}
                            {resolution && (
                                <>
                                    <Divider sx={{ my:1.5 }} />
                                    <Box sx={{ p:2, bgcolor:"#f0fdf4", borderRadius:2, border:"1px solid #bbf7d0" }}>
                                        <Box sx={{ display:"flex", alignItems:"center", gap:1, mb:1 }}>
                                            <i className="ti ti-sparkles" style={{ color:"#10b981", fontSize:16 }} />
                                            <Typography variant="caption" fontWeight={700} color="#10b981">
                                                AI SUGGESTED RESOLUTION 
                                            </Typography>
                                        </Box>
                                        <Typography variant="body2" sx={{ lineHeight:1.7, whiteSpace:"pre-wrap" }}>
                                            {typeof resolution === "string"
                                                ? resolution
                                                : resolution?.resolution || JSON.stringify(resolution, null, 2)
                                            }
                                        </Typography>
                                        <Button size="small" variant="outlined" color="success"
                                        sx={{ mt:1.5, fontSize:11 }}
                                        onClick={() => navigator.clipboard.writeText(
                                            typeof resolution === "string" ? resolution : resolution.resolution || ""
                                        )}>
                                            <i className="ti ti-copy" style={{ marginRight:4 }} />
                                            Copy to clipboard
                                        </Button>
                                    </Box>
                                </>
                            )}
                        </CardContent>
                    </Card>
                </Grid>
            </Grid>
        </Box>
    );
};

export default AgentDashboard;