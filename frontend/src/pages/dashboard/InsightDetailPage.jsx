// ---------------------------
// INSIGHT DETAIL - the executive dashboard for one analysed file
// ---------------------------
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
    Alert, Box, Button, Card, CardContent, Chip, CircularProgress, Dialog, DialogActions, DialogContent, DialogContentText,
    DialogTitle, Grid, Table, TableBody, TableCell, TableHead, TableRow, Typography,
} from "@mui/material";
import { useNavigate, useParams } from "react-router-dom";
import { useDispatch } from "react-redux";
import api, { errorMessage } from "../../services/api";
import { showSnackbar } from "../../store/slices/uiSlice";
import StatCard from "../../components/common/StatCard";
import EmptyState from "../../components/common/EmptyState";
import { EmotionBars, IssueBars, SegmentBars, SentimentDonut, TrendChart } from "../../components/insights/InsightCharts";
import IssueList from "../../components/insights/IssueList";
import ChurnPanel from "../../components/insights/ChurnPanel";
import KeywordCloud from "../../components/insights/KeywordCloud";
import FeedbackExplorer from "../../components/insights/FeedbackExplorer";
import { PRIORITY_COLORS } from "../../components/insights/palette";
import { fmtDate } from "../../utils/helpers";

const Section = ({ title, subtitle, action, children }) => (
    <Card sx={{ mb: 2.5, breakInside: "avoid" }}>
        <CardContent sx={{ p: 3 }}>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 2, gap: 2 }}>
                <Box>
                    <Typography variant="h6" fontWeight={700}>{title}</Typography>
                    {subtitle && <Typography variant="body2" color="text.secondary">{subtitle}</Typography>}
                </Box>
                {action}
            </Box>
            {children}
        </CardContent>
    </Card>
);

const InsightDetailPage = () => {
    const { runId } = useParams();
    const navigate = useNavigate();
    const dispatch = useDispatch();
    const explorerRef = useRef(null);

    const [run, setRun] = useState(null);
    const [error, setError] = useState(null);
    const [preset, setPreset] = useState(null);
    const [confirmDelete, setConfirmDelete] = useState(false);

    const load = useCallback(async () => {
        setError(null);
        try {
            const { data } = await api.get(`/insights/${runId}`);
            setRun(data.data.run);
        } catch (err) {
            setError(errorMessage(err, "Could not load this analysis"));
        }
    }, [runId]);

    useEffect(() => { load(); }, [load]);

    const explore = (issueKey) => {
        setPreset({ issue: issueKey, sentiment: "NEGATIVE", nonce: Date.now() });
        explorerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    };
    const exploreChurn = () => {
        setPreset({ issue: "", sentiment: "", churn: true, nonce: Date.now() });
        explorerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    };

    const exportCsv = async () => {
        try {
            const res = await api.get(`/insights/${runId}/export`, { responseType: "blob" });
            const url = window.URL.createObjectURL(new Blob([res.data], { type: "text/csv" }));
            const a = document.createElement("a");
            a.href = url;
            a.download = `${(run.name || "analysis").replace(/[^\w-]+/g, "_")}_analysis.csv`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
        } catch (err) {
            dispatch(showSnackbar({ message: errorMessage(err, "Export failed"), severity: "error" }));
        }
    };

    const remove = async () => {
        try {
            await api.delete(`/insights/${runId}`);
            dispatch(showSnackbar({ message: "Analysis deleted", severity: "success" }));
            navigate("/dashboard/insights");
        } catch (err) {
            dispatch(showSnackbar({ message: errorMessage(err, "Could not delete"), severity: "error" }));
        }
    };

    if (error) {
        return (
            <Box>
                <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>
                <Button onClick={() => navigate("/dashboard/insights")}>Back to Insights Studio</Button>
            </Box>
        );
    }
    if (!run) return <Box sx={{ textAlign: "center", py: 10 }}><CircularProgress /></Box>;

    const s = run.summary || {};
    const k = s.kpis || {};
    const meta = s.meta || {};
    const es = s.executive_summary || { paragraphs: [], top_actions: [] };
    const issues = s.issues || [];
    const urgent = (k.critical_count || 0) + (k.high_count || 0);

    return (
        <Box sx={{ "@media print": { "& *": { WebkitPrintColorAdjust: "exact", printColorAdjust: "exact" } } }}>
            {/* Header */}
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 2, mb: 2.5 }}>
                <Box>
                    <Button size="small" className="no-print" onClick={() => navigate("/dashboard/insights")} sx={{ mb: 0.5, ml: -1 }}>
                        <i className="ti ti-arrow-left" style={{ marginRight: 6 }} />All analyses
                    </Button>
                    <Typography variant="h4" fontWeight={800}>{run.name}</Typography>
                    <Box sx={{ display: "flex", gap: 0.8, flexWrap: "wrap", mt: 1 }}>
                        <Chip size="small" label={`${meta.industry?.label}${meta.industry?.detected ? " (auto-detected)" : ""}`} sx={{ bgcolor: "#ede9fe", color: "#4f46e5", fontWeight: 600 }} />
                        <Chip size="small" variant="outlined" label={`${(k.total || 0).toLocaleString()} comments`} />
                        {meta.date_from && <Chip size="small" variant="outlined" label={`${fmtDate(meta.date_from)} to ${fmtDate(meta.date_to)}`} />}
                        <Chip size="small" variant="outlined" label={run.filename} />
                    </Box>
                </Box>
                <Box className="no-print" sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
                    <Button variant="outlined" onClick={exportCsv}><i className="ti ti-download" style={{ marginRight: 6 }} />Export CSV</Button>
                    <Button variant="contained" onClick={() => window.print()}><i className="ti ti-printer" style={{ marginRight: 6 }} />Print / Save PDF</Button>
                    <Button color="error" onClick={() => setConfirmDelete(true)}><i className="ti ti-trash" style={{ marginRight: 6 }} />Delete</Button>
                </Box>
            </Box>

            {meta.truncated && (
                <Alert severity="info" sx={{ mb: 2 }}>The file had {meta.rows_in_file.toLocaleString()} rows; the first {meta.rows_analysed.toLocaleString()} were analysed.</Alert>
            )}

            {(meta.warnings || []).map((w) => <Alert key={w} severity="warning" sx={{ mb: 2 }}>{w}</Alert>)}

            {/* Executive summary */}
            <Card sx={{ mb: 2.5, color: "#fff", background: "linear-gradient(135deg,#1e1b4b 0%,#4f46e5 100%)", breakInside: "avoid" }}>
                <CardContent sx={{ p: 3.5 }}>
                    <Typography variant="overline" sx={{ opacity: 0.8, letterSpacing: 1.2 }}>Executive summary</Typography>
                    <Typography variant="h5" fontWeight={800} sx={{ mb: 2, lineHeight: 1.3 }}>{es.headline}</Typography>
                    {es.paragraphs.map((p, i) => <Typography key={i} sx={{ mb: 1.2, opacity: 0.92 }}>{p}</Typography>)}
                    {es.top_actions.length > 0 && (
                        <Box sx={{ mt: 2, p: 2, bgcolor: "rgba(255,255,255,0.12)", borderRadius: 2 }}>
                            <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.8 }}>Recommended next steps</Typography>
                            {es.top_actions.map((a, i) => <Typography key={i} variant="body2" sx={{ mb: 0.6 }}>{i + 1}. {a}</Typography>)}
                        </Box>
                    )}
                    {es.ai_text && (
                        <Box sx={{ mt: 2, p: 2, bgcolor: "rgba(255,255,255,0.12)", borderRadius: 2 }}>
                            <Chip size="small" label={`AI-polished (${es.generated_by})`} sx={{ mb: 1, bgcolor: "#fff", color: "#4f46e5", fontWeight: 700 }} />
                            <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>{es.ai_text}</Typography>
                        </Box>
                    )}
                </CardContent>
            </Card>

            {/* KPIs */}
            <Grid container spacing={2.5} sx={{ mb: 0.5 }}>
                <Grid item xs={6} md={4} lg={2}><StatCard title="Comments analysed" value={(k.total || 0).toLocaleString()} subtitle={k.avg_rating ? `avg rating ${k.avg_rating}/${k.rating_scale}` : undefined} icon="ti-messages" color="#4f46e5" /></Grid>
                <Grid item xs={6} md={4} lg={2}><StatCard title="Negative" value={`${k.negative_pct}%`} subtitle={`${(k.negative || 0).toLocaleString()} comments`} icon="ti-mood-sad" color="#ef4444" /></Grid>
                <Grid item xs={6} md={4} lg={2}><StatCard title="Positive" value={`${k.positive_pct}%`} subtitle={`${(k.positive || 0).toLocaleString()} comments`} icon="ti-mood-happy" color="#10b981" /></Grid>
                <Grid item xs={6} md={4} lg={2}><StatCard title="Net sentiment" value={`${k.nss > 0 ? "+" : ""}${k.nss}`} subtitle="positive minus negative" icon="ti-scale" color={k.nss >= 0 ? "#10b981" : "#f97316"} /></Grid>
                <Grid item xs={6} md={4} lg={2}><StatCard title="May leave" value={(k.churn_intent_count || 0).toLocaleString()} subtitle={k.customers_at_risk != null ? `${k.customers_at_risk} customers at risk` : `${k.churn_intent_pct}% of comments`} icon="ti-door-exit" color="#ef4444" /></Grid>
                <Grid item xs={6} md={4} lg={2}><StatCard title="Urgent issues" value={urgent.toLocaleString()} subtitle={`${k.critical_count} critical, ${k.high_count} high`} icon="ti-alert-triangle" color="#f97316" /></Grid>
            </Grid>

            {/* Sentiment + trend */}
            <Grid container spacing={2.5} sx={{ mt: 0 }}>
                <Grid item xs={12} md={4}>
                    <Section title="Sentiment"><SentimentDonut distribution={s.sentiment_distribution} nss={k.nss} /></Section>
                </Grid>
                <Grid item xs={12} md={8}>
                    <Section title="Sentiment over time" subtitle={s.trend?.change ? `Negative feedback in the last 30 days: ${s.trend.change.recent_negative_pct}% (previous 30 days: ${s.trend.change.previous_negative_pct}%)` : undefined}>
                        <TrendChart trend={s.trend} />
                    </Section>
                </Grid>
            </Grid>

            {/* Problems + emotions */}
            <Grid container spacing={2.5}>
                <Grid item xs={12} md={7}>
                    <Section title="Biggest problems" subtitle="Negative comments per issue, coloured by priority">
                        <IssueBars issues={issues} />
                        <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap", mt: 1 }}>
                            {Object.entries(PRIORITY_COLORS).map(([label, color]) => (
                                <Box key={label} sx={{ display: "flex", alignItems: "center", gap: 0.6 }}>
                                    <Box sx={{ width: 10, height: 10, borderRadius: "3px", bgcolor: color }} /><Typography variant="caption">{label}</Typography>
                                </Box>
                            ))}
                        </Box>
                    </Section>
                </Grid>
                <Grid item xs={12} md={5}>
                    <Section title="How customers feel"><EmotionBars data={s.emotion_distribution} /></Section>
                </Grid>
            </Grid>

            {/* Churn */}
            <Section title="Churn risk" subtitle="Customers who say they may cancel, switch or leave"
                action={s.churn?.count > 0 ? <Button size="small" className="no-print" onClick={exploreChurn}>See these comments</Button> : null}>
                <ChurnPanel churn={s.churn} />
            </Section>

            {/* Action plan */}
            <Section title="Priority action plan" subtitle="What to fix first, who owns it, and what to measure">
                {(s.action_plan || []).length === 0
                    ? <EmptyState icon="ti-circle-check" title="Nothing urgent" subtitle="No negative issues were found" />
                    : (
                        <Box sx={{ overflowX: "auto" }}>
                            <Table size="small">
                                <TableHead>
                                    <TableRow><TableCell>#</TableCell><TableCell>Problem</TableCell><TableCell>Priority</TableCell><TableCell>Owner</TableCell><TableCell>First action</TableCell><TableCell>Timeline</TableCell><TableCell>Measure</TableCell></TableRow>
                                </TableHead>
                                <TableBody>
                                    {s.action_plan.map((a) => (
                                        <TableRow key={a.rank}>
                                            <TableCell>{a.rank}</TableCell>
                                            <TableCell sx={{ fontWeight: 600 }}>{a.issue}</TableCell>
                                            <TableCell><Chip size="small" label={a.priority} sx={{ bgcolor: `${PRIORITY_COLORS[a.priority]}20`, color: PRIORITY_COLORS[a.priority], fontWeight: 700 }} /></TableCell>
                                            <TableCell>{a.owner}</TableCell>
                                            <TableCell sx={{ minWidth: 260 }}>{a.action}</TableCell>
                                            <TableCell sx={{ whiteSpace: "nowrap" }}>{a.timeline}</TableCell>
                                            <TableCell>{a.kpi}</TableCell>
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                        </Box>
                    )}
            </Section>

            {/* Problems in detail */}
            <Section title="Every problem, with a recommended solution" subtitle="Playbook-based recommendations for the selected industry. Expand a problem to see what customers say and what to do.">
                {issues.length === 0
                    ? <EmptyState icon="ti-circle-check" title="No problems detected" />
                    : <IssueList issues={issues} onExplore={explore} />}
            </Section>

            {/* Strengths + keywords */}
            <Grid container spacing={2.5}>
                <Grid item xs={12} md={5}>
                    <Section title="What customers like" subtitle="Keep protecting these">
                        {(s.strengths || []).length === 0 && <Typography color="text.secondary">No clear strengths found.</Typography>}
                        {(s.strengths || []).map((st) => (
                            <Box key={st.key} sx={{ mb: 1.5 }}>
                                <Box sx={{ display: "flex", justifyContent: "space-between" }}>
                                    <Typography fontWeight={600}>{st.label}</Typography>
                                    <Chip size="small" label={`${st.count} (${st.share_pct}%)`} sx={{ bgcolor: "#d1fae5", color: "#047857", fontWeight: 700 }} />
                                </Box>
                                {st.examples[0] && <Typography variant="body2" color="text.secondary" sx={{ fontStyle: "italic" }}>&ldquo;{st.examples[0]}&rdquo;</Typography>}
                            </Box>
                        ))}
                    </Section>
                </Grid>
                <Grid item xs={12} md={7}>
                    <Section title="Most mentioned words"><KeywordCloud keywords={s.keywords} /></Section>
                </Grid>
            </Grid>

            {/* Segments */}
            {(s.dimensions || []).length > 0 && (
                <Grid container spacing={2.5}>
                    {s.dimensions.map((d) => (
                        <Grid item xs={12} md={6} key={d.name}>
                            <Section title={`Sentiment by ${d.name}`} subtitle={d.worst ? `Most negative: ${d.worst}` : undefined}><SegmentBars dimension={d} /></Section>
                        </Grid>
                    ))}
                </Grid>
            )}

            {/* Explorer */}
            <Box ref={explorerRef} className="no-print" sx={{ scrollMarginTop: "80px" }}>
                <Section title="Explore every comment" subtitle="Filter by sentiment, issue, severity or search the text">
                    <FeedbackExplorer runId={runId} issues={issues} preset={preset} />
                </Section>
            </Box>

            <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
                Columns used: text = {meta.columns?.text}{meta.columns?.date ? `, date = ${meta.columns.date}` : ""}{meta.columns?.rating ? `, rating = ${meta.columns.rating}` : ""}{meta.columns?.customer ? `, customer = ${meta.columns.customer}` : ""}.
                {" "}{meta.skipped} rows skipped (empty or too short). Analysis is rule-based and explainable; review before acting.
            </Typography>

            <Dialog open={confirmDelete} onClose={() => setConfirmDelete(false)}>
                <DialogTitle>Delete this analysis?</DialogTitle>
                <DialogContent><DialogContentText>"{run.name}" and all its analysed comments will be removed.</DialogContentText></DialogContent>
                <DialogActions>
                    <Button onClick={() => setConfirmDelete(false)}>Cancel</Button>
                    <Button color="error" onClick={remove}>Delete</Button>
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default InsightDetailPage;
