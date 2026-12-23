function RecipeCookTimeFormat(
    rawMinutes: number,
    variant: "card" | "display" = "card"
): string {
    const hours = Math.floor(rawMinutes / 60);
    const minutes = rawMinutes % 60;

    if (variant === "card") {
        if (hours > 0 && minutes > 0) return `${hours}h ${minutes}m`;
        if (hours > 0) return `${hours}h`;
        return `${minutes}m`;
    }

    const hourLabel = hours === 1 ? "hour" : "hours";
    const minuteLabel = minutes === 1 ? "minute" : "minutes";

    if (hours > 0 && minutes > 0) {
        return `${hours} ${hourLabel} & ${minutes} ${minuteLabel}`;
    }
    if (hours > 0) {
        return `${hours} ${hourLabel}`;
    }
    return `${minutes} ${minuteLabel}`;
}

export default RecipeCookTimeFormat;