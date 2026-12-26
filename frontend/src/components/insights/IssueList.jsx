import React from "react";
import { Accordion, AccordionDetails, AccordionSummary, Box, Button, Chip, Grid, Typography } from "@mui/material";
import SeverityBadge from "../common/SeverityBadge";
import { PRIORITY_COLORS } from "./palette";

const Quote = ({ ex }) => (
    <Box sx={{ p: 1.5, mb: 1, bgcolor: "#f8fafc", borderRadius: 2, borderLeft: "3px solid #cbd5e1" }}>
        <Typography variant="body2" sx={{ fontStyle: "italic" }}>&ldquo;{ex.text}&rdquo;</Typography>
        <Box sx={{ display: "flex", gap: 0.8, mt: 0.8, flexWrap: "wrap" }}>
            {ex.severity && <SeverityBadge label={ex.severity} />}
            {ex.churn && <Chip size="small" label="may leave" sx={{ bgcolor: "#fee2e2", color: "#b91c1c", fontWeight: 700, fontSize: 11 }} />}
            {ex.customer && <Chip size="small" variant="outlined" label={ex.customer} sx={{ fontSize: 11 }} />}
        </Box>
    </Box>
);

/** One expandable card per problem: what customers say, and the recommended solution. */
const IssueList = ({ issues = [], onExplore }) => (
    <Box>
        {issues.map((it) => {
            const color = PRIORITY_COLORS[it.priority] || "#94a3b8";
            const sol = it.solution || {};
            return (
                <Accordion key={it.key} defaultExpanded={it.rank <= 3} disableGutters elevation={0}
                    sx={{ border: "1px solid #e2e8f0", borderRadius: "12px !important", mb: 1.5, "&:before": { display: "none" }, breakInside: "avoid" }}>
                    <AccordionSummary expandIcon={<i className="ti ti-chevron-down" />}>
                        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, flexWrap: "wrap", width: "100%", pr: 1 }}>
                            <Box sx={{ width: 30, height: 30, borderRadius: "50%", bgcolor: `${color}20`, color, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: 13 }}>
                                {it.rank}
                            </Box>
                            <Box sx={{ flexGrow: 1, minWidth: 220 }}>
                                <Typography fontWeight={700}>{it.label}</Typography>
                                <Typography variant="caption" color="text.secondary">
                                    {it.negative} negative comments ({it.share_of_negative_pct}% of all complaints) &middot; owner: {sol.owner || it.owner}
                                </Typography>
                            </Box>
                            {it.churn_intent > 0 && <Chip size="small" label={`${it.churn_intent} may leave`} sx={{ bgcolor: "#fee2e2", color: "#b91c1c", fontWeight: 700 }} />}
                            <Chip size="small" label={`${it.priority} priority`} sx={{ bgcolor: `${color}20`, color, fontWeight: 700 }} />
                        </Box>
                    </AccordionSummary>
                    <AccordionDetails sx={{ pt: 0 }}>
                        <Grid container spacing={3}>
                            <Grid item xs={12} md={6}>
                                <Typography variant="subtitle2" fontWeight={700} mb={1}>What customers say</Typography>
                                {it.examples.map((ex, i) => <Quote key={i} ex={ex} />)}
                                {it.keywords?.length > 0 && (
                                    <Box sx={{ display: "flex", gap: 0.6, flexWrap: "wrap", mt: 1 }}>
                                        {it.keywords.map((k) => <Chip key={k} size="small" variant="outlined" label={k} sx={{ fontSize: 11 }} />)}
                                    </Box>
                                )}
                                {it.hotspot && (
                                    <Typography variant="body2" sx={{ mt: 1.5, color: "#b45309" }}>
                                        <i className="ti ti-map-pin" style={{ marginRight: 6 }} />
                                        Concentrated in <b>{it.hotspot.dimension}: {it.hotspot.value}</b> ({it.hotspot.share_pct}% of these complaints, but only {it.hotspot.overall_share_pct}% of all feedback).
                                    </Typography>
                                )}
                            </Grid>
                            <Grid item xs={12} md={6}>
                                <Typography variant="subtitle2" fontWeight={700} mb={0.5}>Recommended solution</Typography>
                                <Typography variant="body2" sx={{ mb: 1.2 }}>{sol.summary}</Typography>
                                <Box component="ol" sx={{ m: 0, pl: 2.5, "& li": { mb: 0.6, fontSize: 14 } }}>
                                    {(sol.actions || []).map((a, i) => <li key={i}>{a}</li>)}
                                </Box>
                                <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap", mt: 1.5 }}>
                                    <Chip size="small" icon={<i className="ti ti-clock" style={{ marginLeft: 8 }} />} label={sol.timeline} />
                                    <Chip size="small" icon={<i className="ti ti-target" style={{ marginLeft: 8 }} />} label={`Track: ${sol.kpi}`} />
                                </Box>
                                <Typography variant="body2" sx={{ mt: 1.5, color: "#047857", fontWeight: 600 }}>{sol.expected_impact}</Typography>
                                {onExplore && (
                                    <Button size="small" className="no-print" sx={{ mt: 1 }} onClick={() => onExplore(it.key)}>
                                        See all {it.count} comments
                                    </Button>
                                )}
                            </Grid>
                        </Grid>
                    </AccordionDetails>
                </Accordion>
            );
        })}
    </Box>
);

export default IssueList;
