import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, ChevronUp } from 'lucide-react';

const SectionCard = ({
    title,
    icon: Icon,
    children,
    action,
    defaultOpen = true,
    className
}) => {
    const [isOpen, setIsOpen] = useState(defaultOpen);

    return (
        <div className={`rounded-xl border border-white/5 bg-secondary/30 backdrop-blur-sm overflow-hidden ${className}`}>

            {/* Header */}
            <div
                className="p-6 flex items-center justify-between cursor-pointer hover:bg-white/5 transition-colors"
                onClick={() => setIsOpen(!isOpen)}
            >
                <div className="flex items-center gap-4">
                    {Icon && (
                        <div className="p-2 bg-gray-800/50 rounded-lg text-gray-400">
                            <Icon className="w-5 h-5" />
                        </div>
                    )}
                    <h2 className="text-xl font-bold uppercase tracking-wide text-white">{title}</h2>
                </div>

                <div className="flex items-center gap-4">
                    {action && <div onClick={e => e.stopPropagation()}>{action}</div>}
                    <button className="text-gray-500 hover:text-white transition-colors">
                        {isOpen ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                    </button>
                </div>
            </div>

            {/* Content */}
            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3 }}
                    >
                        <div className="px-6 pb-6 border-t border-white/5 pt-6">
                            {children}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
};

export { SectionCard };
