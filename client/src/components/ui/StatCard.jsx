import React from 'react';
import { motion } from 'framer-motion';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

const StatCard = ({
    label,
    value,
    subtext,
    icon: Icon,
    type = 'neutral', // 'neutral', 'success', 'danger', 'warning'
    delay = 0,
    className
}) => {

    const styles = {
        neutral: {
            bg: 'from-gray-800/50 to-gray-900/50',
            border: 'border-white/5',
            text: 'text-white',
            iconBg: 'bg-gray-700/30',
            iconColor: 'text-gray-400'
        },
        success: {
            bg: 'from-emerald-900/20 to-emerald-950/20',
            border: 'border-emerald-500/20',
            text: 'text-emerald-400',
            iconBg: 'bg-emerald-500/10',
            iconColor: 'text-emerald-400'
        },
        danger: {
            bg: 'from-rose-900/20 to-rose-950/20',
            border: 'border-primary/20',
            text: 'text-primary',
            iconBg: 'bg-primary/10',
            iconColor: 'text-primary'
        },
        warning: {
            bg: 'from-yellow-900/20 to-yellow-950/20',
            border: 'border-yellow-500/20',
            text: 'text-yellow-400',
            iconBg: 'bg-yellow-500/10',
            iconColor: 'text-yellow-400'
        }
    };

    const style = styles[type] || styles.neutral;

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay }}
            className={twMerge(
                clsx(
                    "tactical-card p-5 transition-all duration-300 hover:scale-[1.02]",
                    className
                )
            )}
        >
            <div className="flex justify-between items-start mb-3">
                <div className="text-xs font-bold uppercase tracking-widest text-gray-400">{label}</div>
                {Icon && (
                    <div className={clsx("p-1.5 rounded-lg bg-white/5")}>
                        <Icon className={clsx("w-4 h-4 text-white")} />
                    </div>
                )}
            </div>

            <div className="tactical-number text-4xl mb-2">
                {value}
            </div>

            {/* Tactical Bar */}
            <div className="h-1 bg-white/10 w-full mb-3 overflow-hidden">
                <div className="h-full bg-gradient-to-r from-tactical-red to-tactical-cyan w-full animate-pulse" style={{ width: '100%' }} />
            </div>

            {subtext && (
                <div className="text-[10px] font-mono text-gray-500 uppercase tracking-wider">
                    {subtext}
                </div>
            )}
        </motion.div>
    );
};

export { StatCard };
