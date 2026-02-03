import React, { useState, useEffect } from 'react';
import { Clock, ArrowRight, Shield, Target } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const RecentScans = () => {
    const navigate = useNavigate();
    const [history, setHistory] = useState([]);

    useEffect(() => {
        const stored = localStorage.getItem('haunt_history');
        if (stored) {
            setHistory(JSON.parse(stored).slice(0, 4)); // Show top 4
        }
    }, []);

    if (history.length === 0) return null;

    return (
        <div className="w-full max-w-4xl mt-12">
            <div className="flex items-center gap-2 mb-4 text-haunt-gray text-xs font-mono uppercase tracking-widest">
                <Clock className="w-4 h-4 text-haunt-teal" />
                Recent Targets
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {history.map((item, idx) => (
                    <div
                        key={`${item.team}-${idx}`}
                        className="group relative bg-haunt-charcoal border border-white/5 hover:border-haunt-teal/50 transition-all duration-300 p-4 cursor-pointer overflow-hidden"
                        onClick={() => navigate(`/report/veto/${encodeURIComponent(item.team)}?matches=10`)}
                    >
                        {/* Hover Effect Background */}
                        <div className="absolute inset-0 bg-haunt-teal/5 opacity-0 group-hover:opacity-100 transition-opacity"></div>

                        <div className="relative z-10 flex flex-col h-full justify-between">
                            <div className="mb-2">
                                <h4 className="text-white font-header text-xl tracking-wider">{item.team}</h4>
                                <span className="text-[10px] text-haunt-gray font-mono">{new Date(item.date).toLocaleDateString()}</span>
                            </div>

                            <div className="flex items-center justify-between mt-2">
                                <span className="text-[10px] font-bold text-haunt-teal bg-haunt-teal/10 px-2 py-1 rounded">
                                    MATCH PREP
                                </span>
                                <ArrowRight className="w-4 h-4 text-haunt-gray group-hover:text-haunt-teal group-hover:translate-x-1 transition-all" />
                            </div>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default RecentScans;
