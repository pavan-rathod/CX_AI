import React from "react";
import { Chip } from "@mui/material";
import { sentimentColor, sentimentBg } from "../../utils/helpers";

const ICONS = { POSITIVE: "😊", NEGATIVE: "😠", NEUTRAL: "😐" };

const SentimentBadge = ({ label, size = "small" }) => {
    if (!label) return null;
    return (
        <Chip
            label={`${ICONS[label] || ""} ${label}`}
            size={size}
            sx={{
                bgcolor: sentimentBg(label),
                color: sentimentColor(label),
                fontWeight: 600,
                fontSize: size === "small" ? 11 : 13,
                border: `1px solid ${sentimentColor(label)}30`,
            }}
        />
    );
};

export default SentimentBadge;

