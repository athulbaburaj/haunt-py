import React from 'react';
import { twMerge } from 'tailwind-merge';
import { clsx } from 'clsx';

const Input = React.forwardRef(({
    className,
    value,
    onChange,
    placeholder,
    type = "text",
    icon: Icon,
    rightIcon: RightIcon,
    error,
    disabled,
    ...props
}, ref) => {

    return (
        <div className="w-full space-y-1">
            <div className="relative group">
                {/* Focus Glow Effect */}
                <div className={clsx(
                    "absolute -inset-0.5 bg-gradient-to-r from-primary to-accent opacity-0 transition duration-300 rounded-lg blur",
                    disabled ? "hidden" : "group-focus-within:opacity-30"
                )} />

                <div className="relative flex items-center bg-secondary-lighter border border-gray-700 rounded-md transition-colors duration-200 group-focus-within:border-white/50 group-focus-within:bg-secondary">

                    {Icon && (
                        <div className="pl-3 text-gray-500 group-focus-within:text-white transition-colors">
                            <Icon size={18} />
                        </div>
                    )}

                    <input
                        ref={ref}
                        type={type}
                        value={value}
                        onChange={onChange}
                        placeholder={placeholder}
                        disabled={disabled}
                        className={twMerge(
                            clsx(
                                "w-full bg-transparent text-white placeholder-gray-500 text-sm px-3 py-3 outline-none disabled:opacity-50 disabled:cursor-not-allowed",
                                Icon ? "pl-2" : "",
                                RightIcon ? "pr-2" : "",
                                className
                            )
                        )}
                        {...props}
                    />

                    {RightIcon && (
                        <div className="pr-3 text-gray-500">
                            <RightIcon size={18} />
                        </div>
                    )}
                </div>
            </div>

            {error && (
                <div className="text-primary text-xs flex items-center gap-1 animate-slide-up">
                    <span className="inline-block w-1 h-1 bg-primary rounded-full" />
                    {error}
                </div>
            )}
        </div>
    );
});

Input.displayName = "Input";

export { Input };
