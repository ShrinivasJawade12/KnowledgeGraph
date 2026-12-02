import { useState } from "react";

export default function Quiz({ quiz, onComplete }) {
    const [answers, setAnswers] = useState({});
    const [submitted, setSubmitted] = useState(false);

    if (!quiz || quiz.length === 0)
        return <div className="muted-box">This guide has no quiz.</div>;

    const answeredAll = quiz.every((_, i) => answers[i] != null);
    const score = quiz.reduce((n, q, i) => n + (answers[i] === q.answer_index ? 1 : 0), 0);

    function submit() {
        setSubmitted(true);
        onComplete && onComplete(score, quiz.length);
    }

    return (
        <div className="quiz">
            {quiz.map((q, i) => (
                <div key={i} className="q">
                    <div className="qt">{i + 1}. {q.question}</div>
                    {q.options.map((o, j) => {
                        const cls = submitted
                            ? (j === q.answer_index ? "correct" : (answers[i] === j ? "wrong" : ""))
                            : (answers[i] === j ? "chosen" : "");
                        return (
                            <label key={j} className={`opt ${cls}`}>
                                <input type="radio" name={`q${i}`} disabled={submitted}
                                    checked={answers[i] === j}
                                    onChange={() => setAnswers({ ...answers, [i]: j })} />
                                {o}
                            </label>
                        );
                    })}
                    {submitted && <div className="expl">💡 {q.explanation}</div>}
                </div>
            ))}

            {!submitted
                ? <button className="primary big-btn" disabled={!answeredAll} onClick={submit}>
                    {answeredAll ? "Submit answers" : "Answer all questions to submit"}
                </button>
                : <div className="score-box">You scored {score} / {quiz.length} 🎉</div>}
        </div>
    );
}