import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useApp } from "../context/AppContext";
import Quiz from "../components/Quiz";

export default function QuizScreen() {
    const nav = useNavigate();
    const { guides, addQuizResult } = useApp();
    const [active, setActive] = useState(null); // a guide

    const withQuiz = guides.filter((g) => g.quiz?.length > 0);

    if (active) {
        return (
            <div className="screen">
                <div className="screen-head">
                    <h1>📝 Quiz · {active.conceptName}</h1>
                    <button className="link-btn" onClick={() => setActive(null)}>← All quizzes</button>
                </div>
                <div className="quiz-card">
                    <Quiz
                        quiz={active.quiz}
                        onComplete={(score, total) =>
                            addQuizResult({
                                id: String(Date.now()), guideId: active.id,
                                conceptName: active.conceptName, score, total,
                                date: new Date().toISOString(),
                            })}
                    />
                </div>
            </div>
        );
    }

    return (
        <div className="screen">
            <div className="screen-head"><h1>📝 Quizzes</h1></div>
            {withQuiz.length === 0
                ? <div className="empty-hero">
                    <p>No quizzes yet. Build a study guide and its quiz appears here automatically.</p>
                    <button className="cta" onClick={() => nav("/map")}>Go to the map →</button>
                </div>
                : <div className="guide-grid">
                    {withQuiz.map((g) => (
                        <div key={g.id} className="guide-card" onClick={() => setActive(g)}>
                            <div className="gc-name">{g.conceptName}</div>
                            <div className="gc-meta">{g.quiz.length} questions · created {new Date(g.createdAt).toLocaleDateString()}</div>
                            <div className="gc-cta">Attempt quiz →</div>
                        </div>
                    ))}
                </div>}
        </div>
    );
}