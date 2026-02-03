import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, ArrowRight } from 'lucide-react';
import RecentScans from '../components/dashboard/RecentScans';

// Hardcoded popular teams for autocomplete
const POPULAR_TEAMS = [
    "Sentinels", "Cloud9", "NRG", "100 Thieves", "Evil Geniuses", "G2 Esports", "KRÜ Esports", "Leviatán",
    "Fnatic", "Team Liquid", "Natus Vincere", "Team Vitality", "Karmine Corp", "BBL Esports", "FUT Esports",
    "Paper Rex", "DRX", "ZETA DIVISION", "T1", "Gen.G", "Team Secret", "Rex Regum Qeon",
    "LOUD", "FURIA", "MIBR"
];

const Home = () => {
    const [teamName, setTeamName] = useState('');
    const [depth, setDepth] = useState('standard');
    const [suggestions, setSuggestions] = useState([]);
    const [showSuggestions, setShowSuggestions] = useState(false);
    const navigate = useNavigate();

    const handleInputChange = (e) => {
        const value = e.target.value;
        setTeamName(value);
        if (value.length > 0) {
            const filtered = POPULAR_TEAMS.filter(t => t.toLowerCase().includes(value.toLowerCase()));
            setSuggestions(filtered);
            setShowSuggestions(true);
        } else {
            setShowSuggestions(false);
        }
    };

    const selectTeam = (team) => {
        setTeamName(team);
        setShowSuggestions(false);
    };

    const handleGenerate = () => {
        if (!teamName) return;

        // Save to History (LocalStorage)
        const history = JSON.parse(localStorage.getItem('haunt_history') || '[]');
        const newEntry = { team: teamName, date: new Date().toISOString() };
        // Remove duplicate if exists and add to front
        const filtered = history.filter(h => h.team !== teamName);
        localStorage.setItem('haunt_history', JSON.stringify([newEntry, ...filtered]));

        const matchesMap = { 'quick': 5, 'standard': 10, 'deep': 20 };
        const matches = matchesMap[depth] || 10;
        navigate(`/report/veto/${encodeURIComponent(teamName)}?matches=${matches}`);
    };

    return (
        <div className="min-h-screen bg-haunt-black text-gray-300 font-sans selection:bg-primary/20 flex flex-col items-center justify-center relative overflow-hidden">
            {/* Ambient Background - Removed per user request */}
            <div className="fixed inset-0 pointer-events-none">
                {/* Clean professional dark background */}
            </div>

            <main className="relative z-10 container mx-auto px-6 py-12 flex flex-col items-center w-full max-w-4xl">

                {/* Brand Header */}
                <div className="mb-16 text-center animate-fade-in">
                    <div className="inline-flex items-center gap-2 mb-4 px-3 py-1 bg-white/5 rounded-full border border-white/10 backdrop-blur-sm">
                        <div className="w-1.5 h-1.5 bg-primary animate-pulse rounded-full"></div>
                        <span className="text-[10px] font-mono tracking-widest text-primary uppercase">System Online // v2.0.4</span>
                    </div>
                    <h1 className="text-6xl md:text-8xl font-header font-bold tracking-tighter text-white mb-2 drop-shadow-2xl">
                        HAUNT<span className="text-primary">.PY</span>
                    </h1>
                    <p className="text-gray-500 font-mono text-xs tracking-[0.3em] uppercase opacity-70">
                        Tactical Warfare Intelligence
                    </p>
                </div>

                {/* Main Search Interface */}
                <div className="w-full relative animate-slide-up" style={{ animationDelay: '0.2s' }}>

                    {/* Refined clean container with conditional glow */}
                    <div className="relative bg-haunt-charcoal border border-white/10 p-2 flex items-center rounded-lg transition-all duration-300 z-20 focus-within:ring-1 focus-within:ring-primary/50 focus-within:shadow-[0_0_30px_-5px_rgba(0,240,255,0.15)] hover:border-white/20">
                        <div className="p-3 text-gray-500">
                            <Search className="w-5 h-5" />
                        </div>
                        <input
                            type="text"
                            className="flex-grow bg-transparent border-none outline-none text-lg font-header tracking-wide text-white placeholder-gray-700 py-2"
                            placeholder="ENTER TARGET IDENTIFIER"
                            value={teamName}
                            onChange={handleInputChange}
                            onFocus={() => teamName && setShowSuggestions(true)}
                            onBlur={() => setTimeout(() => setShowSuggestions(false), 200)} // Delay to allow click
                            onKeyDown={(e) => e.key === 'Enter' && handleGenerate()}
                            autoFocus
                        />
                        <button
                            onClick={handleGenerate}
                            className="bg-primary/10 hover:bg-primary/20 text-primary border border-primary/50 hover:border-primary px-6 py-2 font-mono text-xs uppercase tracking-widest transition-all rounded"
                        >
                            Execute
                        </button>

                        {showSuggestions && suggestions.length > 0 && (
                            <div className="absolute left-full top-0 ml-4 w-64 bg-haunt-dark border border-white/20 rounded-lg shadow-[0_10px_40px_rgba(0,0,0,0.5)] overflow-hidden z-[100] max-h-[300px] overflow-y-auto backdrop-blur-xl animate-fade-in-right tactical-scroll">
                                <div className="p-2 bg-haunt-charcoal/50 border-b border-white/5 text-[10px] font-mono uppercase text-gray-500 tracking-wider sticky top-0 backdrop-blur-sm">
                                    Suggested Targets
                                </div>
                                {suggestions.map((team, idx) => (
                                    <div
                                        key={idx}
                                        className="px-4 py-3 hover:bg-primary/10 hover:border-l-2 hover:border-primary cursor-pointer text-gray-300 font-mono text-sm border-b border-white/5 last:border-0 transition-all flex items-center justify-between group"
                                        onClick={() => selectTeam(team)}
                                    >
                                        <span className="group-hover:text-white transition-colors">{team}</span>
                                        <ArrowRight className="w-3 h-3 opacity-0 group-hover:opacity-100 text-primary transform -translate-x-2 group-hover:translate-x-0 transition-all" />
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Depth Selectors */}
                    <div className="flex justify-center gap-4 mt-6">
                        {['quick', 'standard', 'deep'].map((opt) => (
                            <button
                                key={opt}
                                onClick={() => setDepth(opt)}
                                className={`text-[10px] font-mono uppercase tracking-widest px-4 py-1.5 border rounded transition-all ${depth === opt
                                    ? 'border-primary text-primary bg-primary/5'
                                    : 'border-white/5 text-gray-600 hover:text-gray-400 hover:border-white/10'
                                    }`}
                            >
                                {opt} Scan
                            </button>
                        ))}
                    </div>
                </div>

                {/* Dashboard / History */}
                <div className="w-full animate-slide-up relative z-0" style={{ animationDelay: '0.4s' }}>
                    <RecentScans />
                </div>

                {/* Stats Footer */}
                <div className="mt-24 w-full border-t border-white/5 pt-8 grid grid-cols-3 gap-12 text-center opacity-30 animate-fade-in" style={{ animationDelay: '0.6s' }}>
                    <div>
                        <div className="text-xl font-header text-white">14.2M</div>
                        <div className="text-[10px] font-mono text-primary uppercase tracking-wider">Data Points</div>
                    </div>
                    <div>
                        <div className="text-xl font-header text-white">GRID</div>
                        <div className="text-[10px] font-mono text-primary uppercase tracking-wider">Official Partner</div>
                    </div>
                    <div>
                        <div className="text-xl font-header text-white">0.4s</div>
                        <div className="text-[10px] font-mono text-primary uppercase tracking-wider">Latency</div>
                    </div>
                </div>

            </main>
        </div>
    );
};

export default Home;
