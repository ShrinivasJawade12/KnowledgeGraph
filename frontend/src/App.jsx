import { Routes, Route } from "react-router-dom";
import LeftNav from "./components/LeftNav";
import HomeScreen from "./screens/HomeScreen";
import MapScreen from "./screens/MapScreen";
import StudyScreen from "./screens/StudyScreen";
import QuizScreen from "./screens/QuizScreen";
import ProgressScreen from "./screens/ProgressScreen";

export default function App() {
    return (
        <div className="layout">
            <LeftNav />
            <div className="content">
                <Routes>
                    <Route path="/" element={<HomeScreen />} />
                    <Route path="/map" element={<MapScreen />} />
                    <Route path="/study" element={<StudyScreen />} />
                    <Route path="/quiz" element={<QuizScreen />} />
                    <Route path="/progress" element={<ProgressScreen />} />
                </Routes>
            </div>
        </div>
    );
}