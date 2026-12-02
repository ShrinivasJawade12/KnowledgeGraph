// Tiny namespaced localStorage helpers.
const PREFIX = "studygraph_";

export const load = (key, def) => {
    try {
        const v = localStorage.getItem(PREFIX + key);
        return v == null ? def : JSON.parse(v);
    } catch {
        return def;
    }
};

export const save = (key, val) => {
    try {
        localStorage.setItem(PREFIX + key, JSON.stringify(val));
    } catch { /* ignore quota errors */ }
};