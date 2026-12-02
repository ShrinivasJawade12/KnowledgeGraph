import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { getGraph } from "../api";
import { load, save } from "../lib/store";

const SUBJECT = { id: "data_science", name: "Data Science" };
const Ctx = createContext(null);
export const useApp = () => useContext(Ctx);

export function AppProvider({ children }) {
    const [graph, setGraph] = useState({ nodes: [], edges: [] });
    const [graphLoaded, setGraphLoaded] = useState(false);

    const [learned, setLearned] = useState(() => new Set(load("learned_ds", [])));
    const [guides, setGuides] = useState(() => load("guides_ds", []));
    const [quizResults, setQuizResults] = useState(() => load("quiz_ds", []));
    const [notes, setNotes] = useState(() => load("notes_ds", {}));

    // cross-screen selection
    const [studyConcept, setStudyConcept] = useState(null); // { id, name }
    const [studyRoute, setStudyRoute] = useState(null);     // [{ id, name }] in learning order
    const [activeGuide, setActiveGuide] = useState(null);

    useEffect(() => {
        getGraph(SUBJECT.id, { include_inferred: true })
            .then((d) => { setGraph(d); setGraphLoaded(true); })
            .catch(() => setGraphLoaded(true));
    }, []);

    const toggleLearned = useCallback((id) => {
        setLearned((prev) => {
            const s = new Set(prev);
            s.has(id) ? s.delete(id) : s.add(id);
            save("learned_ds", [...s]);
            return s;
        });
    }, []);

    const addGuide = useCallback((g) => {
        setGuides((prev) => {
            const list = [g, ...prev].slice(0, 50);
            save("guides_ds", list);
            return list;
        });
    }, []);

    const deleteGuide = useCallback((id) => {
        setGuides((prev) => {
            const list = prev.filter((x) => x.id !== id);
            save("guides_ds", list);
            return list;
        });
    }, []);

    const addQuizResult = useCallback((r) => {
        setQuizResults((prev) => {
            const list = [r, ...prev].slice(0, 300);
            save("quiz_ds", list);
            return list;
        });
    }, []);

    const setNote = useCallback((cid, text) => {
        setNotes((prev) => {
            const n = { ...prev, [cid]: text };
            save("notes_ds", n);
            return n;
        });
    }, []);

    return (
        <Ctx.Provider value={{
            subject: SUBJECT, graph, graphLoaded,
            learned, toggleLearned,
            guides, addGuide, deleteGuide,
            quizResults, addQuizResult,
            notes, setNote,
            studyConcept, setStudyConcept,
            studyRoute, setStudyRoute,
            activeGuide, setActiveGuide,
        }}>
            {children}
        </Ctx.Provider>
    );
}