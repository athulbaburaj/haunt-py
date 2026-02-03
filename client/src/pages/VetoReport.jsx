import React, { useState, useEffect } from 'react';
import { useParams, useLocation, useNavigate, Link } from 'react-router-dom';
import { Target, Users, Trophy, MapIcon, ArrowRight, Shield } from 'lucide-react';
import { Button } from '../components/ui/Button';
import TacticalLoader from '../components/ui/TacticalLoader';

// --- Shared Components ---
import ReportHeader from '../components/report/ReportHeader';
import VetoSimulation from '../components/report/VetoSimulation';
import { StatCard } from '../components/ui/StatCard';
import { SectionCard } from '../components/ui/SectionCard';
import { InfoBox } from '../components/ui/InfoBox';

// --- Local Sub-Components ---

const StrategyCard = ({ type, map, winRate, record, reason, confidence }) => {
    const isBan = type === 'BAN';
    return (
        <div className={`tactical-card p-6 h-full flex flex-col ${isBan
            ? 'border-tactical-red/40 bg-gradient-to-br from-tactical-red/10 to-transparent'
            : 'border-tactical-cyan/40 bg-gradient-to-br from-tactical-cyan/10 to-transparent'
            }`}>
            <div className="flex justify-between items-start mb-4">
                <div>
                    <div className={`text-xs font-bold uppercase tracking-[0.2em] mb-1 ${isBan ? 'text-tactical-red' : 'text-tactical-cyan'}`}>
                        {type} Priority #1
                    </div>
                    <h3 className="text-4xl font-black italic tracking-tighter uppercase text-white font-display">{map}</h3>
                </div>
                <div className="text-right">
                    <div className={`text-3xl font-bold font-display ${winRate > 50 ? 'text-tactical-cyan' : 'text-tactical-red'}`}>
                        {winRate}% WR
                    </div>
                    <div className="text-xs font-mono text-gray-400">{record}</div>
                </div>
            </div>

            <p className="text-lg font-medium text-gray-200 mb-6 flex-grow font-sans border-l-2 border-white/10 pl-4">"{reason}"</p>

            <div className="flex items-center gap-2 text-[10px] font-bold text-gray-500 uppercase tracking-wider mt-auto">
                Algorithm Confidence
                <div className="flex gap-1">
                    {[1, 2, 3, 4, 5].map((i) => (
                        <div key={i} className={`w-1.5 h-1.5 ${i <= confidence ? (isBan ? 'bg-tactical-red' : 'bg-tactical-cyan') : 'bg-gray-800'}`}
                            style={{ clipPath: 'polygon(50% 0%, 100% 25%, 100% 75%, 50% 100%, 0% 75%, 0% 25%)' }}
                        />
                    ))}
                </div>
            </div>
        </div>
    );
};

const MapPerformanceTable = ({ maps, teamName }) => {
    return (
        <div className="tactical-card p-0 overflow-hidden">
            <table className="w-full text-left text-sm border-collapse">
                <thead>
                    <tr className="border-b border-white/5 bg-black/40 text-gray-500 font-display uppercase text-xs tracking-wider">
                        <th className="p-4 font-bold border-r border-white/5">Map</th>
                        <th className="p-4 font-bold text-center border-r border-white/5">Matches</th>
                        <th className="p-4 font-bold text-center border-r border-white/5">Win Rate</th>
                        <th className="p-4 font-bold hidden md:table-cell border-r border-white/5">Form</th>
                        <th className="p-4 font-bold text-right">Action</th>
                    </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                    {maps.map((map) => (
                        <tr key={map.name} className="hover:bg-white/5 transition-colors group">
                            <td className="p-4 border-r border-white/5 relative">
                                <span className="font-bold text-white text-lg italic uppercase font-display block group-hover:translate-x-2 transition-transform duration-300 relative z-10">{map.name}</span>
                                <div className="absolute left-0 top-0 bottom-0 w-1 bg-tactical-red opacity-0 group-hover:opacity-100 transition-opacity" />
                                <div className="text-[10px] text-gray-500 md:hidden mt-1 font-mono uppercase">{map.wins}W - {map.losses}L</div>
                            </td>
                            <td className="p-4 text-gray-300 font-mono text-center border-r border-white/5 font-bold text-lg">{map.matches}</td>
                            <td className="p-4 text-center border-r border-white/5">
                                <div className="inline-flex flex-col items-center w-full">
                                    <span className={`font-bold font-display text-lg ${map.winRate >= 50 ? 'text-tactical-cyan' : 'text-tactical-red'}`}>{map.winRate}%</span>
                                    <div className="h-1.5 w-full bg-gray-800 relative overflow-hidden" style={{ clipPath: 'polygon(0 0, 100% 0, 100% 100%, 0 100%)' }}>
                                        <div className={`h-full ${map.winRate >= 50 ? 'bg-tactical-cyan' : 'bg-tactical-red'}`} style={{ width: `${map.winRate}%` }} />
                                    </div>
                                </div>
                            </td>
                            <td className="p-4 hidden md:table-cell border-r border-white/5">
                                <div className="flex gap-1">
                                    {map.form.map((res, i) => (
                                        <div key={i}
                                            className={`w-6 h-6 flex items-center justify-center text-[10px] font-bold font-display ${res === 'W' ? 'bg-tactical-cyan/20 text-tactical-cyan border border-tactical-cyan/30' : 'bg-tactical-red/20 text-tactical-red border border-tactical-red/30'}`}
                                            style={{ clipPath: 'polygon(20% 0%, 100% 0, 100% 100%, 0 100%, 0 20%)' }}
                                        >
                                            {res}
                                        </div>
                                    ))}
                                </div>
                            </td>
                            <td className="p-4 text-right">
                                <Link to={`/report/match/${encodeURIComponent(teamName)}/${encodeURIComponent(map.name)}`}>
                                    <Button size="xs" variant="ghost" className="opacity-50 group-hover:opacity-100 group-hover:text-tactical-cyan transition-all">
                                        ANALYZE <ArrowRight className="ml-1 w-3 h-3" />
                                    </Button>
                                </Link>
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};

// --- Main Page ---

const VetoReport = () => {
    const { teamName } = useParams();
    const location = useLocation();
    const numMatches = new URLSearchParams(location.search).get('matches') || 10;
    const today = new Date().toLocaleDateString('en-US', { day: 'numeric', month: 'short', year: 'numeric' });

    const [reportData, setReportData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchData = async () => {
            setLoading(true);
            setError(null);

            const cacheKey = `veto_data_${encodeURIComponent(teamName)}_${numMatches}`;
            const cached = sessionStorage.getItem(cacheKey);

            if (cached) {
                try {
                    setReportData(JSON.parse(cached));
                    setLoading(false);
                    return;
                } catch (e) {
                    console.error("Cache parse error", e);
                    sessionStorage.removeItem(cacheKey);
                }
            }

            try {
                const response = await fetch(`/api/veto-data?team=${encodeURIComponent(teamName)}&matches=${numMatches}`);
                if (!response.ok) throw new Error('Failed to fetch veto data');
                const data = await response.json();
                setReportData(data);
                sessionStorage.setItem(cacheKey, JSON.stringify(data));
            } catch (err) {
                console.error("Error fetching veto data:", err);
                setError(err.message);
            } finally {
                setLoading(false);
            }
        };

        if (teamName) fetchData();
    }, [teamName, numMatches]);

    if (loading) {
        return (
            <div className="min-h-screen bg-tactical-dark flex flex-col relative overflow-hidden">
                <div className="tactical-bg">
                    <div className="grid-overlay"></div>
                    <div className="hex-particle hex-1"></div>
                    <div className="hex-particle hex-3"></div>
                </div>
                <ReportHeader teamName={teamName} reportType="VETO ANALYSIS" isLoading={true} />
                <div className="flex-grow flex items-center justify-center relative z-10">
                    <TacticalLoader text={`SCANNING ${teamName}`} />
                </div>
            </div>
        );
    }

    if (error || !reportData) {
        return (
            <div className="min-h-screen bg-background flex flex-col">
                <ReportHeader teamName={teamName} reportType="VETO ANALYSIS" />
                <div className="flex-grow flex items-center justify-center p-4">
                    <InfoBox type="danger" title="Mission Failed" className="max-w-md">
                        {error || "Unable to retrieve strategic data. The target may be obfuscating their records."}
                        <Button className="mt-4 w-full" onClick={() => window.location.reload()}>Retry Operation</Button>
                    </InfoBox>
                </div>
            </div>
        );
    }

    const totalWins = (reportData?.maps || []).reduce((acc, m) => acc + (m.wins || 0), 0);
    const totalLosses = (reportData?.maps || []).reduce((acc, m) => acc + (m.losses || 0), 0);
    const winRate = reportData?.winRate || 0;

    return (
        <div className="min-h-screen bg-tactical-dark text-white font-sans pb-20 relative overflow-hidden">
            <div className="tactical-bg">
                <div className="grid-overlay"></div>
                <div className="hex-particle hex-1"></div>
                <div className="hex-particle hex-2"></div>
            </div>
            <ReportHeader
                teamName={teamName}
                reportType="VETO ANALYSIS"
                timestamp={today}
                onExport={() => window.print()}
            />

            <div className="container mx-auto px-4 py-8 space-y-8">

                {/* 1. Summary Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <StatCard
                        label="Matches Scanned"
                        value={reportData?.matchesAnalyzed || 0}
                        icon={Target}
                    />
                    <StatCard
                        label="Overall Win Rate"
                        value={`${winRate}%`}
                        type={winRate > 50 ? 'success' : 'danger'}
                        icon={Trophy}
                        subtext={`${totalWins}W - ${totalLosses}L`}
                    />
                    <StatCard
                        label="Rounds Analyzed"
                        value={reportData?.roundsPlayed || 0}
                        icon={Users}
                    />
                    <StatCard
                        label="Map Pool Depth"
                        value={reportData?.uniqueMaps || 0}
                        icon={MapIcon}
                        subtext="Unique Maps Played"
                        type="neutral"
                    />
                </div>

                {/* 2. Strategic Insights (Bans/Picks) */}
                <SectionCard title="Strategic Directives" icon={Shield} defaultOpen={true}>
                    <div className="grid md:grid-cols-2 gap-6 mb-6">
                        <StrategyCard
                            type="BAN"
                            map={reportData?.banPriority?.map || 'N/A'}
                            winRate={reportData?.banPriority?.winRate || 0}
                            record={reportData?.banPriority?.record || 'No Data'}
                            reason={reportData?.banPriority?.reason || 'Insufficient Data'}
                            confidence={reportData?.banPriority?.confidence || 0}
                        />
                        <StrategyCard
                            type="PICK"
                            map={reportData?.pickPriority?.map || 'N/A'}
                            winRate={reportData?.pickPriority?.winRate || 0}
                            record={reportData?.pickPriority?.record || 'No Data'}
                            reason={reportData?.pickPriority?.reason || 'Insufficient Data'}
                            confidence={reportData?.pickPriority?.confidence || 0}
                        />
                    </div>
                </SectionCard>

                {/* Veto Simulation */}
                <VetoSimulation teamName={teamName} mapPool={reportData?.maps || []} />

                {/* 3. Detailed Map Pool */}
                <SectionCard title="Map Pool Assessment" icon={MapIcon} defaultOpen={true}>
                    <MapPerformanceTable maps={reportData?.maps || []} teamName={teamName} />
                </SectionCard>

                {/* 4. Next Steps */}
                <div className="p-1 rounded-2xl bg-gradient-to-r from-gray-800 to-gray-900">
                    <div className="bg-black/80 rounded-xl p-8 text-center backdrop-blur-sm">
                        <div className="inline-flex p-3 rounded-full bg-primary mb-4 text-white shadow-lg shadow-primary/30">
                            <MapIcon className="w-6 h-6" />
                        </div>
                        <h2 className="text-2xl font-bold text-white mb-2">Initiate Tactical Prep</h2>
                        <p className="text-gray-400 mb-6 max-w-lg mx-auto">
                            The veto phase is just the beginning. Select the confirmed battleground to generate specific counter-strategies.
                        </p>
                        <div className="flex flex-wrap justify-center gap-3">
                            {(reportData?.maps || []).slice(0, 5).map(m => (
                                <Link key={m.name} to={`/report/match/${encodeURIComponent(teamName)}/${encodeURIComponent(m.name)}`}>
                                    <Button variant="outline" className="min-w-[120px]">
                                        {m.name}
                                    </Button>
                                </Link>
                            ))}
                        </div>
                    </div>
                </div>

            </div>
        </div>
    );
};

export default VetoReport;
