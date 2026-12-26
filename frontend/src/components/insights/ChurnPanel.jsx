import React from "react";
import { Box, Chip, Grid, LinearProgress, Table, TableBody, TableCell, TableHead, TableRow, Typography } from "@mui/material";
import EmptyState from "../common/EmptyState";
import SeverityBadge from "../common/SeverityBadge";

const ChurnPanel = ({ churn }) => {
    if (!churn || churn.count === 0) {
        return <EmptyState icon="ti-shield-check" title="No clear churn signals" subtitle="No comment says the customer plans to cancel, switch or leave" />;
    }
    return (
        <Grid container spacing={3}>
            <Grid item xs={12} md={4}>
                <Typography variant="h3" fontWeight={800} sx={{ color: "#ef4444" }}>{churn.count}</Typography>
                <Typography color="text.secondary" mb={2}>comments ({churn.pct}% of all feedback) say the customer may leave</Typography>
                <Typography variant="subtitle2" fontWeight={700} mb={1}>What is driving it</Typography>
                {churn.drivers.map((d) => (
                    <Box key={d.issue} sx={{ mb: 1.2 }}>
                        <Box sx={{ display: "flex", justifyContent: "space-between" }}>
                            <Typography variant="body2">{d.issue}</Typography>
                            <Typography variant="body2" fontWeight={700}>{d.count}</Typography>
                        </Box>
                        <LinearProgress variant="determinate" value={d.share_pct} sx={{ height: 7, borderRadius: 4, bgcolor: "#fee2e2", "& .MuiLinearProgress-bar": { bgcolor: "#ef4444" } }} />
                    </Box>
                ))}
            </Grid>
            <Grid item xs={12} md={8}>
                <Typography variant="subtitle2" fontWeight={700} mb={1}>In their own words</Typography>
                {churn.examples.slice(0, 4).map((ex, i) => (
                    <Box key={i} sx={{ p: 1.5, mb: 1, bgcolor: "#fef2f2", borderRadius: 2 }}>
                        <Typography variant="body2" sx={{ fontStyle: "italic" }}>&ldquo;{ex.text}&rdquo;</Typography>
                        <Box sx={{ display: "flex", gap: 0.8, mt: 0.8, flexWrap: "wrap" }}>
                            <Chip size="small" label={ex.issue} sx={{ fontSize: 11 }} />
                            {ex.severity && <SeverityBadge label={ex.severity} />}
                            {ex.customer && <Chip size="small" variant="outlined" label={ex.customer} sx={{ fontSize: 11 }} />}
                        </Box>
                    </Box>
                ))}
                {churn.at_risk_customers?.length > 0 && (
                    <>
                        <Typography variant="subtitle2" fontWeight={700} mt={2} mb={1}>Customers to contact first</Typography>
                        <Table size="small">
                            <TableHead>
                                <TableRow><TableCell>Customer</TableCell><TableCell>Churn mentions</TableCell><TableCell>Complaints</TableCell><TableCell>Main issue</TableCell></TableRow>
                            </TableHead>
                            <TableBody>
                                {churn.at_risk_customers.slice(0, 6).map((c) => (
                                    <TableRow key={c.customer}>
                                        <TableCell>{c.customer}</TableCell><TableCell>{c.churn_mentions}</TableCell>
                                        <TableCell>{c.negative_mentions}</TableCell><TableCell>{c.top_issue}</TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                    </>
                )}
                {churn.retention_actions?.length > 0 && (
                    <Box sx={{ mt: 2, p: 2, bgcolor: "#ecfdf5", borderRadius: 2 }}>
                        <Typography variant="subtitle2" fontWeight={700} mb={0.8} sx={{ color: "#047857" }}>Retention plan</Typography>
                        {churn.retention_actions.map((r) => <Typography key={r.driver} variant="body2" sx={{ mb: 0.6 }}>&bull; {r.action}</Typography>)}
                    </Box>
                )}
            </Grid>
        </Grid>
    );
};

export default ChurnPanel;
