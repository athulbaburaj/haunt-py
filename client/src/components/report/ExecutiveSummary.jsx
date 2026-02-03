import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';

const ExecutiveSummary = ({ summary, loading }) => {
    const [displayedText, setDisplayedText] = useState('');

    // Typewriter effect
    useEffect(() => {
        if (!summary) return;

        let i = 0;
        const speed = 10; // ms per char
        setDisplayedText('');

        const interval = setInterval(() => {
            if (i < summary.length) {
                setDisplayedText((prev) => prev + summary.charAt(i));
                i++;
            } else {
                clearInterval(interval);
            }
        }, speed);

        return () => clearInterval(interval);
    }, [summary]);

    if (loading) {
        return (
            <div className="w-full bg-haunt-charcoal border border-primary/20 p-6 rounded-lg backdrop-blur-sm animate-pulse">
                <div className="h-4 bg-primary/10 w-1/3 mb-4 rounded"></div>
                <div className="space-y-2">
                    <div className="h-3 bg-white/5 w-full rounded"></div>
                    <div className="h-3 bg-white/5 w-5/6 rounded"></div>
                    <div className="h-3 bg-white/5 w-4/6 rounded"></div>
                </div>
            </div>
        );
    }

    if (!summary) return null;

    return (
        <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="w-full bg-haunt-charcoal border-l-4 border-primary p-6 rounded-r-lg shadow-lg relative overflow-hidden group mb-8"
        >
            {/* Background Tech Details */}
            <div className="absolute top-0 right-0 p-2 opacity-10 font-mono text-[10px] text-primary">
                // HAUNT_Net_V1 :: CONNECTED
            </div>

            <div className="flex flex-col gap-4">
                <div className="flex items-center gap-3 border-b border-primary/20 pb-2">
                    <div className="w-2 h-2 bg-primary rounded-full animate-pulse shadow-[0_0_10px_rgba(0,240,255,0.5)]"></div>
                    <h3 className="text-primary font-bold tracking-[0.2em] text-sm uppercase font-header">
                        Executive Analyst Summary
                    </h3>
                </div>

                <div className="font-mono text-gray-300 text-sm leading-relaxed whitespace-pre-wrap">
                    {displayedText}
                    <span className="inline-block w-2 h-4 bg-primary ml-1 animate-pulse align-middle"></span>
                </div>
            </div>
        </motion.div>
    );
};

export default ExecutiveSummary;
