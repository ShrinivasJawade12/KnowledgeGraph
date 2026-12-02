import { useEffect, useMemo, useState } from "react";
import { getConcept } from "../api";
import { useApp } from "../context/AppContext";
import { relLabel, typeLabel } from "../lib/labels";

// Relationships that imply a dependency (what to learn first):
//   X -[rel]-> Y  means Y is a prerequisite of X
const DEP_FORWARD = new Set(["USES", "DERIVED_FROM", "IS_A"]);
//   Y -[rel]-> X  means Y is a prerequisite of X
const DEP_BACKWARD = new Set(["PREREQUISITE_OF", "HAS_SUBTOPIC", "HAS_COMPONENT"]);

export default function NodePanel({ conceptId, learned, onToggleLearned, onBuild, onSelect, onClose }) {
    const { graph } = useApp();
    const [c, setC] = useState(null);

    useEffect(() => {
        setC(null);
        getConcept(conceptId).then(setC).catch(() => setC(null));
    }, [conceptId]);

    const pageOf = (id) => {
        const n = graph.nodes.find((x) => x.id === id);
        return n?.pages?.length ? Math.min(...n.pages) : Infinity;
    };
    const nameOf = (id) => graph.nodes.find((x) => x.id === id)?.name || id;

    // ---- prerequisites: relationship-implied first, then earlier connected topics ----
    const prereqs = useMemo(() => {
        const myPage = pageOf(conceptId);
        const m = new Map(); // id -> reason label
        graph.edges.forEach((e) => {
            if (e.source === conceptId && DEP_FORWARD.has(e.rel_type) && !m.has(e.target))
                m.set(e.target, relLabel(e.rel_type));
            if (e.target === conceptId && DEP_BACKWARD.has(e.rel_type) && !m.has(e.source))
                m.set(e.source, relLabel(e.rel_type));
        });
        // broaden: any connected topic that comes earlier in the book
        graph.edges.forEach((e) => {
            const other = e.source === conceptId ? e.target
                : e.target === conceptId ? e.source : null;
            if (other && !m.has(other) && pageOf(other) < myPage)
                m.set(other, "comes earlier in the textbook and connects to");
        });
        return [...m.entries()].sort((a, b) => pageOf(a[0]) - pageOf(b[0])).slice(0, 10);
    }, [graph, conceptId]);

    if (!c)
        return (
            <div className="panel">
                <button className="x" onClick={onClose}>×</button>
                <div className="center">Loading…</div>
            </div>
        );

    const groups = {};
    (c.neighbors || []).forEach((n) => {
        const label = n.direction === "out" ? `${relLabel(n.rel_type)} →` : `← ${relLabel(n.rel_type)}`;
        (groups[label] = groups[label] || []).push(n);
    });

    return (
        <div className="panel">
            <button className="x" onClick={onClose}>×</button>
            <span className="type-pill">{typeLabel(c.type)}</span>
            <h3>{c.name}</h3>
            <p className="desc">{c.description}</p>
            {c.aliases?.length > 0 && <div className="aliases">Also called: {c.aliases.join(", ")}</div>}
            {c.pages?.length > 0 && <div className="pages">📄 Pages {c.pages.join(", ")}</div>}

            <div className="prereq">
                <h4>📚 Learn these first</h4>
                {prereqs.length > 0
                    ? <div className="prereq-chips">
                        {prereqs.map(([id, reason]) => (
                            <button key={id} className="prereq-chip"
                                title={`${c.name} ${reason} ${nameOf(id)}`}
                                onClick={() => onSelect && onSelect(id)}>
                                {nameOf(id)}
                            </button>
                        ))}
                    </div>
                    : <div className="prereq-none">This is a foundational topic — you can start here.</div>}
            </div>

            <div className="actions">
                <button className="primary" onClick={() => onBuild({ id: c.id, name: c.name })}>
                    ✨ Build study guide
                </button>
                <button className={learned ? "learned" : ""} onClick={onToggleLearned}>
                    {learned ? "✓ Learned" : "Mark as learned"}
                </button>
            </div>

            <h4>How it connects ({c.neighbors?.length || 0})</h4>
            {(!c.neighbors || c.neighbors.length === 0) &&
                <div className="muted-box">No connections for this topic yet.</div>}
            {Object.entries(groups).map(([label, arr]) => (
                <div key={label} className="relgroup">
                    <div className="reltype">{label}</div>
                    {arr.map((n) => (
                        <button key={n.id + label} className={`neighbor ${n.inferred ? "inferred" : ""}`}
                            onClick={() => onSelect && onSelect(n.id)}>
                            {n.name}
                        </button>
                    ))}
                </div>
            ))}
        </div>
    );
}