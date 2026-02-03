import React from 'react';
import { motion } from 'framer-motion';
import { Brain, TrendingUp, AlertTriangle } from 'lucide-react';

const AIPrediction = ({ prediction }) => {
    if (!prediction) return null;

    const { win_probability, confidence_score, predicted_winner, reasoning } = prediction;
    const isWin = win_probability >= 50;

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="tactical-card p-6 bg-haunt-charcoal border border-primary/20 relative overflow-hidden group mb-8"
        >
            {/* Animated Glow - Ambient */}
            <div className={`absolute -right-20 -top-20 w-64 h-64 bg-${isWin ? 'primary' : 'accent'}/10 rounded-full blur-3xl group-hover:bg-${isWin ? 'primary' : 'accent'}/20 transition-all duration-1000 animate-pulse-glow`}></div>

            <div className="flex flex-col md:flex-row gap-8 relative z-10">
                {/* Gauge Section */}
                <div className="flex-shrink-0 flex flex-col items-center justify-center w-full md:w-48">
                    <div className="relative w-32 h-32 flex items-center justify-center">
                        {/* Circular Progress (SVG) */}
                        <svg className="w-full h-full transform -rotate-90">
                            <circle
                                cx="64" cy="64" r="60"
                                className="stroke-gray-800"
                                strokeWidth="8"
                                fill="transparent"
                            />
                            <circle
                                cx="64" cy="64" r="60"
                                className={isWin ? "stroke-primary" : "stroke-accent"}
                                strokeWidth="8"
                                fill="transparent"
                                strokeDasharray={377}
                                strokeDashoffset={377 - (377 * win_probability) / 100}
                                strokeLinecap="round"
                                style={{ transition: 'stroke-dashoffset 2s ease-out' }}
                            />
                        </svg>

                        <div className="absolute inset-0 flex flex-col items-center justify-center">
                            <span className="text-3xl font-bold font-header text-white">{win_probability}%</span>
                            <span className="text-[10px] uppercase font-mono text-gray-500 tracking-wider">Win Prob</span>
                        </div>
                    </div>
                </div>

                {/* Content Section */}
                <div className="flex-grow space-y-4">
                    <div className="flex items-center gap-3 border-b border-white/5 pb-2">
                        <Brain className="w-5 h-5 text-primary" />
                        <h3 className="text-lg font-bold font-header text-white tracking-wider">NEURAL MATCH PREDICTION</h3>
                        <div className="ml-auto flex items-center gap-2">
                            <div className="flex gap-0.5">
                                {[...Array(10)].map((_, i) => (
                                    <div
                                        key={i}
                                        className={`w-1 h-3 rounded-sm ${i < confidence_score ? 'bg-primary' : 'bg-gray-800'}`}
                                    />
                                ))}
                            </div>
                            <span className="text-[10px] font-mono text-gray-500">CONFIDENCE</span>
                        </div>
                    </div>

                    <div className="space-y-2">
                        <div className="flex items-center gap-2 text-sm font-mono text-gray-400">
                            <span>PREDICTED WINNER:</span>
                            <span className={`font-bold ${isWin ? 'text-primary' : 'text-accent'}`}>{predicted_winner || "Calculating..."}</span>
                        </div>
                        <p className="text-gray-300 leading-relaxed text-sm font-sans border-l-2 border-primary/30 pl-4 py-1">
                            {reasoning || "Insufficient data for neural analysis."}
                        </p>
                    </div>

                    {/* Floating decorator */}
                    <div className="absolute bottom-4 right-4 text-[10px] font-mono text-primary/30 animate-pulse">
                        V.E.R.N. ENGINE // ACTIVE
                    </div>
                </div>
            </div>
        </motion.div>
    );
};

export default AIPrediction;
