import React from 'react';
import { Target, Shield, Users, AlertTriangle } from 'lucide-react';
import StrategySection from './report/StrategySection';

const SectionHeader = ({ title, icon: Icon }) => (
    <div className="flex items-center gap-3 mb-6">
        <div className="bg-valorant-red/10 p-2 rounded-lg">
            <Icon className="w-6 h-6 text-valorant-red" />
        </div>
        <h2 className="text-2xl font-bold font-valorant tracking-wide uppercase">{title}</h2>
    </div>
);

const ReportContent = ({ data }) => {
    if (!data) return null;
    if (!data) return null;
    const { strategy = {}, players = [], compositions = {}, counters = {}, agent_metadata = {} } = data;

    return (
        <div className="max-w-7xl mx-auto px-6 py-8 space-y-12 animate-fade-in pb-32">

            {/* Key Strategies Section */}
            <StrategySection strategyData={strategy} agentMetadata={agent_metadata} />

            {/* 3. Detailed Player Analysis */}
            <section>
                <SectionHeader title="Player Analysis" icon={Users} />
                <div className="grid md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
                    {players.map((player, idx) => {
                        const stats = player.stats || {};
                        return (
                            <div key={idx} className="bg-gray-800/60 p-4 rounded-xl border border-gray-700 hover:border-valorant-red/50 transition-all duration-300 group hover:-translate-y-1">
                                <div className="flex justify-between items-start mb-3">
                                    <div>
                                        <h3 className="text-lg font-bold text-white leading-tight truncate">{player.player_name || 'Unknown'}</h3>
                                        <div className="text-[10px] font-bold text-valorant-cyan uppercase tracking-widest">{player.primary_role || 'Flex'}</div>
                                    </div>
                                    <div className="text-right">
                                        <div className="text-xl font-bold font-mono text-valorant-red">{(stats.kd_ratio || 0).toFixed(2)}</div>
                                        <div className="text-[10px] text-gray-500 uppercase">K/D</div>
                                    </div>
                                </div>

                                <div className="grid grid-cols-2 gap-2 mb-4 bg-gray-900/50 p-2 rounded-lg">
                                    <div className="text-center">
                                        <div className="text-sm font-bold text-white">{(stats.avg_kills || 0).toFixed(1)}</div>
                                        <div className="text-[10px] text-gray-500">Kills/Map</div>
                                    </div>
                                    <div className="text-center border-l border-gray-700">
                                        <div className="text-sm font-bold text-white">{(stats.first_bloods_per_match || 0).toFixed(1)}</div>
                                        <div className="text-[10px] text-gray-500">FB/Map</div>
                                    </div>
                                </div>

                                <div className="mb-3">
                                    <div className="text-[10px] text-gray-500 uppercase mb-1">Agent Pool</div>
                                    <div className="flex flex-wrap gap-1">
                                        {(player.agent_pool || []).slice(0, 4).map(agent => (
                                            <div key={agent.agent} className="flex items-center gap-1.5 bg-gray-700/50 px-2 py-1 rounded border border-gray-600/50">
                                                {agent.metadata?.displayIcon && (
                                                    <img src={agent.metadata.displayIcon} alt={agent.agent} className="w-4 h-4 rounded-full object-cover" />
                                                )}
                                                <span className="text-[10px] text-gray-300">
                                                    {agent.agent} <span className="text-gray-500">({Math.round((agent.pick_rate || 0) * 100)}%)</span>
                                                </span>
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                {player.notable && (
                                    <div className="text-[11px] text-gray-400 italic leading-relaxed border-t border-gray-700/50 pt-2 mt-2 line-clamp-2" title={typeof player.notable === 'object' ? player.notable.summary : player.notable}>
                                        "{typeof player.notable === 'object' ? player.notable.summary : player.notable}"
                                    </div>
                                )}
                            </div>
                        );
                    })}
                </div>
            </section>

            {/* 4. Team Compositions */}
            <section>
                <SectionHeader title="Team Compositions" icon={Users} />
                <div className="grid md:grid-cols-3 gap-6">
                    {compositions?.most_played?.slice(0, 3).map((comp, i) => (
                        <div key={i} className="bg-gray-800/40 border border-gray-700/50 rounded-xl p-5 relative overflow-hidden flex flex-col justify-between h-full">
                            <div>
                                <div className="absolute top-0 right-0 px-3 py-1 bg-gray-700/50 text-xs font-mono text-white rounded-bl-lg border-l border-b border-gray-600">
                                    {((comp.pick_rate || 0) * 100).toFixed(0)}% Pick
                                </div>
                                <div className="text-valorant-red font-bold text-xl mb-3">#{i + 1}</div>
                                <div className="flex flex-wrap gap-2 mb-4">
                                    {comp.agent_details ? (
                                        comp.agent_details.map(agent => (
                                            <div key={agent.name} className="relative group/agent">
                                                {agent.displayIcon ? (
                                                    <img
                                                        src={agent.displayIcon}
                                                        alt={agent.name}
                                                        title={agent.name}
                                                        className="w-10 h-10 rounded-lg border border-gray-700 bg-gray-900 object-cover"
                                                    />
                                                ) : (
                                                    <span className="px-2 py-1 bg-gray-900 rounded border border-gray-700 text-sm">{agent.name}</span>
                                                )}
                                            </div>
                                        ))
                                    ) : (
                                        comp.comp.map(agent => (
                                            <span key={agent} className="px-2 py-1 bg-gray-900 rounded border border-gray-700 text-sm">{agent}</span>
                                        ))
                                    )}
                                </div>
                            </div>
                            <div className="text-xs text-gray-400 mt-2 pt-3 border-t border-gray-700/50">
                                <span className="text-gray-500 uppercase text-[10px] tracking-wider mr-2">Maps Played:</span>
                                {comp.maps ? comp.maps.map(m => (
                                    <span key={m} className="inline-block bg-gray-700/50 px-1.5 py-0.5 rounded text-gray-300 mr-1 mb-1 border border-gray-600/30">
                                        {m}
                                    </span>
                                )) : 'All Maps'}
                            </div>
                        </div>
                    ))}
                </div>
                {/* Map Specific Preferences Table - Only show if we have multiple maps to compare */}
                {Object.keys(compositions?.map_specific || {}).length > 1 && (
                    <div className="mt-6 bg-gray-800/40 border border-gray-700/50 rounded-xl p-6">
                        <h3 className="text-sm font-bold text-gray-400 uppercase mb-4">Map Specific Strategies</h3>
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            {Object.entries(compositions?.map_specific || {}).map(([map, data]) => (
                                <div key={map} className="bg-gray-900/50 p-3 rounded-lg border border-gray-800">
                                    <div className="text-valorant-red font-bold uppercase text-sm mb-2">{map}</div>
                                    <div className="flex flex-wrap gap-1">
                                        {data.comp.slice(0, 5).map(a => (
                                            <span key={a} className="text-[10px] text-gray-400">{a}</span>
                                        ))}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}
            </section>

            {/* 5. Counters & Recommendations */}
            <section className="grid lg:grid-cols-2 gap-8">
                <div className="bg-red-900/5 border border-red-500/20 rounded-2xl p-8 backdrop-blur-sm">
                    <div className="flex items-center gap-3 mb-6">
                        <AlertTriangle className="w-6 h-6 text-red-500" />
                        <h3 className="text-xl font-bold text-red-500 uppercase tracking-wide">Key Threats</h3>
                    </div>
                    <ul className="space-y-6">
                        {counters?.high_priority?.map((item, i) => (
                            <li key={i} className="flex gap-4 items-start group">
                                <div className="w-1.5 h-1.5 rounded-full bg-red-500 mt-2.5 group-hover:scale-150 transition-transform" />
                                <div>
                                    <div className="font-bold text-gray-200 text-lg">{item.suggestion}</div>
                                    <div className="text-sm text-gray-500 mt-1 leading-relaxed">{item.reasoning}</div>
                                </div>
                            </li>
                        ))}
                    </ul>
                </div>

                <div className="space-y-6">
                    {/* Strategic Recs */}
                    <div className="bg-blue-900/5 border border-blue-500/20 rounded-2xl p-8">
                        <div className="flex items-center gap-3 mb-6">
                            <Shield className="w-6 h-6 text-blue-400" />
                            <h3 className="text-xl font-bold text-blue-400 uppercase tracking-wide">Counter Protocols</h3>
                        </div>
                        <div className="grid grid-cols-2 gap-4">
                            <div className="p-4 bg-blue-500/10 rounded-xl border border-blue-500/20">
                                <div className="text-xs text-blue-300 uppercase mb-2 tracking-widest">Map Ban Priority</div>
                                <div className="font-bold text-xl text-white">{counters.map_strategy?.ban || 'None'}</div>
                                <div className="text-[10px] text-blue-400/60 mt-1">Remove their strongest map</div>
                            </div>
                            <div className="p-4 bg-green-500/10 rounded-xl border border-green-500/20">
                                <div className="text-xs text-green-300 uppercase mb-2 tracking-widest">Map Pick Priority</div>
                                <div className="font-bold text-xl text-white">{counters.map_strategy?.pick || 'Any'}</div>
                                <div className="text-[10px] text-green-400/60 mt-1">Force their weak map</div>
                            </div>
                        </div>

                        <div className="mt-6">
                            <div className="text-xs text-gray-500 uppercase mb-3">Counter-Pick Agents</div>
                            <div className="flex gap-2">
                                {counters.counter_picks?.map(pick => (
                                    <div key={pick.agent} className="px-3 py-1.5 bg-gray-800 rounded-lg border border-gray-700 text-sm flex items-center gap-2">
                                        <span className="text-white font-bold">{pick.agent}</span>
                                        <span className="text-[10px] text-gray-500">vs {pick.reason?.split(' ')[1] || 'Main'}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            </section>
        </div>
    );
};

export default ReportContent;
