import React from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Calendar, Download, Share2 } from 'lucide-react';
import { Button } from '../ui/Button';

const ReportHeader = ({
    teamName,
    reportType,
    mapName,
    timestamp,
    onExport,
    isLoading
}) => {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const matches = searchParams.get('matches');

    const handleBack = () => {
        if (mapName) {
            // If viewing a specific map, go back to the veto report (the hub)
            let url = `/report/veto/${encodeURIComponent(teamName)}`;
            if (matches) url += `?matches=${matches}`;
            navigate(url);
        } else {
            // If viewing the veto report, go back to home/search
            navigate('/');
        }
    };

    return (
        <header className="sticky top-0 z-50 bg-secondary/80 backdrop-blur-md border-b border-white/10 transition-all duration-300">
            <div className="container mx-auto px-4 h-20 flex items-center justify-between">

                {/* Left: Navigation & Title */}
                <div className="flex items-center gap-6">
                    <button
                        onClick={handleBack}
                        className="group flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-gray-500 hover:text-white transition-colors"
                    >
                        <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
                        <span className="hidden sm:inline font-display">{mapName ? "Back to Intel" : "New Operation"}</span>
                    </button>

                    <div className="h-8 w-0.5 bg-white/10 hidden sm:block" />

                    <div>
                        <div className="flex items-baseline gap-3">
                            <h1 className="text-3xl font-black italic uppercase tracking-tighter text-white leading-none font-display">
                                {teamName}
                            </h1>
                            <span className="text-xl font-bold text-tactical-red uppercase tracking-tight">
                                // {reportType} {mapName && <span className="text-tactical-cyan">/ {mapName}</span>}
                            </span>
                        </div>
                        <div className="flex items-center gap-2 text-[10px] font-mono text-gray-400 mt-1 uppercase tracking-wider">
                            <Calendar className="w-3 h-3" />
                            {isLoading ? 'ESTABLISHING UPLINK...' : `GENERATED: ${timestamp}`}
                        </div>
                    </div>
                </div>

                {/* Right: Actions */}
                <div className="flex items-center gap-3">
                    <Button
                        variant="secondary"
                        size="sm"
                        onClick={onExport}
                        disabled={isLoading}
                        className="hidden sm:flex items-center gap-2 border-white/10 hover:bg-white/5"
                    >
                        <Download className="w-4 h-4" />
                        <span className="text-xs font-bold">PDF</span>
                    </Button>
                </div>
            </div>

            {/* Loading Progress Bar */}
            {isLoading && (
                <div className="absolute bottom-0 left-0 w-full h-0.5 bg-gray-800 overflow-hidden">
                    <div className="h-full bg-primary animate-progress-indeterminate shadow-[0_0_10px_rgba(255,70,85,0.5)]" />
                </div>
            )}
        </header>
    );
};

export default ReportHeader;
