import { useState } from "react";

export default function Flashcards({ cards }) {
    const [i, setI] = useState(0);
    const [flipped, setFlipped] = useState(false);

    if (!cards || cards.length === 0)
        return <div className="muted-box">No flashcards for this guide.</div>;

    const card = cards[i];
    const go = (d) => { setFlipped(false); setI((x) => (x + d + cards.length) % cards.length); };

    return (
        <div className="flashwrap">
            <div className={`flashcard ${flipped ? "flipped" : ""}`} onClick={() => setFlipped(!flipped)}>
                <div className="flash-inner">
                    <div className="flash-face flash-front">
                        <span className="flash-tag">Tap to flip</span>
                        <div className="flash-text">{card.front}</div>
                    </div>
                    <div className="flash-face flash-back">
                        <span className="flash-tag">Answer</span>
                        <div className="flash-text">{card.back}</div>
                    </div>
                </div>
            </div>
            <div className="flash-nav">
                <button onClick={() => go(-1)}>← Prev</button>
                <span>{i + 1} / {cards.length}</span>
                <button onClick={() => go(1)}>Next →</button>
            </div>
        </div>
    );
}