// Plain-language labels + colorful (light-theme) palette.

export const REL_LABELS = {
    IS_A: "is a type of",
    PART_OF: "is part of",
    HAS_COMPONENT: "includes",
    HAS_SUBTOPIC: "covers",
    PREREQUISITE_OF: "learn before",
    USES: "uses",
    APPLIES_TO: "is used for",
    DERIVED_FROM: "builds on",
    RELATED_TO: "is related to",
};
export const relLabel = (t) => REL_LABELS[t] || (t || "").toLowerCase().replace(/_/g, " ");

export const TYPE_LABELS = {
    main_topic: "Main topic", subtopic: "Subtopic", algorithm: "Algorithm",
    technique: "Technique", model: "Model", math_concept: "Math concept",
    component: "Component", application: "Application",
    evaluation_metric: "Metric", other: "Other",
};
export const typeLabel = (t) => TYPE_LABELS[t] || t;

export const TYPE_COLORS = {
    main_topic: "#0EA5E9", subtopic: "#6366F1", algorithm: "#F97316",
    technique: "#0D9488", model: "#3B82F6", math_concept: "#F59E0B",
    component: "#EC4899", application: "#14B8A6",
    evaluation_metric: "#EF4444", other: "#94A3B8",
};

export const LEARNED_COLOR = "#22C55E";
export const PATH_COLOR = "#F59E0B";