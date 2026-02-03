import React from 'react';
import { AlertCircle, CheckCircle, Info, Zap, ShieldAlert, Target } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

const InfoBox = ({
    type = 'info', // 'info', 'success', 'warning', 'danger', 'exploit', 'ban', 'pick'
    title,
    children,
    className
}) => {

    const config = {
        info: {
            icon: Info,
            style: "border-l-blue-500 bg-blue-500/5 text-blue-200",
            iconColor: "text-blue-500"
        },
        success: {
            icon: CheckCircle,
            style: "border-l-emerald-500 bg-emerald-500/5 text-emerald-200",
            iconColor: "text-emerald-500"
        },
        warning: {
            icon: AlertCircle,
            style: "border-l-yellow-500 bg-yellow-500/5 text-yellow-200",
            iconColor: "text-yellow-500"
        },
        danger: {
            icon: ShieldAlert,
            style: "border-l-primary bg-primary/5 text-red-200",
            iconColor: "text-primary"
        },
        exploit: {
            icon: Zap,
            style: "border-l-cyan-400 bg-cyan-400/5 text-cyan-200",
            iconColor: "text-cyan-400"
        },
        ban: {
            icon: ShieldAlert,
            style: "border-l-primary bg-primary/10 text-gray-300",
            iconColor: "text-primary"
        },
        pick: {
            icon: Target,
            style: "border-l-emerald-500 bg-emerald-500/10 text-gray-300",
            iconColor: "text-emerald-500"
        }
    };

    const theme = config[type] || config.info;
    const Icon = theme.icon;

    return (
        <div className={twMerge(clsx("relative p-4 rounded-r-lg border-l-4 border-y border-r border-white/5", theme.style, className))}>
            <div className="flex gap-3 items-start">
                <div className={clsx("mt-0.5", theme.iconColor)}>
                    <Icon className="w-5 h-5" />
                </div>
                <div className="flex-1">
                    {title && (
                        <h4 className={clsx("font-bold uppercase text-xs tracking-wider mb-1", theme.iconColor)}>
                            {title}
                        </h4>
                    )}
                    <div className="text-sm leading-relaxed opacity-90">
                        {children}
                    </div>
                </div>
            </div>
        </div>
    );
};

export { InfoBox };
