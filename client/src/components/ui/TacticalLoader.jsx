import React from 'react';
import '../../styles/tactical.css';

const TacticalLoader = ({ text = "SYSTEM INITIALIZING" }) => {
    return (
        <div className="flex flex-col items-center justify-center gap-6 h-full min-h-[50vh]">
            <div className="relative w-24 h-24 flex items-center justify-center">
                {/* Outer Ring */}
                <div className="absolute inset-0 border-2 border-tactical-red/20 opacity-50 rounded-full animate-ping" />

                {/* Hex Spinners */}
                <div className="loader-hex absolute" />
                <div className="loader-hex absolute opacity-50 rotate-45 scale-75" style={{ animationDirection: 'reverse', animationDuration: '3s' }} />

                {/* Center Core */}
                <div className="w-2 h-2 bg-white rounded-full shadow-[0_0_15px_white] animate-pulse z-10" />
            </div>

            <div className="flex flex-col items-center gap-2">
                <div className="text-tactical-cyan font-display font-bold tracking-[0.2em] text-lg animate-pulse">
                    {text}
                </div>
                {/* Progress Bar */}
                <div className="w-48 h-1 bg-gray-800 relative overflow-hidden">
                    <div className="absolute top-0 left-0 h-full bg-gradient-to-r from-tactical-red to-tactical-cyan animate-[shimmer_2s_infinite]" style={{ width: '100%' }} />
                </div>
                <div className="flex justify-between w-48 text-[10px] font-mono text-gray-500 uppercase">
                    <span>Data Uplink</span>
                    <span>Secure</span>
                </div>
            </div>
        </div>
    );
};

export default TacticalLoader;
