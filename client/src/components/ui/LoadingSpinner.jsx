import React from 'react';
import { twMerge } from 'tailwind-merge';
import { clsx } from 'clsx';

const LoadingSpinner = ({
    size = 'md',
    text,
    className
}) => {

    const sizes = {
        sm: "w-6 h-6",
        md: "w-10 h-10",
        lg: "w-16 h-16"
    };

    return (
        <div className={twMerge(clsx("flex flex-col items-center justify-center gap-3", className))}>
            <div className={clsx("relative", sizes[size])}>
                {/* Outer Ring */}
                <div className="absolute inset-0 rounded-full border-2 border-primary/30" />

                {/* Spinning Segment */}
                <div className="absolute inset-0 rounded-full border-t-2 border-primary animate-spin" />

                {/* Inner Pulse */}
                <div className="absolute inset-[25%] bg-primary rounded-full animate-pulse opacity-50" />
            </div>

            {text && (
                <div className="text-primary font-bold tracking-widest uppercase text-xs animate-pulse">
                    {text}
                </div>
            )}
        </div>
    );
};

export { LoadingSpinner };
