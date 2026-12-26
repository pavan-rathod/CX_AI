import React from "react";
import { Chip } from "@mui/material";
import { severityColor } from "../../utils/helpers";

const SeverityBadge = ({ label }) => {
    if (!label) return null;
    return (
        <Chip 
            label={label}
            size="small"
            sx={{
                bgcolor: `${severityColor(label)}18`,
                color: severityColor(label),
                fontWeight: 600,
                fontSize: 11,
                border: `1px solid ${severityColor(label)}30`,
            }}
        />
    );
};

export default SeverityBadge;