import React from 'react';
import { twMerge } from 'tailwind-merge';
import { clsx } from 'clsx';
import { Loader2 } from 'lucide-react';

const Button = React.forwardRef(({
    className,
    variant = 'primary',
    size = 'md',
    isLoading = false,
    disabled,
    children,
    ...props
}, ref) => {

    const baseStyles = "tactical-button inline-flex items-center justify-center transition-all duration-200 focus:outline-none disabled:opacity-50 disabled:pointer-events-none group";

    const variants = {
        primary: "tactical-button-primary",
        secondary: "tactical-button-secondary",
        ghost: "bg-transparent text-gray-400 hover:text-white hover:bg-white/5",
        danger: "bg-transparent border border-tactical-red text-tactical-red hover:bg-tactical-red hover:text-white"
    };

    const sizes = {
        xs: "h-6 px-2 text-[10px]",
        sm: "h-8 px-4 text-xs",
        md: "h-10 px-6 text-sm",
        lg: "h-12 px-8 text-base",
        icon: "h-10 w-10 p-2"
    };

    const compClass = twMerge(
        clsx(
            baseStyles,
            variants[variant],
            sizes[size],
            className
        )
    );

    return (
        <button
            ref={ref}
            className={compClass}
            disabled={disabled || isLoading}
            {...props}
        >


            {isLoading ? (
                <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    <span>LOADING...</span>
                </>
            ) : (
                children
            )}
        </button>
    );
});

Button.displayName = "Button";

export { Button };
