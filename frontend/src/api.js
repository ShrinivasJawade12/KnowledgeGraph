const API = "http://localhost:8000";

export async function getSubjects() {
    const r = await fetch(`${API}/subjects`);
    return r.json();
}
export async function getGraph(sid, params = {}) {
    const q = new URLSearchParams(params).toString();
    const r = await fetch(`${API}/subjects/${sid}/graph?${q}`);
    return r.json();
}
export async function getConcept(id) {
    const r = await fetch(`${API}/concepts/${encodeURIComponent(id)}`);
    return r.json();
}
export async function generateStudyGuide(body) {
    const r = await fetch(`${API}/study-guide`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`study-guide failed: ${r.status}`);
    return r.json();
}
export async function generateRouteGuide(body) {
    const r = await fetch(`${API}/study-guide/route`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`route guide failed: ${r.status}`);
    return r.json();
}