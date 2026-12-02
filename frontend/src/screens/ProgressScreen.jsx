import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
    PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip,
    ResponsiveContainer, CartesianGrid,
} from "recharts";
import { useApp } from "../context/AppContext";

const C = { learned: "#22C55E", remaining: "#CBD5E1", bar: "#0D9488", bar2: "#0EA5E9" };

export default function ProgressScreen() {
    const nav = useNavigate();
    const { graph, learned, guides, quizResults, notes, setActiveGuide } = useApp();
    const [showAllGuides, setShowAllGuides] = useState(false);
    const [showAllQuiz, setShowAllQuiz] = useState(false);

    const total = graph.nodes.length;
    const learnedCount = [...learned].filter((id) => graph.nodes.some((n) => n.id === id)).length;

    const pieData = [
        { name: "Learned", value: learnedCount },
        { name: "Remaining", value: Math.max(0, total - learnedCount) },
    ];

    const perChapter = useMemo(() => {
        const map = {};
        graph.nodes.forEach((n) => {
            const ch = (n.primary_chapter || "—").replace(/^\d+\s*/, "").slice(0, 16);
            map[ch] = map[ch] || { chapter: ch, total: 0, learned: 0 };
            map[ch].total++;
            if (learned.has(n.id)) map[ch].learned++;
        });
        return Object.values(map).filter((c) => c.learned > 0);
    }, [graph, learned]);

    const quizData = useMemo(
        () => [...quizResults].reverse().map((r, i) => ({
            name: `#${i + 1}`, pct: Math.round((r.score / r.total) * 100),
        })), [quizResults]);

    const avg = quizResults.length
        ? Math.round(quizResults.reduce((s, r) => s + r.score / r.total, 0) / quizResults.length * 100)
        : 0;

    return (
        <div className="screen scroll">
            <div className="screen-head"><h1>📊 My Progress</h1></div>

            <div className="stat-row">
                <div className="stat-card"><b>{learnedCount}/{total}</b><span>topics learned</span></div>
                <div className="stat-card"><b>{guides.length}</b><span>study guides</span></div>
                <div className="stat-card"><b>{quizResults.length}</b><span>quizzes taken</span></div>
                <div className="stat-card"><b>{avg}%</b><span>avg quiz score</span></div>
            </div>

            <div className="chart-row">
                <div className="chart-card">
                    <h3>Topics learned</h3>
                    <ResponsiveContainer width="100%" height={240}>
                        <PieChart>
                            <Pie data={pieData} dataKey="value" innerRadius={55} outerRadius={85} paddingAngle={2}>
                                <Cell fill={C.learned} /><Cell fill={C.remaining} />
                            </Pie>
                            <Tooltip />
                        </PieChart>
                    </ResponsiveContainer>
                    <div className="legend-row">
                        <span><i style={{ background: C.learned }} /> Learned</span>
                        <span><i style={{ background: C.remaining }} /> Remaining</span>
                    </div>
                </div>

                <div className="chart-card">
                    <h3>Learned by chapter</h3>
                    {perChapter.length === 0
                        ? <div className="muted-box">Mark topics as learned to see this.</div>
                        : <ResponsiveContainer width="100%" height={240}>
                            <BarChart data={perChapter}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" />
                                <XAxis dataKey="chapter" tick={{ fontSize: 11 }} interval={0} angle={-20} textAnchor="end" height={60} />
                                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                                <Tooltip />
                                <Bar dataKey="learned" fill={C.bar} radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>}
                </div>

                <div className="chart-card">
                    <h3>Quiz scores over time</h3>
                    {quizData.length === 0
                        ? <div className="muted-box">Take a quiz to see your scores.</div>
                        : <ResponsiveContainer width="100%" height={240}>
                            <BarChart data={quizData}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#eef2f7" />
                                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                                <Tooltip />
                                <Bar dataKey="pct" fill={C.bar2} radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>}
                </div>
            </div>

            <h2 className="sec-h">Your study guides</h2>
            {guides.length === 0
                ? <div className="muted-box">No guides yet.</div>
                : <>
                    <div className="guide-grid">
                        {(showAllGuides ? guides : guides.slice(0, 5)).map((g) => (
                            <div key={g.id} className="guide-card" onClick={() => { setActiveGuide(g); nav("/study"); }}>
                                <div className="gc-name" title={g.conceptName}>{g.conceptName}</div>
                                <div className="gc-meta">
                                    {new Date(g.createdAt).toLocaleDateString()} · {g.flashcards?.length || 0} cards
                                    {notes[g.conceptId] ? " · 📝 notes" : ""}
                                </div>
                            </div>
                        ))}
                    </div>
                    {guides.length > 5 &&
                        <button className="see-all" onClick={() => setShowAllGuides(!showAllGuides)}>
                            {showAllGuides ? "Show less" : `See all ${guides.length} guides →`}
                        </button>}
                </>}

            <h2 className="sec-h">Quiz history</h2>
            {quizResults.length === 0
                ? <div className="muted-box">No quiz attempts yet.</div>
                : <>
                    <div className="history-list">
                        {(showAllQuiz ? quizResults : quizResults.slice(0, 5)).map((r) => (
                            <div key={r.id} className="hist-row">
                                <span>{r.conceptName}</span>
                                <span className="muted">{new Date(r.date).toLocaleDateString()}</span>
                                <span className={`score ${r.score / r.total >= 0.6 ? "good" : "bad"}`}>
                                    {r.score}/{r.total}
                                </span>
                            </div>
                        ))}
                    </div>
                    {quizResults.length > 5 &&
                        <button className="see-all" onClick={() => setShowAllQuiz(!showAllQuiz)}>
                            {showAllQuiz ? "Show less" : `See all ${quizResults.length} attempts →`}
                        </button>}
                </>}
        </div>
    );
}