/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    darkMode: 'class',
    theme: {
        extend: {
            colors: {
                primary: {
                    DEFAULT: '#00F0FF', // Nightmare Teal
                    hover: '#00C2CC',
                },
                secondary: {
                    DEFAULT: '#1A1F2E', // Haunt Charcoal
                    lighter: '#252B3D',
                },
                accent: {
                    DEFAULT: '#4F46E5', // Fear Purple
                    hover: '#3D36B5',
                },
                background: '#0F1219', // Deep Black
                haunt: {
                    black: '#0F1219',
                    charcoal: '#1A1F2E',
                    teal: '#00F0FF',
                    purple: '#4F46E5',
                    gold: '#F59E0B',
                    gray: '#9CA3AF'
                },
                // Legacy compat (mapped to new palette to prevent crashes)
                valorant: {
                    red: '#4F46E5', // Remapped to Purple
                    dark: '#1A1F2E',
                    darker: '#0F1219',
                    cyan: '#00F0FF',
                }
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],
                mono: ['"JetBrains Mono"', 'monospace'],
                header: ['Oswald', 'sans-serif'],
            },
            animation: {
                'pulse-glow': 'pulse-glow 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
                'float': 'float 6s ease-in-out infinite',
                'fade-in': 'fadeIn 0.5s ease-out forwards',
                'slide-up': 'slideUp 0.5s ease-out forwards',
                'spin-slow': 'spin 3s linear infinite',
            },
            keyframes: {
                'pulse-glow': {
                    '0%, 100%': { opacity: 1, filter: 'brightness(1)', boxShadow: '0 0 10px rgba(255, 70, 85, 0.5)' },
                    '50%': { opacity: 0.8, filter: 'brightness(1.2)', boxShadow: '0 0 20px rgba(255, 70, 85, 0.8)' },
                },
                'float': {
                    '0%, 100%': { transform: 'translateY(0)' },
                    '50%': { transform: 'translateY(-10px)' },
                },
                fadeIn: {
                    '0%': { opacity: '0' },
                    '100%': { opacity: '1' },
                },
                slideUp: {
                    '0%': { transform: 'translateY(10px)', opacity: '0' },
                    '100%': { transform: 'translateY(0)', opacity: '1' },
                },
            }
        },
    },
    plugins: [],
}
