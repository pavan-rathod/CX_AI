import { useEffect } from "react";
import { useDispatch } from "react-redux";
import { connectSocket, disconnectSocket } from "../services/socketService";
import { addLiveItem } from "../store/slices/feedbackSlice";
import { addNotification, showSnackbar } from "../store/slices/uiSlice";

/** Subscribes staff users to live feedback / alert events pushed by the backend. */
export const useRealtimeFeedback = (enabled = true) => {
    const dispatch = useDispatch();

    useEffect(() => {
        if (!enabled) return undefined;
        const socket = connectSocket();

        socket.on("feedback.processed", (data) => {
            dispatch(addLiveItem(data));
            if (data.sentiment_label === "NEGATIVE") {
                dispatch(addNotification({
                    title: "Negative feedback received",
                    message: `${(data.text || "").slice(0, 60)}...`,
                    type: "warning",
                }));
            }
        });

        socket.on("alert.escalation", (data) => {
            dispatch(showSnackbar({ message: `Escalation alert: Ticket #${data.ticket_id}`, severity: "error" }));
            dispatch(addNotification({ title: "Escalation Alert", message: data.reason, type: "error" }));
        });

        socket.on("alert.high_churn", (data) => {
            dispatch(addNotification({
                title: "High Churn Risk",
                message: `${data.user_email} - score ${(data.score * 100).toFixed(0)}%`,
                type: "warning",
            }));
        });

        return () => {
            socket.off("feedback.processed");
            socket.off("alert.escalation");
            socket.off("alert.high_churn");
            disconnectSocket();
        };
    }, [dispatch, enabled]);
};
