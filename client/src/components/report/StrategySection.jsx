import React from 'react';
import { motion } from 'framer-motion';
import {
    BarChart, Bar, XAxis, YAxis, Tooltip as RechartsTooltip, ResponsiveContainer, Cell
} from 'recharts';
import {
    Target, Zap, Shield, Map, Clock, Lightbulb,
    TrendingUp, AlertCircle, Crosshair
} from 'lucide-react';

const StrategyCard = ({ title, icon: Icon, children, delay = 0, className = "" }) => (
    <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.5, delay }}
        className={`bg-gray-800/40 backdrop-blur-sm border border-white/5 rounded-xl overflow-hidden hover:border-white/10 transition-colors group ${className}`}
    >
        <div className="p-5 border-b border-white/5 flex items-center justify-between">
            <div className="flex items-center gap-3">
                <div className="p-2 bg-white/5 rounded-lg text-primary group-hover:text-white group-hover:bg-primary transition-all duration-300">
                    <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-bold text-gray-200 uppercase tracking-wide text-sm">{title}</h3>
            </div>
            <div className="w-1.5 h-1.5 rounded-full bg-primary/50 group-hover:bg-primary group-hover:shadow-[0_0_8px_rgba(255,70,85,0.8)] transition-all duration-300" />
        </div>
        <div className="p-6">
            {children}
        </div>
    </motion.div>
);

const ProgressBar = ({ value, color = "bg-primary", label, subLabel, height = "h-2" }) => (
    <div className="space-y-1.5">
        <div className="flex justify-between text-xs font-medium uppercase tracking-wider text-gray-400">
            <span>{label}</span>
            <div className="flex items-center gap-2">
                {subLabel && <span className="text-gray-500 text-[10px]">{subLabel}</span>}
                <span className="text-white">{value}%</span>
            </div>
        </div>
        <div className={`w-full bg-gray-900 rounded-full overflow-hidden ${height}`}>
            <motion.div
                initial={{ width: 0 }}
                whileInView={{ width: `${value}%` }}
                transition={{ duration: 1, ease: "easeOut" }}
                className={`h-full rounded-full ${color}`}
            />
        </div>
    </div>
);

const PistolRoundCard = ({ data }) => {
    if (!data) return null;
    const { attack, defense, overall_win_rate } = data;

    return (
        <StrategyCard title="Pistol Rounds" icon={Zap} delay={0.1}>
            <div className="space-y-6">
                <div className="flex text-4xl font-black font-mono text-white gap-2 items-baseline">
                    {(overall_win_rate * 100).toFixed(0)}%
                    <span className="text-xs font-sans font-bold text-gray-500 uppercase tracking-widest">Win Rate</span>
                </div>

                <div className="space-y-4">
                    <div className="bg-gray-900/50 p-3 rounded-lg border border-white/5">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs font-bold text-red-400 uppercase flex items-center gap-1">
                                <Crosshair className="w-3 h-3" /> Attack
                            </span>
                            <span className="text-[10px] text-gray-500">{attack.total_played || 0} Rounds</span>
                        </div>
                        <div className="text-sm text-gray-300 mb-2 truncate">
                            <span className="text-gray-500">Strat:</span> {attack.attack_style || "Default"}
                        </div>
                        <ProgressBar
                            label="Success Rate"
                            value={Math.round((attack.rush_success_rate || 0) * 100)}
                            color="bg-red-500"
                            height="h-1.5"
                        />
                    </div>

                    <div className="bg-gray-900/50 p-3 rounded-lg border border-white/5">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs font-bold text-cyan-400 uppercase flex items-center gap-1">
                                <Shield className="w-3 h-3" /> Defense
                            </span>
                            <span className="text-[10px] text-gray-500">{defense.rounds_played || 0} Rounds</span>
                        </div>
                        <ProgressBar
                            label="Hold Rate"
                            value={Math.round((defense.win_rate || 0) * 100)}
                            color="bg-cyan-500"
                            height="h-1.5"
                        />
                    </div>
                </div>

                <div className="flex gap-2 items-start bg-yellow-500/10 p-3 rounded-lg border border-yellow-500/20">
                    <Lightbulb className="w-4 h-4 text-yellow-500 mt-0.5 shrink-0" />
                    <div className="space-y-1">
                        <div className="text-xs font-bold text-yellow-500 uppercase">Strategic Insight</div>
                        <p className="text-xs text-gray-400 leading-relaxed">
                            {attack.most_targeted_site ? `High tendency to rush ${attack.most_targeted_site} site on pistol rounds.` : "Standard default playstyle detected."}
                        </p>
                    </div>
                </div>
            </div>
        </StrategyCard>
    );
};

const SitePerformanceCard = ({ preferences }) => {
    if (!preferences) return null;

    // Prepare chart data
    const aRate = Math.round((preferences.A_rate || 0) * 100);
    const bRate = Math.round((preferences.B_rate || 0) * 100);
    const cRate = Math.min(100 - aRate - bRate, 0); // Handle C site if applicable (future proofing) or just normalize to 100 if A+B != 100 (which it should roughly be)

    // For 2-site maps, assume A+B = 100 roughly. 
    // Normalized for the chart stacking
    const total = aRate + bRate;
    const aPct = Math.round((aRate / total) * 100);
    const bPct = 100 - aPct;

    const data = [
        { name: 'Preference', A: aRate, B: bRate }
    ];

    return (
        <StrategyCard title="Site Preference" icon={Target} delay={0.2}>
            <div className="h-full flex flex-col justify-between">
                <div className="flex justify-center gap-8 mb-6">
                    <div className="text-center">
                        <div className="text-2xl font-bold text-red-500">{aRate}%</div>
                        <div className="text-[10px] uppercase font-bold text-gray-500">A Site</div>
                    </div>
                    <div className="text-center">
                        <div className="text-2xl font-bold text-cyan-500">{bRate}%</div>
                        <div className="text-[10px] uppercase font-bold text-gray-500">B Site</div>
                    </div>
                </div>

                <div className="h-12 mb-6">
                    <ResponsiveContainer width="100%" height="100%">
                        <BarChart layout="vertical" data={data} stackOffset="expand">
                            <XAxis type="number" hide />
                            <YAxis type="category" dataKey="name" hide />
                            <RechartsTooltip cursor={false} content={<></>} />
                            <Bar dataKey="A" stackId="a" fill="#ef4444" radius={[4, 0, 0, 4]}>
                                <Cell fill="#ef4444" />
                            </Bar>
                            <Bar dataKey="B" stackId="a" fill="#06b6d4" radius={[0, 4, 4, 0]}>
                                <Cell fill="#06b6d4" />
                            </Bar>
                        </BarChart>
                    </ResponsiveContainer>
                </div>

                <div className="space-y-3">
                    <div className="flex justify-between items-center text-xs border-b border-white/5 pb-2">
                        <span className="text-gray-400">Pistol Round Pref</span>
                        <span className="font-bold text-white bg-gray-700 px-2 py-0.5 rounded">
                            {preferences.pistol_preference || "Neutral"}
                        </span>
                    </div>
                    <div className="flex justify-between items-center text-xs">
                        <span className="text-gray-400">Full Buy Pref</span>
                        <span className="font-bold text-white bg-gray-700 px-2 py-0.5 rounded">
                            {preferences.full_buy_preference || "Neutral"}
                        </span>
                    </div>
                </div>

                <div className="mt-4 pt-4 border-t border-white/5">
                    <p className="text-[10px] text-gray-400 italic">
                        "{preferences.context || "Balanced site usage observed."}"
                    </p>
                </div>
            </div>
        </StrategyCard>
    );
};

const DefaultSetupCard = ({ setup }) => {
    if (!setup) return null;
    return (
        <StrategyCard title="Default Setup" icon={Map} delay={0.3}>
            <div className="flex items-center justify-between mb-6">
                <div>
                    <div className="text-3xl font-black text-white">{setup.most_common || "UNKNOWN"}</div>
                    <div className="text-[10px] text-gray-500 uppercase tracking-widest font-bold">Standard Formation</div>
                </div>
                <div className="text-right">
                    <div className="text-xl font-bold text-primary">{(Math.round(setup.frequency * 100))}%</div>
                    <div className="text-[10px] text-gray-500 uppercase">Frequency</div>
                </div>
            </div>

            <div className="space-y-2">
                <div className="text-[10px] text-gray-400 uppercase font-bold mb-2">Map Variations</div>
                {Object.entries(setup.map_specific || {}).slice(0, 3).map(([map, formation], idx) => (
                    <div key={map} className="flex justify-between items-center bg-gray-900/30 p-2 rounded border border-white/5">
                        <span className="text-xs text-gray-300 font-medium">{map}</span>
                        <span className="text-xs font-mono text-primary bg-primary/10 px-2 py-0.5 rounded border border-primary/20">
                            {formation}
                        </span>
                    </div>
                ))}
            </div>
        </StrategyCard>
    );
};

const TempoCard = ({ tempo }) => {
    if (!tempo) return null;

    const fast = Math.round(tempo.fast_execute_percentage || 0);
    const slow = Math.round(tempo.slow_default_percentage || 0);
    const mid = 100 - fast - slow; // Infer mid-round

    return (
        <StrategyCard title="Tempo Analysis" icon={Clock} delay={0.4}>
            <div className="mb-6">
                <div className="text-lg font-bold text-white">{tempo.style || "Balanced"}</div>
                <div className="text-[10px] text-gray-500 uppercase tracking-wide">Overall Pace</div>
            </div>

            <div className="space-y-5">
                <div className="space-y-1">
                    <div className="flex justify-between text-xs">
                        <span className="text-red-400 font-bold">Fast Execute</span>
                        <span className="text-gray-400">{fast}%</span>
                    </div>
                    <div className="w-full bg-gray-900 h-1.5 rounded-full overflow-hidden">
                        <motion.div
                            initial={{ width: 0 }}
                            whileInView={{ width: `${fast}%` }}
                            transition={{ duration: 1 }}
                            className="h-full bg-gradient-to-r from-red-600 to-red-400"
                        />
                    </div>
                </div>

                <div className="space-y-1">
                    <div className="flex justify-between text-xs">
                        <span className="text-yellow-400 font-bold">Mid-Round Default</span>
                        <span className="text-gray-400">{mid}%</span>
                    </div>
                    <div className="w-full bg-gray-900 h-1.5 rounded-full overflow-hidden">
                        <motion.div
                            initial={{ width: 0 }}
                            whileInView={{ width: `${mid}%` }}
                            transition={{ duration: 1, delay: 0.1 }}
                            className="h-full bg-gradient-to-r from-yellow-600 to-yellow-400"
                        />
                    </div>
                </div>

                <div className="space-y-1">
                    <div className="flex justify-between text-xs">
                        <span className="text-blue-400 font-bold">Slow / Late</span>
                        <span className="text-gray-400">{slow}%</span>
                    </div>
                    <div className="w-full bg-gray-900 h-1.5 rounded-full overflow-hidden">
                        <motion.div
                            initial={{ width: 0 }}
                            whileInView={{ width: `${slow}%` }}
                            transition={{ duration: 1, delay: 0.2 }}
                            className="h-full bg-gradient-to-r from-blue-600 to-blue-400"
                        />
                    </div>
                </div>
            </div>

            <div className="mt-6 flex justify-between gap-4 text-center">
                <div className="bg-gray-900/50 p-2 rounded flex-1 border border-white/5">
                    <div className="text-[10px] text-gray-500 uppercase">Avg Attack</div>
                    <div className="text-sm font-bold text-white font-mono">{tempo.by_side?.attack_avg ? `${tempo.by_side.attack_avg}s` : '-'}</div>
                </div>
                <div className="bg-gray-900/50 p-2 rounded flex-1 border border-white/5">
                    <div className="text-[10px] text-gray-500 uppercase">Avg Defense</div>
                    <div className="text-sm font-bold text-white font-mono">{tempo.by_side?.defense_avg ? `${tempo.by_side.defense_avg}s` : '-'}</div>
                </div>
            </div>
        </StrategyCard>
    );
};

const UtilityUsageCard = ({ utilityData, agentMetadata }) => {
    if (!utilityData || !utilityData.available) return null;

    const { attack_top, defense_top, most_used_overall } = utilityData;

    const formatAbilityName = (name) => {
        if (!name) return "Unknown Ability";
        // Replace hyphens with spaces and capitalize words
        return name
            .replace(/-/g, ' ')
            .replace(/\b\w/g, c => c.toUpperCase());
    };

    const getAbilityInfo = (name) => {
        if (!agentMetadata || !name) return null;

        // Normalize search term: replace hyphens with spaces, lowercase
        const searchName = name.replace(/-/g, ' ').toLowerCase();

        // Search through all agents to find the ability
        const agents = Object.values(agentMetadata);
        for (const agent of agents) {
            // Check each ability
            const ability = agent.abilities?.find(a => {
                const aName = a.displayName?.toLowerCase();
                return aName === searchName || aName === name.toLowerCase();
            });

            if (ability) return { icon: ability.displayIcon, agentName: agent.displayName };
        }
        return null;
    };

    const AbilityList = ({ items, side }) => (
        <div className="space-y-3">
            <h4 className={`text-xs font-bold uppercase mb-2 flex items-center gap-2 ${side === 'attack' ? 'text-red-400' : 'text-cyan-400'}`}>
                {side === 'attack' ? <Crosshair className="w-3 h-3" /> : <Shield className="w-3 h-3" />}
                {side} Top Utilities
            </h4>
            {items && items.length > 0 ? (
                items.map((item, idx) => {
                    const info = getAbilityInfo(item.name);
                    return (
                        <div key={idx} className="flex items-center justify-between bg-gray-900/30 p-2 rounded border border-white/5 group hover:bg-gray-800/50 transition-colors">
                            <div className="flex items-center gap-2 overflow-hidden">
                                {info?.icon ? (
                                    <img src={info.icon} alt={item.name} className="w-8 h-8 rounded bg-gray-800 object-contain p-0.5" />
                                ) : (
                                    <div className="w-8 h-8 rounded bg-gray-800 flex items-center justify-center text-gray-600 text-xs font-bold">?</div>
                                )}
                                <div className="min-w-0">
                                    <div className="text-sm font-medium text-gray-200 truncate">{formatAbilityName(item.name)}</div>
                                    {info?.agentName && (
                                        <div className="text-[10px] text-gray-500 uppercase tracking-wider">{info.agentName}</div>
                                    )}
                                </div>
                            </div>
                            <div className="bg-gray-800 px-2 py-0.5 rounded text-xs font-bold font-mono text-gray-400 group-hover:text-white transition-colors">
                                {item.count}
                            </div>
                        </div>
                    );
                })
            ) : (
                <div className="text-xs text-gray-600 italic py-2">No data available</div>
            )}
        </div>
    );

    const mostUsedInfo = getAbilityInfo(most_used_overall);
    const formattedMostUsed = formatAbilityName(most_used_overall);

    return (
        <StrategyCard title="Utility Usage" icon={Zap} delay={0.5}>
            <div className="mb-6 flex items-center justify-between">
                <div>
                    <div className="text-lg font-bold text-white capitalize">{formattedMostUsed}</div>
                    <div className="text-[10px] text-gray-500 uppercase tracking-wide">Most Used Ability</div>
                </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
                <AbilityList items={attack_top} side="attack" />
                <AbilityList items={defense_top} side="defense" />
            </div>
        </StrategyCard>
    );
};

// Main Component
const StrategySection = ({ strategyData, agentMetadata }) => {
    if (!strategyData) return null;

    return (
        <section className="space-y-6">
            <div className="flex items-center gap-3 mb-6">
                <div className="bg-primary/10 p-2 rounded-lg">
                    <Target className="w-6 h-6 text-primary" />
                </div>
                <div>
                    <h2 className="text-2xl font-black font-valorant tracking-wide uppercase text-white">Target Analysis</h2>
                    <p className="text-xs text-gray-500 font-mono">STRATEGIC TENDENCIES & PATTERNS</p>
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-2 gap-6">
                <PistolRoundCard data={strategyData.pistol_rounds} />
                <DefaultSetupCard setup={strategyData.default_setup} />
                <UtilityUsageCard utilityData={strategyData.utility_usage} agentMetadata={agentMetadata} />
            </div>

            {/* Coach's Clipboard - HIDDEN PER USER REQUEST (Hardcoded/Fallback data concerns)
            {strategyData.insights && strategyData.insights.length > 0 && (
                <div className="mt-8">
                    <div className="bg-gradient-to-r from-yellow-500/10 to-orange-500/10 border border-yellow-500/20 rounded-xl p-6 relative overflow-hidden">
                        <div className="absolute top-0 right-0 p-4 opacity-10">
                            <Lightbulb className="w-24 h-24 text-yellow-500" />
                        </div>

                        <div className="relative z-10">
                            <div className="flex items-center gap-3 mb-4">
                                <div className="p-2 bg-yellow-500/20 rounded-lg">
                                    <Lightbulb className="w-6 h-6 text-yellow-500" />
                                </div>
                                <h3 className="text-xl font-black font-valorant uppercase text-white tracking-wide">Coach's Clipboard</h3>
                            </div>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {strategyData.insights.map((insight, idx) => (
                                    <div key={idx} className="bg-gray-900/60 backdrop-blur-sm border border-white/5 p-4 rounded-lg flex gap-4 hover:border-yellow-500/30 transition-colors">
                                        <div className={`mt-1 w-1.5 h-1.5 rounded-full shrink-0 ${insight.type === 'risk' ? 'bg-red-500 box-shadow-red' :
                                            insight.type === 'opportunity' ? 'bg-green-500 box-shadow-green' : 'bg-blue-500'
                                            }`} />
                                        <div>
                                            <div className={`text-xs font-bold uppercase mb-1 ${insight.type === 'risk' ? 'text-red-400' :
                                                insight.type === 'opportunity' ? 'text-green-400' : 'text-blue-400'
                                                }`}>
                                                {insight.title}
                                            </div>
                                            <p className="text-sm text-gray-300 leading-relaxed font-medium">
                                                {insight.text}
                                            </p>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            )}
            */}
        </section>
    );
};

export default StrategySection;
