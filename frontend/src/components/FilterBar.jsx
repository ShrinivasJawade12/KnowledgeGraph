import { relLabel } from "../lib/labels";

const STRENGTH = [
    { k: 0, label: "Any" },
    { k: 0.6, label: "Strong" },
    { k: 0.8, label: "Strongest" },
];

export default function FilterBar({ f, setF, relTypes }) {
    const set = (k, v) => setF({ ...f, [k]: v });

    return (
        <div className="filterbar">
            <div className="fgroup">
                <span className="flabel">Connections</span>
                <div className="seg">
                    <button className={!f.include_inferred ? "on" : ""}
                        onClick={() => set("include_inferred", false)}>Confirmed only</button>
                    <button className={f.include_inferred ? "on" : ""}
                        onClick={() => set("include_inferred", true)}>+ AI-suggested</button>
                </div>
            </div>

            <div className="fgroup">
                <span className="flabel">Show only</span>
                <select value={f.rel_type} onChange={(e) => set("rel_type", e.target.value)}>
                    <option value="">All connection kinds</option>
                    {relTypes.map((t) => <option key={t} value={t}>“{relLabel(t)}”</option>)}
                </select>
            </div>

            <div className="fgroup">
                <span className="flabel">Strength</span>
                <div className="seg">
                    {STRENGTH.map((s) => (
                        <button key={s.k} className={f.min_confidence === s.k ? "on" : ""}
                            onClick={() => set("min_confidence", s.k)}>{s.label}</button>
                    ))}
                </div>
            </div>

            <div className="fgroup">
                <span className="flabel">Color by</span>
                <div className="seg">
                    <button className={f.colorBy === "type" ? "on" : ""}
                        onClick={() => set("colorBy", "type")}>Topic type</button>
                    <button className={f.colorBy === "chapter" ? "on" : ""}
                        onClick={() => set("colorBy", "chapter")}>Chapter</button>
                </div>
            </div>

            <label className="chip-toggle">
                <input type="checkbox" checked={f.hideLearned}
                    onChange={(e) => set("hideLearned", e.target.checked)} />
                Hide topics I've learned
            </label>

            <label className="chip-toggle">
                <input type="checkbox" checked={f.focus}
                    onChange={(e) => set("focus", e.target.checked)} />
                Focus mode (dim unrelated on click)
            </label>
        </div>
    );
}