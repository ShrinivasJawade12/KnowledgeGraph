import { useNavigate } from "react-router-dom";
import { useApp } from "../context/AppContext";

export default function HomeScreen() {
    const nav = useNavigate();
    const { graph, graphLoaded, learned, guides, setActiveGuide } = useApp();

    const recent = guides.slice(0, 4);
    const last = guides[0];
    const pct = graph.nodes.length
        ? Math.round((learned.size / graph.nodes.length) * 100) : 0;

    const QUICK = [
        { icon: "🕸️", title: "Knowledge Map", sub: "Explore connected concepts.", to: "/map" },
        { icon: "📘", title: "Study Guides", sub: "Learn topics in detail.", to: "/study" },
        { icon: "📝", title: "Assessments", sub: "Test your understanding.", to: "/quiz" },
        { icon: "📈", title: "Learning Progress", sub: "Track your achievements.", to: "/progress" },
    ];

    return (
        <div className="dash">
            <section className="hero2">
                <div className="hero2-bg" aria-hidden />
                <div className="hero2-inner">
                    <div className="badge">✦ YOUR LEARNING SPACE</div>
                    <h1>Understand concepts.<br />Discover <span>connections.</span></h1>
                    <p>Explore the knowledge graph and see how different ideas connect within Data Science.</p>
                    <button className="cta" onClick={() => nav("/map")}>Explore Knowledge Map →</button>
                    {graphLoaded &&
                        <div className="hero2-stats">
                            <div className="hs-card"><span className="hs-ico">📖</span><div><b>{graph.nodes.length}</b><span>Topics</span></div></div>
                            <div className="hs-card"><span className="hs-ico">🕸️</span><div><b>{graph.edges.length}</b><span>Connections</span></div></div>
                            <div className="hs-card"><span className="hs-ico">✓</span><div><b>{learned.size}</b><span>Completed</span></div></div>
                        </div>}
                </div>
            </section>

            <div className="dash-grid">
                <div className="continue-card">
                    <div className="cc-head">
                        <h3>Continue learning</h3>
                        <span className="muted">Pick up where you left off.</span>
                    </div>
                    {last
                        ? <div className="cc-body">
                            <div className="cc-emoji">🧠</div>
                            <div className="cc-main">
                                <div className="cc-name">{last.conceptName}</div>
                                <div className="cc-sub">Last studied {new Date(last.createdAt).toLocaleDateString()}</div>
                                <div className="bar"><span style={{ width: `${pct}%` }} /></div>
                            </div>
                            <button className="outline-btn"
                                onClick={() => { setActiveGuide(last); nav("/study"); }}>Continue →</button>
                        </div>
                        : <div className="cc-empty">
                            No study guides yet.
                            <button className="link-btn" onClick={() => nav("/map")}> Start from the map →</button>
                        </div>}
                </div>

                <div className="recent-card">
                    <h3>🕘 Recently explored</h3>
                    {recent.length === 0
                        ? <div className="muted">Nothing yet — explore a topic to begin.</div>
                        : <ul className="recent-list">
                            {recent.map((g) => (
                                <li key={g.id} onClick={() => { setActiveGuide(g); nav("/study"); }}>
                                    <i /> {g.conceptName}
                                </li>
                            ))}
                        </ul>}
                </div>
            </div>

            <h2 className="sec-h">Explore StudyGraph</h2>
            <div className="quick-links">
                {QUICK.map((q) => (
                    <button key={q.to} className="ql-card" onClick={() => nav(q.to)}>
                        <span className="ql-ico">{q.icon}</span>
                        <div className="ql-title">{q.title}</div>
                        <div className="ql-sub">{q.sub}</div>
                        <span className="ql-arrow">→</span>
                    </button>
                ))}
            </div>
        </div>
    );
}