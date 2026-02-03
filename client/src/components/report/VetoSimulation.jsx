import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { RefreshCcw, Swords, AlertTriangle, CheckCircle, Ban, Layers } from 'lucide-react';

const LoadingSkeleton = () => (
    <div className="space-y-4 animate-pulse">
        {[1, 2, 3].map((i) => (
            <div key={i} className="relative">
                <div className="flex justify-between items-center mb-2">
                    <div className="h-4 w-24 bg-gray-700/50 rounded"></div>
                    <div className="h-4 w-12 bg-gray-700/50 rounded"></div>
                </div>
                <div className="h-2 w-full bg-gray-800 rounded-full overflow-hidden">
                    <div className="h-full bg-gray-700/30 w-1/3"></div>
                </div>
            </div>
        ))}
    </div>
);

const VetoSimulation = ({ teamName, mapPool }) => {
    const [opponentBan, setOpponentBan] = useState('');
    const [ourBan, setOurBan] = useState('');
    const [matchFormat, setMatchFormat] = useState('bo3'); // 'bo3' or 'bo5'
    const [simulation, setSimulation] = useState(null);
    const [loading, setLoading] = useState(false);

    // Initial simulation when component mounts or bans change
    useEffect(() => {
        runSimulation();
    }, [opponentBan, ourBan, matchFormat]);

    const runSimulation = async () => {
        setLoading(true);
        // Small artificial delay for smoother UI feedback if API is too fast
        const startTime = Date.now();

        try {
            const response = await fetch('/api/veto-simulation', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    team_name: teamName,
                    opponent_ban: opponentBan,
                    our_ban: ourBan,
                    match_format: matchFormat
                })
            });
            const data = await response.json();

            // Ensure at least 500ms loading state for visual feedback
            const elapsed = Date.now() - startTime;
            if (elapsed < 500) await new Promise(r => setTimeout(r, 500 - elapsed));

            if (data.status === 'success') {
                setSimulation(data.simulation);
            }
        } catch (error) {
            console.error("Simulation failed:", error);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="bg-gray-900/40 border border-white/5 rounded-xl p-6 mb-8 backdrop-blur-sm">
            <div className="flex items-center justify-between gap-3 mb-6 border-b border-white/5 pb-4">
                <div className="flex items-center gap-3">
                    <div className="p-2 bg-purple-500/10 rounded-lg">
                        <Swords className="w-5 h-5 text-purple-400" />
                    </div>
                    <div>
                        <h3 className="text-lg font-bold text-white uppercase tracking-wide">Veto Simulator</h3>
                        <p className="text-xs text-gray-500">PREDICT MAP OUTCOMES BASED ON BANS</p>
                    </div>
                </div>

                {/* Format Toggle */}
                <div className="flex bg-gray-900 rounded-lg p-1 border border-white/5">
                    <button
                        onClick={() => setMatchFormat('bo3')}
                        className={`px-3 py-1 text-xs font-bold rounded transition-all ${matchFormat === 'bo3'
                                ? 'bg-gray-700 text-white shadow-sm'
                                : 'text-gray-500 hover:text-gray-300'
                            }`}
                    >
                        Bo3
                    </button>
                    <button
                        onClick={() => setMatchFormat('bo5')}
                        className={`px-3 py-1 text-xs font-bold rounded transition-all ${matchFormat === 'bo5'
                                ? 'bg-gray-700 text-white shadow-sm'
                                : 'text-gray-500 hover:text-gray-300'
                            }`}
                    >
                        Bo5
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                {/* Control Panel */}
                <div className="space-y-6">
                    <div className="space-y-4">
                        <div>
                            <label className="text-xs font-bold text-gray-500 uppercase block mb-2">Opponent Ban</label>
                            <div className="flex flex-wrap gap-2">
                                {mapPool.slice(0, 5).map(map => (
                                    <button
                                        key={map.name}
                                        onClick={() => setOpponentBan(opponentBan === map.name ? '' : map.name)}
                                        disabled={ourBan === map.name}
                                        className={`px-3 py-1.5 rounded text-xs font-bold uppercase transition-all border ${opponentBan === map.name
                                                ? 'bg-red-500/20 text-red-500 border-red-500/50'
                                                : ourBan === map.name
                                                    ? 'bg-gray-800/50 text-gray-600 border-transparent cursor-not-allowed'
                                                    : 'bg-gray-800 hover:bg-gray-700 text-gray-400 border-transparent'
                                            }`}
                                    >
                                        {opponentBan === map.name && <Ban className="w-3 h-3 inline mr-1" />}
                                        {map.name}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <div>
                            <label className="text-xs font-bold text-gray-500 uppercase block mb-2">Our Ban</label>
                            <div className="flex flex-wrap gap-2">
                                {mapPool.slice(0, 5).map(map => (
                                    <button
                                        key={map.name}
                                        onClick={() => setOurBan(ourBan === map.name ? '' : map.name)}
                                        disabled={opponentBan === map.name}
                                        className={`px-3 py-1.5 rounded text-xs font-bold uppercase transition-all border ${ourBan === map.name
                                                ? 'bg-green-500/20 text-green-500 border-green-500/50'
                                                : opponentBan === map.name
                                                    ? 'bg-gray-800/50 text-gray-600 border-transparent cursor-not-allowed'
                                                    : 'bg-gray-800 hover:bg-gray-700 text-gray-400 border-transparent'
                                            }`}
                                    >
                                        {ourBan === map.name && <Ban className="w-3 h-3 inline mr-1" />}
                                        {map.name}
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>

                {/* Results Panel */}
                <div className="bg-black/20 rounded-lg p-5 border border-white/5 min-h-[200px] flex flex-col justify-center">
                    <h4 className="text-xs font-bold text-gray-400 uppercase mb-4 flex justify-between">
                        <span>Likely Opponent Pick</span>
                        {/* Status Indicator */}
                        <div className="flex items-center gap-2">
                            {loading ? (
                                <span className="flex items-center gap-1.5 text-xs text-primary animate-pulse">
                                    <RefreshCcw className="w-3 h-3 animate-spin" /> Calculating...
                                </span>
                            ) : (
                                <span className="flex items-center gap-1.5 text-xs text-emerald-500">
                                    <CheckCircle className="w-3 h-3" /> Updated
                                </span>
                            )}
                        </div>
                    </h4>

                    {loading ? (
                        <LoadingSkeleton />
                    ) : (
                        <div className="space-y-4">
                            {simulation?.scenarios?.slice(0, 3).map((scenario, idx) => (
                                <motion.div
                                    key={scenario.map}
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: idx * 0.1 }}
                                    className="relative"
                                >
                                    <div className="flex justify-between items-center mb-1.5 text-sm">
                                        <div className="flex items-center gap-2">
                                            <span className={`font-mono font-bold text-xs w-4 ${idx === 0 ? 'text-primary' : 'text-gray-600'}`}>{idx + 1}.</span>
                                            <span className={`font-bold ${idx === 0 ? 'text-white' : 'text-gray-400'}`}>
                                                {scenario.map}
                                            </span>
                                        </div>
                                        <span className="font-mono text-xs text-gray-500">{scenario.probability}%</span>
                                    </div>
                                    <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                                        <motion.div
                                            initial={{ width: 0 }}
                                            animate={{ width: `${scenario.probability}%` }}
                                            className={`h-full rounded-full ${idx === 0 ? 'bg-gradient-to-r from-primary to-primary/80' : 'bg-gray-600'
                                                }`}
                                        />
                                    </div>
                                </motion.div>
                            ))}

                            {!simulation?.scenarios?.length && !loading && (
                                <div className="text-center text-gray-500 text-xs py-8 bg-gray-900/30 rounded border border-white/5 border-dashed">
                                    Select bans to see predictions
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default VetoSimulation;
