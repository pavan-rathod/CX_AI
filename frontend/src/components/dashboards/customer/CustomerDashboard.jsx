// --------------------
// CUSTOMER DASHBOARD
// --------------------
import React, { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Grid, Typography, Box, Card, Chip, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, CardContent, Button, Alert } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { fetchCustomerDashboard } from "../../../store/slices/dashboardSlice";
import StatCard from "../../common/StatCard";
import SentimentBadge from "../../common/SentimentBadge";
import SeverityBadge from "../../common/SeverityBadge";
import LoadingSpinner from "../../common/LoadingSpinner";
import EmptyState from "../../common/EmptyState";
import { statusColor, fmtDate } from "../../../utils/helpers";

const CustomerDashboard = () => {
    const dispatch = useDispatch();
    const navigate = useNavigate();
    const { customer: data, loading, error } = useSelector((s) => s.dashboard);

    useEffect(() => { dispatch(fetchCustomerDashboard()); }, [dispatch]);

    if (loading && !data) return <LoadingSpinner message="Loading your dashboard..." />;

    const tickets = data?.tickets || [];
    const openCount = data?.open_tickets || 0;
    const feedback = data?.recent_feedback || [];

    return (
        <Box>
            <Box sx={{ display:"flex", justifyContent:"space-between", alignItems:"flex-start", mb:3, gap:2, flexWrap:"wrap" }}>
                <Box>
                    <Typography variant="h5" fontWeight={700} mb={0.5}>My Dashboard</Typography>
                    <Typography variant="body2" color="text.secondary">
                        Track your tickets and feedback history
                    </Typography>
                </Box>
                <Button variant="contained" onClick={() => navigate("/dashboard/feedback")}>
                    <i className="ti ti-message-plus" style={{ marginRight:8 }} />
                    Share feedback
                </Button>
            </Box>
            {error && !data && <Alert severity="error" sx={{ mb:2 }}>{error}</Alert>}

            <Grid container spacing={2.5} mb={3}>
                <Grid item xs={12} sm={6} md={3}>
                    <StatCard title="Open Tickets" value={openCount}
                    icon="ti-ticket" color="#f59e0b" subtitle="Awaiting resolution" />
                </Grid>

                <Grid item xs={12} sm={6} md={3}>
                    <StatCard title="Total Tickets" value={tickets.length} 
                    icon="ti-clipboard-list" color="#4f46e5" />
                </Grid>

                <Grid item xs={12} sm={6} md={3}>
                    <StatCard title="Feedback Submitted" value={feedback.length} 
                    icon="ti-message-dots" color="#06b6d4" />
                </Grid>

                <Grid item xs={12} sm={6} md={3}>
                    <StatCard title="Resolved" value={tickets.filter(t=>t.status === "resolved" || t.status === "closed").length}
                    icon="ti-circle-check" color="#10b981" />
                </Grid>
            </Grid>

            <Grid container spacing={2.5}>
                {/* Tickets table */}
                <Grid item xs={12} md={8}>
                    <Card>
                        <CardContent sx={{ p:3 }}>
                            <Typography variant="h6" fontWeight={600} mb={2}>My Tickets</Typography>
                            {tickets.length === 0
                                ? <EmptyState icon="ti-ticket" title="No tickets yet" 
                                    subtitle="Submit feedback to create a support ticket" />
                                : <TableContainer>
                                    <Table size="small">
                                        <TableHead>
                                            <TableRow>
                                                <TableCell>Subject</TableCell>
                                                <TableCell>Status</TableCell>
                                                <TableCell>Severity</TableCell>
                                                <TableCell>Created</TableCell>
                                            </TableRow>
                                        </TableHead>
                                        <TableBody>
                                            {tickets.map((t) => (
                                                <TableRow key={t.id} hover>
                                                    <TableCell>
                                                        <Typography variant="body2" fontWeight={500}
                                                        sx={{ maxWidth:240, overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap"}}>
                                                            {t.subject || "No subject"}
                                                        </Typography>
                                                    </TableCell>

                                                    <TableCell>
                                                        <Chip label={t.status?.replace("_"," ")} size="small"
                                                        sx={{ bgcolor:`${statusColor(t.status)}18`,
                                                              color: statusColor(t.status), fontWeight:600,
                                                              fontSize:11, textTransform:"capitalize" }} />
                                                    </TableCell>

                                                    <TableCell><SeverityBadge label={t.severity} /></TableCell>

                                                    <TableCell>
                                                        <Typography variant="caption" color="text.secondary">
                                                            {fmtDate(t.created_at)}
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
                </Grid>

                {/* Feedback sentiment history */}
                <Grid item xs={12} md={4}>
                    <Card sx={{ height:"100%" }}>
                        <CardContent sx={{ p:3 }}>
                            <Typography variant="h6" fontWeight={600} mb={2}>
                                My Feedback History 
                            </Typography>

                            {feedback.length === 0
                                ? <EmptyState icon="ti-message-dots" title="No feedback yet" />
                                : feedback.slice(0,8).map((f) => (
                                    <Box key={f.id} sx={{ display:"flex", justifyContent:"space-between", alignContent:"center", py:1, borderBottom:"1px solid #f1f5f9" }}>
                                        <Box>
                                            <SentimentBadge label={f.sentiment} />
                                            <Typography variant="caption" color="text.secondary" display="block" mt={0.3}>{fmtDate(f.created_at)}</Typography>
                                            {f.text && (
                                                <Typography variant="caption" display="block"
                                                sx={{ maxWidth:170, overflow:"hidden", textOverflow:"ellipsis", whiteSpace:"nowrap" }}>
                                                    {f.text}
                                                </Typography>
                                            )}
                                        </Box>
                                        <Chip label={f.status} size="small" variant="outlined" 
                                        sx={{ fontSize:10, textTransform:"capitalize" }} />
                                    </Box>
                                ))}
                        </CardContent>
                    </Card>
                </Grid>
            </Grid>
        </Box>
    );
};

export default CustomerDashboard;