import React from "react";
import { Card, CardContent, Typography, Box, LinearProgress } from "@mui/material";
import { riskColor, riskLabel, fmtPercent } from "../../utils/helpers";

const ChurnGaugeChart = ({ data = [], title = "High Churn Risk Users" }) => {
    const top5 = data.slice(0, 5);
    return (
        <Card>
            <CardContent sx={{ p:3 }}>
                <Typography variant="h6" fontWeight={600} mb={0.5}>{title}</Typography>
                <Typography variant="caption" color="text.secondary" display="block" mb={2}>
                    Top users by churn probability score
                </Typography>
                {top5.length === 0
                    ? <Typography color="text.secondary" variant="body2">No high-risk users detected</Typography>
                    : top5.map((pred, i) => (
                        <Box key={i} mb={2}>
                            <Box sx={{ display:"flex", justifyContent:"space-between", mb:0.5 }}>
                                <Typography variant="caption" fontWeight={600} color="text.primary">
                                    Customer ...{pred.user_id?.slice(-6) || "-"}
                                </Typography>

                                <Typography variant="caption" fontWeight={700} sx={{ color: riskColor(pred.score) }}>
                                    {riskLabel(pred.score)} · {fmtPercent(pred.score)}
                                </Typography>
                            </Box>

                            <LinearProgress variant="determinate" value={(pred.score || 0) * 100} 
                                sx={{
                                    height:6, borderRadius:3,
                                    bgcolor: "#f1f5f9",
                                    "& .MuiLinearProgress-bar": { bgcolor: riskColor(pred.score), borderRadius:3 },
                                }}/>
                        </Box>
                    ))}
            </CardContent>
        </Card>
    );
};

export default ChurnGaugeChart;