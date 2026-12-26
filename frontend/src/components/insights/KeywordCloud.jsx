import React from "react";
import { Box, Chip, Typography } from "@mui/material";

const sizeFor = (count, max) => 12 + Math.round((count / Math.max(max, 1)) * 10);

const Cloud = ({ title, terms = [], color }) => {
    const max = terms.length ? terms[0].count : 1;
    return (
        <Box sx={{ mb: 2 }}>
            <Typography variant="caption" fontWeight={700} sx={{ color, textTransform: "uppercase", letterSpacing: 0.5 }}>{title}</Typography>
            <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.8, mt: 0.8 }}>
                {terms.length === 0 && <Typography variant="body2" color="text.secondary">Not enough data</Typography>}
                {terms.map((t) => (
                    <Chip key={t.term} label={`${t.term} (${t.count})`} size="small"
                        sx={{ bgcolor: `${color}15`, color, fontWeight: 600, fontSize: sizeFor(t.count, max) }} />
                ))}
            </Box>
        </Box>
    );
};

const KeywordCloud = ({ keywords }) => (
    <Box>
        <Cloud title="Words in complaints" terms={keywords?.negative_words} color="#ef4444" />
        <Cloud title="Phrases in complaints" terms={keywords?.negative_phrases} color="#f97316" />
        <Cloud title="Words in praise" terms={keywords?.positive_words} color="#10b981" />
    </Box>
);

export default KeywordCloud;
