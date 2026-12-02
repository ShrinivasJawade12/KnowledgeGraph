// Shortest path (BFS, undirected) over the raw edge list, and chapter colors.

export function shortestPath(edges, fromId, toId) {
    if (!fromId || !toId || fromId === toId) return null;
    const adj = {};
    edges.forEach((e) => {
        (adj[e.source] = adj[e.source] || []).push(e.target);
        (adj[e.target] = adj[e.target] || []).push(e.source);
    });
    const prev = {}, seen = new Set([fromId]), q = [fromId];
    while (q.length) {
        const x = q.shift();
        if (x === toId) break;
        (adj[x] || []).forEach((n) => {
            if (!seen.has(n)) { seen.add(n); prev[n] = x; q.push(n); }
        });
    }
    if (!seen.has(toId)) return null;
    const path = [toId];
    let c = toId;
    while (c !== fromId) {
        c = prev[c];
        if (c == null) return null;
        path.unshift(c);
    }
    return path;
}

const CHAPTER_PALETTE = [
    "#0EA5E9", "#0D9488", "#A855F7", "#F59E0B", "#EC4899", "#22C55E",
    "#6366F1", "#EF4444", "#14B8A6", "#F97316", "#8B5CF6", "#3B82F6",
    "#E11D48", "#84CC16", "#06B6D4",
];

export function chapterColor(chapter, chapters) {
    const i = chapters.indexOf(chapter);
    return CHAPTER_PALETTE[(i >= 0 ? i : 0) % CHAPTER_PALETTE.length];
}

// Consecutive-day activity streak (ending today or yesterday) from ISO dates.
export function dayStreak(isoDates) {
    if (!isoDates || !isoDates.length) return 0;
    const days = new Set(isoDates.map((d) => new Date(d).toDateString()));
    let streak = 0;
    const cur = new Date();
    if (!days.has(cur.toDateString())) cur.setDate(cur.getDate() - 1);
    while (days.has(cur.toDateString())) { streak++; cur.setDate(cur.getDate() - 1); }
    return streak;
}