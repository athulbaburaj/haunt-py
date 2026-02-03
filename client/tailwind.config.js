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
                    DEFAULT: '#FF4655', // Valorant Red
                    hover: '#e63e4c',
                },
                secondary: {
                    DEFAULT: '#0F1923', // Valorant Dark Blue
                    lighter: '#1f2b36',
                },
                accent: {
                    DEFAULT: '#00C7B7', // Cyan
                    hover: '#00a89b',
                },
                background: '#0D1117', // Very Dark
                valorant: { // Keeping for backward compatibility
                    red: '#FF4655',
                    dark: '#0F1923',
                    darker: '#0D1117',
                    cyan: '#00C7B7',
                }
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],
                valorant: ['"Valorant"', 'sans-serif'],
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
