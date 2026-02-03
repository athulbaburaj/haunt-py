import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Target, Users, Layers, Crosshair, AlertTriangle, RefreshCcw, Shield, Swords, Zap, Activity, Trophy } from 'lucide-react';
import { Button } from '../components/ui/Button';
import ReportContent from '../components/ReportContent'; // We might need to look at this component later to fully unify styles

// --- Shared Components ---
import ReportHeader from '../components/report/ReportHeader';
import { StatCard } from '../components/ui/StatCard';
import { SectionCard } from '../components/ui/SectionCard';
import { InfoBox } from '../components/ui/InfoBox';
import { LoadingSpinner } from '../components/ui/LoadingSpinner';
import TacticalLoader from '../components/ui/TacticalLoader';
import ExecutiveSummary from '../components/report/ExecutiveSummary';
import AIPrediction from '../components/report/AIPrediction';

// --- Custom Hook for Data Fetching ---
// (Kept same logic, just moved to cleaner internal structure)
const useReportData = (teamName, matches, mapName) => {
    const [data, setData] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [progress, setProgress] = useState(0);
    const [statusMessage, setStatusMessage] = useState('Initializing...');

    useEffect(() => {
        let evtSource = null;
        setIsLoading(true);
        setError(null);
        setProgress(0);

        const fetchData = () => {
            // Check cache first
            const cacheKey = `report_data_${encodeURIComponent(teamName)}_${matches}_${encodeURIComponent(mapName || 'all')}`;
            const cached = sessionStorage.getItem(cacheKey);

            if (cached) {
                try {
                    setData(JSON.parse(cached));
                    setIsLoading(false);
                    setProgress(100);
                    setStatusMessage('Data retrieved from cache');
                    return;
                } catch (e) {
                    console.error("Cache parse error", e);
                    sessionStorage.removeItem(cacheKey);
                }
            }

            let url = `/api/generate-report-stream?team=${encodeURIComponent(teamName)}&matches=${matches}`;
            if (mapName) url += `&map=${encodeURIComponent(mapName)}`;

            evtSource = new EventSource(url);

            evtSource.addEventListener('progress', (event) => {
                const d = JSON.parse(event.data);
                setProgress(d.percent);
                setStatusMessage(d.message);
            });

            evtSource.addEventListener('complete', (event) => {
                const d = JSON.parse(event.data);
                setData(d.raw_data);
                setIsLoading(false);
                evtSource.close();
                // Cache the result
                sessionStorage.setItem(cacheKey, JSON.stringify(d.raw_data));
            });

            evtSource.addEventListener('error', (event) => {
                try {
                    const d = JSON.parse(event.data);
                    setError(d);
                } catch (e) {
                    if (!data) setError({ message: "Connection lost" });
                }
                setIsLoading(false);
                if (evtSource) evtSource.close();
            });
        };

        fetchData();

        return () => {
            if (evtSource) evtSource.close();
        };
    }, [teamName, matches, mapName]);

    return { data, isLoading, error, progress, statusMessage };
};

// --- Main Page Component ---

const Report = () => {
    const { teamName, mapName } = useParams();
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const matches = searchParams.get('matches') || 10;
    const today = new Date().toLocaleDateString('en-US', { day: 'numeric', month: 'short', year: 'numeric' });

    const { data, isLoading, error, progress, statusMessage } = useReportData(teamName, matches, mapName);

    const handleExport = () => window.print();

    // Loading State
    if (isLoading) {
        return (
            <div className="min-h-screen bg-haunt-black flex flex-col font-sans relative">
                <ReportHeader teamName={teamName} reportType="MATCH PREP" mapName={mapName} isLoading={true} />
                <div className="flex-grow flex flex-col items-center justify-center p-8 text-center space-y-8 relative z-10 w-full">
                    <TacticalLoader text={statusMessage || "ESTABLISHING UPLINK"} />
                </div>
            </div>
        );

    }

    // Error State
    if (error) {
        return (
            <div className="min-h-screen bg-haunt-black flex flex-col font-sans">
                <ReportHeader teamName={teamName} reportType="MATCH PREP" mapName={mapName} />
                <div className="flex-grow flex flex-col items-center justify-center p-4">
                    <InfoBox type="danger" title="Mission Aborted" className="max-w-md w-full">
                        <div className="space-y-4">
                            <p>{error.message || "Failed to generate scouting report."}</p>
                            <div className="flex gap-2">
                                <Button size="sm" onClick={() => window.location.reload()}>Retry</Button>
                                <Button size="sm" variant="ghost" onClick={() => navigate('/')}>Cancel</Button>
                            </div>
                        </div>
                    </InfoBox>
                </div>
            </div>
        );
    }

    // Data Calculation
    const winRate = data?.strategy?.pistol_rounds?.overall_win_rate
        ? (data.strategy.pistol_rounds.overall_win_rate * 100).toFixed(0)
        : 0;

    // Note: Some of these might be placeholder if backend structure differs, relying on previous structure
    const totalRounds = data?.strategy?.rounds_analyzed || 0;
    const uniqueComps = data?.compositions?.unique_compositions || 0;

    return (
        <div className="min-h-screen bg-haunt-black text-white font-sans pb-20 relative overflow-hidden">
            {/* Ambient Background */}
            <div className="fixed inset-0 pointer-events-none">
                <div className="absolute top-20 right-20 w-96 h-96 bg-primary/5 rounded-full blur-3xl animate-pulse-glow"></div>
                <div className="absolute bottom-20 left-20 w-64 h-64 bg-accent/5 rounded-full blur-3xl" style={{ animationDelay: '2s' }}></div>
            </div>
            <ReportHeader
                teamName={teamName}
                reportType="MATCH PREP"
                mapName={mapName}
                timestamp={today}
                onExport={handleExport}
            />

            <main className="container mx-auto px-4 py-8 space-y-8">

                {/* 0. Executive Summary (AI) - Removed */}
                {/* <ExecutiveSummary
                    summary={data?.strategy?.executive_summary}
                    loading={isLoading && progress > 50 && !data}
                /> */}

                {/* 0.5 AI Prediction - Removed per user request */}
                {/* <AIPrediction prediction={data?.ai_analysis?.prediction} /> */}

                {/* 1. Summary Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <StatCard
                        label="Matches Scanned"
                        value={data?.strategy?.matches_analyzed || 0}
                        icon={Target}
                    />
                    <StatCard
                        label="Win Rate"
                        value={`${winRate}%`}
                        type={winRate >= 50 ? 'success' : 'danger'}
                        icon={Trophy}
                        subtext="On Selected Map"
                    />
                    <StatCard
                        label="Total Rounds"
                        value={totalRounds}
                        icon={Layers}
                    />
                    <StatCard
                        label="Compositions"
                        value={uniqueComps}
                        icon={Users}
                        type="neutral"
                        subtext="Unique Lineups"
                    />
                </div>

                {/* 2. Executive Summary / Alerts */}
                {/* This is a placeholder for where high-level AI insights would go */}
                {/* 2. AI Tactical Insights */}
                <div className="grid md:grid-cols-2 gap-4">
                    {(data?.insights || []).length > 0 ? (
                        data.insights.map((insight, idx) => (
                            <InfoBox
                                key={idx}
                                type={insight.type === 'risk' ? 'danger' : insight.type === 'opportunity' ? 'success' : 'warning'}
                                title={insight.title}
                                className="bg-haunt-charcoal/50 border border-white/5"
                            >
                                {insight.text}
                            </InfoBox>
                        ))
                    ) : (
                        /* Fallback/Loading State or Empty */
                        null
                    )}
                </div>

                {/* 3. Detailed Report Content */}
                {/* Wrapping existing ReportContent for now, but in future this should be broken down into SectionCards */}
                <SectionCard title="Tactical Analysis" icon={Crosshair} defaultOpen={true}>
                    <ReportContent data={data} />
                </SectionCard>

            </main>
        </div>
    );
};

export default Report;
