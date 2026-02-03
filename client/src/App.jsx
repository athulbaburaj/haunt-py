import { AnimatePresence, motion } from 'framer-motion';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import Home from './pages/Home';
import Report from './pages/Report';
import VetoReport from './pages/VetoReport';

// Wrapper for page transitions
const PageTransition = ({ children }) => {
    return (
        <motion.div
            initial={{ opacity: 0, y: 20, filter: 'blur(10px)' }}
            animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
            exit={{ opacity: 0, y: -20, filter: 'blur(10px)' }}
            transition={{ duration: 0.4, ease: "easeOut" }}
            className="w-full h-full"
        >
            {children}
        </motion.div>
    );
};

const AnimatedRoutes = () => {
    const location = useLocation();

    return (
        <AnimatePresence mode="wait">
            <Routes location={location} key={location.pathname}>
                <Route path="/" element={<PageTransition><Home /></PageTransition>} />
                <Route path="/report/:teamName" element={<PageTransition><Report /></PageTransition>} />
                <Route path="/report/veto/:teamName" element={<PageTransition><VetoReport /></PageTransition>} />
                <Route path="/report/match/:teamName/:mapName" element={<PageTransition><Report /></PageTransition>} />
            </Routes>
        </AnimatePresence>
    );
};

// --- Main App ---
function App() {
    return (
        <Router>
            <AnimatedRoutes />
        </Router>
    )
}

export default App
