import { useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import { useApp } from "../context/AppContext";
import { generateStudyGuide, generateRouteGuide } from "../api";
import Flashcards from "../components/Flashcards";

const INCLUDE = [
    { k: "explanation", label: "📖 Detailed explanation" },
    { k: "summary", label: "⚡ Quick summary" },
    { k: "examples", label: "💡 Examples" },
    { k: "code", label: "💻 Code snippets" },
    { k: "analogy", label: "🧩 Simple analogy" },
];

const slug = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
const stripMd = (md) => md.replace(/[#*`_>-]/g, "").replace(/\n{2,}/g, ". ");

export default function StudyScreen() {
    const nav = useNavigate();
    const {
        studyConcept, setStudyConcept, studyRoute, setStudyRoute,
        guides, addGuide, activeGuide, setActiveGuide,
        notes, setNote, learned, toggleLearned,
    } = useApp();

    const [opt, setOpt] = useState({
        scope: "neighbors", level: "intermediate", related_mode: "detail",
        main_include: ["explanation"], objective: "", big_picture: true,
    });
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const [mode, setMode] = useState("guide"); // guide | flashcards | notes
    const [font, setFont] = useState(16);
    const [speaking, setSpeaking] = useState(false);

    const set = (k, v) => setOpt({ ...opt, [k]: v });
    const toggleInc = (k) =>
        set("main_include", opt.main_include.includes(k)
            ? opt.main_include.filter((x) => x !== k) : [...opt.main_include, k]);

    async function generate() {
        setLoading(true); setError(null);
        try {
            const body = { concept_id: studyConcept.id, ...opt };
            const r = await generateStudyGuide(body);
            const guide = {
                id: String(Date.now()),
                conceptId: studyConcept.id, conceptName: studyConcept.name,
                markdown: r.markdown, quiz: r.quiz || [], flashcards: r.flashcards || [],
                glossary: r.glossary || [], objectiveNotice: r.objective_notice || "",
                createdAt: new Date().toISOString(),
            };
            addGuide(guide);
            setActiveGuide(guide);
            setStudyConcept(null);
            setMode("guide");
        } catch {
            setError("Couldn't generate — likely the AI quota was hit. Try again shortly.");
        }
        setLoading(false);
    }

    async function generateRoute() {
        setLoading(true); setError(null);
        try {
            const r = await generateRouteGuide({
                concept_ids: studyRoute.map((c) => c.id),
                level: opt.level, main_include: opt.main_include,
                objective: opt.objective, big_picture: opt.big_picture,
            });
            const guide = {
                id: String(Date.now()),
                conceptId: "route:" + studyRoute.map((c) => c.id).join(">"),
                conceptIds: studyRoute.map((c) => c.id),
                conceptName: studyRoute.map((c) => c.name).join(" → "),
                isRoute: true,
                markdown: r.markdown, quiz: r.quiz || [], flashcards: r.flashcards || [],
                glossary: r.glossary || [], objectiveNotice: r.objective_notice || "",
                createdAt: new Date().toISOString(),
            };
            addGuide(guide);
            setActiveGuide(guide);
            setStudyRoute(null);
            setMode("guide");
        } catch {
            setError("Couldn't generate — likely the AI quota was hit. Try again shortly.");
        }
        setLoading(false);
    }

    const toc = useMemo(() => {
        if (!activeGuide) return [];
        return activeGuide.markdown.split("\n")
            .filter((l) => /^#{1,3}\s/.test(l))
            .map((l) => ({ level: l.match(/^#+/)[0].length, text: l.replace(/^#+\s/, "").trim() }))
            .map((h) => ({ ...h, id: slug(h.text) }));
    }, [activeGuide]);

    function speak() {
        if (speaking) { window.speechSynthesis.cancel(); setSpeaking(false); return; }
        const u = new SpeechSynthesisUtterance(stripMd(activeGuide.markdown));
        u.onend = () => setSpeaking(false);
        window.speechSynthesis.speak(u);
        setSpeaking(true);
    }

    const textOf = (ch) =>
        Array.isArray(ch) ? ch.map(textOf).join("")
            : typeof ch === "string" ? ch
                : ch?.props?.children ? textOf(ch.props.children) : "";
    const heading = (Tag) => ({ children }) =>
        <Tag id={slug(textOf(children))}>{children}</Tag>;

    // ---------- VIEW: a guide is open ----------
    if (activeGuide) {
        const cid = activeGuide.conceptId; // used for per-guide notes
        const memberIds = activeGuide.conceptIds || [activeGuide.conceptId];
        const allLearned = memberIds.every((id) => learned.has(id));
        const markAll = () => {
            const target = !allLearned;
            memberIds.forEach((id) => { if (learned.has(id) !== target) toggleLearned(id); });
        };
        return (
            <div className="screen study-reader">
                <div className="reader-head">
                    <div>
                        <button className="link-btn" onClick={() => setActiveGuide(null)}>← Study guides</button>
                        <h1>{activeGuide.conceptName}</h1>
                    </div>
                    <div className="reader-tools">
                        <div className="seg">
                            <button className={mode === "guide" ? "on" : ""} onClick={() => setMode("guide")}>📖 Read</button>
                            <button className={mode === "flashcards" ? "on" : ""} onClick={() => setMode("flashcards")}>🃏 Flashcards</button>
                            <button className={mode === "notes" ? "on" : ""} onClick={() => setMode("notes")}>📝 Notes</button>
                        </div>
                        <button onClick={() => setFont((x) => Math.max(13, x - 1))}>A−</button>
                        <button onClick={() => setFont((x) => Math.min(24, x + 1))}>A+</button>
                        <button className={speaking ? "primary" : ""} onClick={speak}>🔊 {speaking ? "Stop" : "Read aloud"}</button>
                        <button className={allLearned ? "learned" : ""} onClick={markAll}>
                            {allLearned ? "✓ Learned" : (memberIds.length > 1 ? "Mark all learned" : "Mark learned")}
                        </button>
                    </div>
                </div>

                {activeGuide.objectiveNotice &&
                    <div className="notice-banner">ℹ️ {activeGuide.objectiveNotice}</div>}

                {mode === "flashcards"
                    ? <Flashcards cards={activeGuide.flashcards} />
                    : mode === "notes"
                        ? <div className="notes-pane">
                            <div className="notes-head">📝 My notes <span className="muted small">· saved automatically ✓</span></div>
                            <textarea className="notes-big"
                                placeholder="Write anything you want to remember about this topic… it's saved and will be here next time you open this guide."
                                value={notes[cid] || ""} onChange={(e) => setNote(cid, e.target.value)} />
                        </div>
                        : <div className="reader-body">
                            <aside className="toc">
                                <div className="toc-h">Contents</div>
                                {toc.length === 0 && <div className="muted">—</div>}
                                {toc.map((h) => (
                                    <a key={h.id} className={`toc-l l${h.level}`}
                                        onClick={() => document.getElementById(h.id)?.scrollIntoView({ behavior: "smooth" })}>
                                        {h.text}
                                    </a>
                                ))}
                                {activeGuide.glossary?.length > 0 &&
                                    <a className="toc-l l1"
                                        onClick={() => document.getElementById("glossary")?.scrollIntoView({ behavior: "smooth" })}>
                                        📒 Glossary
                                    </a>}
                            </aside>
                            <div className="md" style={{ fontSize: font }}>
                                <ReactMarkdown components={{ h1: heading("h1"), h2: heading("h2"), h3: heading("h3") }}>
                                    {activeGuide.markdown}
                                </ReactMarkdown>
                                {activeGuide.glossary?.length > 0 &&
                                    <div className="glossary">
                                        <h2 id="glossary">📒 Glossary</h2>
                                        <dl className="gl-list">
                                            {activeGuide.glossary.map((g, i) => (
                                                <div key={i} className="gl-item">
                                                    <dt>{g.term}</dt>
                                                    <dd>{g.definition}</dd>
                                                </div>
                                            ))}
                                        </dl>
                                    </div>}
                                <div className="reader-foot">
                                    Want to test yourself? <button className="link-btn" onClick={() => nav("/quiz")}>Take the quiz →</button>
                                </div>
                            </div>
                        </div>}
            </div>
        );
    }

    // ---------- VIEW: generating a guide for a learning ROUTE ----------
    if (studyRoute) {
        return (
            <div className="screen">
                <div className="screen-head"><h1>🧭 Study this learning path</h1></div>
                {loading
                    ? <div className="center">✨ Building your learning-path guide…</div>
                    : <div className="builder-card">
                        <div className="route-chips">
                            {studyRoute.map((c, i) => (
                                <span key={c.id}>
                                    {i > 0 && <span className="route-arrow"> → </span>}
                                    <span className="route-chip">{c.name}</span>
                                </span>
                            ))}
                        </div>
                        <p className="b-intro">We'll teach these {studyRoute.length} topics in order, each building on the last.</p>
                        <div className="builder">
                            <label>Your level
                                <select value={opt.level} onChange={(e) => set("level", e.target.value)}>
                                    <option value="beginner">Beginner — explain simply</option>
                                    <option value="intermediate">Intermediate</option>
                                    <option value="advanced">Advanced — go deep</option>
                                </select>
                            </label>
                            <div className="incl">
                                <span className="flabel">Make it include</span>
                                {INCLUDE.map(({ k, label }) => (
                                    <label key={k} className={`chip ${opt.main_include.includes(k) ? "on" : ""}`}>
                                        <input type="checkbox" checked={opt.main_include.includes(k)}
                                            onChange={() => toggleInc(k)} />{label}
                                    </label>
                                ))}
                            </div>
                            <label className="chip big">
                                <input type="checkbox" checked={opt.big_picture}
                                    onChange={(e) => set("big_picture", e.target.checked)} />🗺️ Big-picture overview first
                            </label>
                            <label>What's your goal? <span className="muted">(optional)</span>
                                <input value={opt.objective} onChange={(e) => set("objective", e.target.value)}
                                    placeholder="e.g. revising for an exam" />
                            </label>
                            <div className="builder-actions">
                                <button className="primary big-btn" onClick={generateRoute}>✨ Generate path guide</button>
                                <button className="link-btn" onClick={() => setStudyRoute(null)}>cancel</button>
                            </div>
                            {error && <div className="error">{error}</div>}
                            <div className="muted small">A quiz and flashcards covering the whole path are created automatically.</div>
                        </div>
                    </div>}
            </div>
        );
    }

    // ---------- VIEW: generating options for a chosen concept ----------
    if (studyConcept) {
        return (
            <div className="screen">
                <div className="screen-head"><h1>📘 New study guide · {studyConcept.name}</h1></div>
                {loading
                    ? <div className="center">✨ Building your study guide…</div>
                    : <div className="builder-card">
                        <p className="b-intro">Tell us how you'd like to learn <b>{studyConcept.name}</b>.</p>
                        <div className="builder">
                            <label>How much should we cover?
                                <select value={opt.scope} onChange={(e) => set("scope", e.target.value)}>
                                    <option value="this">Just this topic</option>
                                    <option value="neighbors">This + directly related topics</option>
                                    <option value="cluster2">This + the wider topic area</option>
                                </select>
                            </label>
                            <label>Your level
                                <select value={opt.level} onChange={(e) => set("level", e.target.value)}>
                                    <option value="beginner">Beginner — explain simply</option>
                                    <option value="intermediate">Intermediate</option>
                                    <option value="advanced">Advanced — go deep</option>
                                </select>
                            </label>
                            <label>For related topics…
                                <select value={opt.related_mode} onChange={(e) => set("related_mode", e.target.value)}>
                                    <option value="relationship_only">Just show how they connect</option>
                                    <option value="detail">Explain each one fully</option>
                                    <option value="prerequisite">Teach in learning order</option>
                                </select>
                            </label>
                            <div className="incl">
                                <span className="flabel">Make it include</span>
                                {INCLUDE.map(({ k, label }) => (
                                    <label key={k} className={`chip ${opt.main_include.includes(k) ? "on" : ""}`}>
                                        <input type="checkbox" checked={opt.main_include.includes(k)}
                                            onChange={() => toggleInc(k)} />{label}
                                    </label>
                                ))}
                            </div>
                            <label className="chip big">
                                <input type="checkbox" checked={opt.big_picture}
                                    onChange={(e) => set("big_picture", e.target.checked)} />🗺️ Big-picture overview first
                            </label>
                            <label>What's your goal? <span className="muted">(optional)</span>
                                <input value={opt.objective} onChange={(e) => set("objective", e.target.value)}
                                    placeholder="e.g. revising for an exam" />
                            </label>
                            <button className="primary big-btn" onClick={generate}>✨ Generate my study guide</button>
                            {error && <div className="error">{error}</div>}
                            <div className="muted small">A quiz and flashcards are created automatically with every guide.</div>
                        </div>
                    </div>}
            </div>
        );
    }

    // ---------- VIEW: nothing selected — show history ----------
    return (
        <div className="screen">
            <div className="screen-head"><h1>📘 Study Guides</h1></div>
            <div className="empty-hero">
                <p>Pick a topic on the <button className="link-btn" onClick={() => nav("/map")}>Knowledge Map</button> and hit “Build study guide”, or reopen one below.</p>
            </div>
            {guides.length === 0
                ? <div className="muted-box">No study guides yet.</div>
                : <div className="guide-grid">
                    {guides.map((g) => (
                        <div key={g.id} className="guide-card" onClick={() => { setActiveGuide(g); setMode("guide"); }}>
                            <div className="gc-name" title={g.conceptName}>{g.conceptName}</div>
                            <div className="gc-meta">
                                {new Date(g.createdAt).toLocaleDateString()} · {g.flashcards?.length || 0} cards
                                {notes[g.conceptId] ? " · 📝 notes" : ""}
                            </div>
                        </div>
                    ))}
                </div>}
        </div>
    );
}