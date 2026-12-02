import { NavLink } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { dayStreak } from "../lib/graphUtils";

const LINKS = [
    { to: "/", label: "Home", end: true },
    { to: "/map", label: "Knowledge Map" },
    { to: "/study", label: "Study Guide" },
    { to: "/quiz", label: "Quiz" },
    { to: "/progress", label: "My Progress" },
];

export default function LeftNav() {
    const { guides, quizResults } = useApp();
    const streak = dayStreak([
        ...guides.map((g) => g.createdAt),
        ...quizResults.map((r) => r.date),
    ]);

    return (
        <nav className="leftnav">
            <div className="brand">Study<span>Graph</span></div>
            <div className="nav-sub">Learn through connections</div>

            <div className="nav-links">
                {LINKS.map((l) => (
                    <NavLink key={l.to} to={l.to} end={l.end}
                        className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}>
                        <span className="nav-ico">{l.icon}</span>{l.label}
                    </NavLink>
                ))}
            </div>

            {streak > 0 &&
                <div className="streak-card">
                    <span className="streak-ico">🎓</span>
                    <div>
                        <div className="streak-n">{streak}-day streak 🔥</div>
                        <div className="streak-sub">Keep going!</div>
                    </div>
                </div>}
        </nav>
    );
}