import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import ForceGraph2D from "react-force-graph-2d";
import { useApp } from "../context/AppContext";
import FilterBar from "../components/FilterBar";
import NodePanel from "../components/NodePanel";
import { TYPE_COLORS, LEARNED_COLOR, PATH_COLOR, relLabel } from "../lib/labels";
import { shortestPath, chapterColor } from "../lib/graphUtils";

const eid = (x) => (x && typeof x === "object" ? x.id : x);

export default function MapScreen() {
    const { graph, graphLoaded, learned, toggleLearned, setStudyConcept, setStudyRoute } = useApp();
    const nav = useNavigate();
    const fg = useRef();

    const [f, setF] = useState({
        include_inferred: false, rel_type: "", min_confidence: 0,
        hideLearned: false, colorBy: "type", focus: false,
    });
    const [selected, setSelected] = useState(null);
    const [search, setSearch] = useState("");
    const [path, setPath] = useState({ from: "", to: "", nodes: null });
    const [dim, setDim] = useState({ w: window.innerWidth - 240, h: window.innerHeight - 260 });

    useEffect(() => {
        const r = () => setDim({ w: window.innerWidth - 240, h: window.innerHeight - 260 });
        window.addEventListener("resize", r);
        return () => window.removeEventListener("resize", r);
    }, []);

    const chapters = useMemo(
        () => [...new Set(graph.nodes.map((n) => n.primary_chapter).filter(Boolean))], [graph]);
    const relTypes = useMemo(
        () => [...new Set(graph.edges.map((e) => e.rel_type))].sort(), [graph]);
    const confirmedEdges = useMemo(
        () => graph.edges.filter((e) => !e.needs_review), [graph]);
    const nameById = useMemo(
        () => Object.fromEntries(graph.nodes.map((n) => [n.id, n.name])), [graph]);
    const pageById = useMemo(
        () => Object.fromEntries(graph.nodes.map(
            (n) => [n.id, n.pages && n.pages.length ? Math.min(...n.pages) : Infinity])), [graph]);

    // ---- parent topics: concepts that contain others ----
    const parentNodes = useMemo(() => {
        const s = new Set();
        graph.edges.forEach((e) => {
            if (e.rel_type === "HAS_SUBTOPIC" || e.rel_type === "HAS_COMPONENT") s.add(e.source);
            if (e.rel_type === "PART_OF" || e.rel_type === "IS_A") s.add(e.target);
        });
        let list = graph.nodes.filter((n) => s.has(n.id));
        if (list.length < 2) list = graph.nodes; // fallback
        return [...list].sort((a, b) => a.name.localeCompare(b.name));
    }, [graph]);

    // ---- prerequisites of the chosen "from" (to exclude from "to") ----
    const prereqSet = useMemo(() => {
        const pre = new Set();
        if (!path.from) return pre;
        const stack = [path.from];
        while (stack.length) {
            const x = stack.pop();
            graph.edges.forEach((e) => {
                if (e.rel_type === "PREREQUISITE_OF" && e.target === x && !pre.has(e.source)) {
                    pre.add(e.source); stack.push(e.source);
                }
            });
        }
        return pre;
    }, [path.from, graph]);

    // topics actually connected to the start topic (reachable via confirmed edges)
    const reachable = useMemo(() => {
        if (!path.from) return null;
        const adj = {};
        confirmedEdges.forEach((e) => {
            (adj[e.source] = adj[e.source] || []).push(e.target);
            (adj[e.target] = adj[e.target] || []).push(e.source);
        });
        const seen = new Set([path.from]);
        const q = [path.from];
        while (q.length) {
            const x = q.shift();
            (adj[x] || []).forEach((n) => { if (!seen.has(n)) { seen.add(n); q.push(n); } });
        }
        return seen;
    }, [path.from, confirmedEdges]);

    // Goal list: every topic RELATED to the start (reachable via confirmed edges),
    // subtopics included, ordered by learning sequence; only true prerequisites hidden.
    const toOptions = useMemo(() => {
        if (!path.from || !reachable) return [];
        return graph.nodes
            .filter((n) =>
                n.id !== path.from &&
                reachable.has(n.id) &&
                !prereqSet.has(n.id))
            .sort((a, b) => (pageById[a.id] ?? Infinity) - (pageById[b.id] ?? Infinity));
    }, [graph, path.from, reachable, prereqSet, pageById]);

    // ---- display graph (client-side filters) ----
    const data = useMemo(() => {
        const ns = graph.nodes.filter((n) => !(f.hideLearned && learned.has(n.id)));
        const keep = new Set(ns.map((n) => n.id));
        const es = graph.edges.filter((e) =>
            (f.include_inferred || !e.needs_review) &&
            (!f.rel_type || e.rel_type === f.rel_type) &&
            e.confidence >= f.min_confidence &&
            keep.has(e.source) && keep.has(e.target));
        return { nodes: ns.map((n) => ({ ...n })), links: es.map((e) => ({ ...e })) };
    }, [graph, f, learned]);

    const focusSet = useMemo(() => {
        if (!f.focus || !selected) return null;
        const s = new Set([selected]);
        graph.edges.forEach((e) => {
            if (e.source === selected) s.add(e.target);
            if (e.target === selected) s.add(e.source);
        });
        return s;
    }, [f.focus, selected, graph]);

    // breadcrumb + study order = textbook (page) order = learning order
    const learningOrder = useMemo(() =>
        path.nodes && path.nodes.length
            ? [...path.nodes].sort((a, b) => (pageById[a] ?? Infinity) - (pageById[b] ?? Infinity))
            : null,
        [path.nodes, pageById]);

    const pathSet = useMemo(() => (path.nodes ? new Set(path.nodes) : null), [path.nodes]);
    const pathPairs = useMemo(() => {
        const s = new Set();
        if (path.nodes) for (let i = 0; i < path.nodes.length - 1; i++) {
            s.add(path.nodes[i] + "|" + path.nodes[i + 1]);
            s.add(path.nodes[i + 1] + "|" + path.nodes[i]);
        }
        return s;
    }, [path.nodes]);

    const color = (n) => {
        if (pathSet && pathSet.has(n.id)) return PATH_COLOR;
        if (learned.has(n.id)) return LEARNED_COLOR;
        if (focusSet && !focusSet.has(n.id)) return "#CBD5E1";
        return f.colorBy === "chapter"
            ? chapterColor(n.primary_chapter, chapters)
            : (TYPE_COLORS[n.type] || TYPE_COLORS.other);
    };

    function focusSearch(q) {
        if (!q) return;
        const n = data.nodes.find((x) => x.name.toLowerCase().includes(q.toLowerCase()));
        if (n && fg.current) {
            fg.current.centerAt(n.x, n.y, 800);
            fg.current.zoom(4, 800);
            setSelected(n.id);
        }
    }

    function findPath() {
        const p = shortestPath(confirmedEdges, path.from, path.to);
        setPath((x) => ({ ...x, nodes: p || [] }));
        // zoom to the route (also forces a canvas repaint)
        if (p && p.length && fg.current) {
            const ps = new Set(p);
            setTimeout(() => fg.current.zoomToFit(700, 70, (node) => ps.has(node.id)), 120);
        }
    }

    function clearPath() { setPath({ from: "", to: "", nodes: null }); }

    function studyThisRoute() {
        setStudyRoute(learningOrder.map((id) => ({ id, name: nameById[id] })));
        setStudyConcept(null);
        nav("/study");
    }

    return (
        <div className="screen">
            <div className="screen-head">
                <h1>🗺️ Knowledge Map</h1>
                <input className="search" placeholder="🔍 Find a topic…" value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && focusSearch(search)} />
                <span className="stat">{data.nodes.length} topics · {data.links.length} links</span>
            </div>

            <FilterBar f={f} setF={setF} relTypes={relTypes} />

            <div className="pathbar">
                <span className="flabel">🧭 Learning path</span>
                <select value={path.from}
                    onChange={(e) => setPath({ from: e.target.value, to: "", nodes: null })}>
                    <option value="">Start topic…</option>
                    {parentNodes.map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
                </select>
                <span>→</span>
                <select value={path.to} disabled={!path.from}
                    onChange={(e) => setPath({ ...path, to: e.target.value, nodes: null })}>
                    <option value="">Goal topic…</option>
                    {toOptions.map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
                </select>
                <button onClick={findPath} disabled={!path.from || !path.to}>Find route</button>
                {path.nodes && <button className="link-btn" onClick={clearPath}>clear</button>}
            </div>

            {path.nodes && path.nodes.length === 0 &&
                <div className="info-strip">No route found between those two topics — try a different pair.</div>}
            {learningOrder && learningOrder.length > 0 &&
                <div className="route-strip">
                    <div className="route-line">
                        <b>Suggested learning order ({learningOrder.length} steps):</b>{" "}
                        {learningOrder.map((id, i) => (
                            <span key={id}>
                                {i > 0 && <span className="route-arrow"> → </span>}
                                <span className="route-step" onClick={() => setSelected(id)}>{nameById[id]}</span>
                            </span>
                        ))}
                    </div>
                    <button className="primary mini" onClick={studyThisRoute}>✨ Study this route</button>
                </div>}

            <div className="canvas light">
                {!graphLoaded
                    ? <div className="center">Loading your map…</div>
                    : <ForceGraph2D
                        ref={fg}
                        width={dim.w}
                        height={dim.h}
                        graphData={data}
                        backgroundColor="#F4F8FC"
                        nodeRelSize={6}
                        cooldownTicks={120}
                        nodeLabel={(n) =>
                            `<div style="max-width:260px;font:13px system-ui;color:#1e293b;background:#fff;
                   border:1px solid #e2e8f0;border-radius:8px;padding:8px 10px;box-shadow:0 4px 12px rgba(0,0,0,.08)">
                   <b>${n.name}</b><br/>
                   <span style="color:#64748b">${n.type || ""}</span><br/>${n.description || ""}
                 </div>`}
                        nodeCanvasObject={(node, ctx, scale) => {
                            const s = 6;
                            ctx.beginPath();
                            ctx.arc(node.x, node.y, s, 0, 2 * Math.PI);
                            ctx.fillStyle = color(node);
                            ctx.fill();
                            if (selected === node.id) {
                                ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 2 / scale; ctx.stroke();
                            }
                            if (scale > 1.5) {
                                ctx.font = `${11 / scale}px system-ui`;
                                ctx.fillStyle = "#334155";
                                ctx.textAlign = "center";
                                ctx.fillText(node.name, node.x, node.y + s + 11 / scale);
                            }
                        }}
                        nodePointerAreaPaint={(node, c, ctx) => {
                            ctx.fillStyle = c;
                            ctx.beginPath();
                            ctx.arc(node.x, node.y, 8, 0, 2 * Math.PI);
                            ctx.fill();
                        }}
                        linkColor={(l) =>
                            pathPairs.has(eid(l.source) + "|" + eid(l.target))
                                ? PATH_COLOR : (l.needs_review ? "#D6E0EC" : "#B6C4D6")}
                        linkWidth={(l) => pathPairs.has(eid(l.source) + "|" + eid(l.target)) ? 3 : 1}
                        linkDirectionalArrowLength={3}
                        linkDirectionalArrowRelPos={1}
                        linkLabel={(l) => relLabel(l.rel_type)}
                        onNodeClick={(n) => setSelected(n.id)}
                        onBackgroundClick={() => setSelected(null)}
                    />}
            </div>

            {selected &&
                <NodePanel
                    conceptId={selected}
                    learned={learned.has(selected)}
                    onToggleLearned={() => toggleLearned(selected)}
                    onBuild={(c) => { setStudyConcept(c); nav("/study"); }}
                    onSelect={(id) => setSelected(id)}
                    onClose={() => setSelected(null)}
                />}
        </div>
    );
}