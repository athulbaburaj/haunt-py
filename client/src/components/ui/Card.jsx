import React, { useState } from 'react';
import { twMerge } from 'tailwind-merge';
import { clsx } from 'clsx';
import { ChevronDown, ChevronUp } from 'lucide-react';

const Card = ({
    className,
    variant = 'default',
    title,
    icon: Icon,
    collapsible = false,
    defaultCollapsed = false,
    children,
    ...props
}) => {
    const [isCollapsed, setIsCollapsed] = useState(defaultCollapsed);

    const variants = {
        default: "bg-secondary/40 border border-gray-800 backdrop-blur-md",
        highlighted: "bg-secondary/60 border border-accent/30 shadow-[0_0_15px_rgba(0,199,183,0.1)]",
        danger: "bg-red-900/10 border border-primary/20 hover:border-primary/40 transition-colors"
    };

    const cardClass = twMerge(
        clsx(
            "rounded-xl overflow-hidden transition-all duration-300 relative",
            variants[variant],
            className
        )
    );

    return (
        <div className={cardClass} {...props}>
            {/* Corner Accents for Highlighted/Danger */}
            {(variant === 'highlighted' || variant === 'danger') && (
                <>
                    <div className={clsx("absolute top-0 left-0 w-2 h-2 border-t-2 border-l-2",
                        variant === 'highlighted' ? 'border-accent' : 'border-primary'
                    )} />
                    <div className={clsx("absolute top-0 right-0 w-2 h-2 border-t-2 border-r-2",
                        variant === 'highlighted' ? 'border-accent' : 'border-primary'
                    )} />
                </>
            )}

            {(title || Icon) && (
                <div
                    className={clsx(
                        "p-6 flex items-center justify-between",
                        collapsible ? "cursor-pointer hover:bg-white/5 transition-colors" : "",
                        (title && children && !isCollapsed) ? "border-b border-white/5" : ""
                    )}
                    onClick={() => collapsible && setIsCollapsed(!isCollapsed)}
                >
                    <div className="flex items-center gap-3">
                        {Icon && (
                            <div className={clsx("p-2 rounded-lg",
                                variant === 'danger' ? "bg-primary/10 text-primary" :
                                    variant === 'highlighted' ? "bg-accent/10 text-accent" :
                                        "bg-white/5 text-gray-400"
                            )}>
                                <Icon className="w-5 h-5" />
                            </div>
                        )}
                        {title && (
                            <h3 className={clsx("text-lg font-bold uppercase tracking-wide",
                                variant === 'danger' ? "text-primary" : "text-white"
                            )}>
                                {title}
                            </h3>
                        )}
                    </div>

                    {collapsible && (
                        <div className="text-gray-500">
                            {isCollapsed ? <ChevronDown size={20} /> : <ChevronUp size={20} />}
                        </div>
                    )}
                </div>
            )}

            <div className={clsx(
                "transition-all duration-300 ease-in-out",
                isCollapsed ? "max-h-0 opacity-0 overflow-hidden" : "max-h-[2000px] opacity-100"
            )}>
                <div className="p-6">
                    {children}
                </div>
            </div>
        </div>
    );
};

export { Card };
