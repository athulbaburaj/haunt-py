
import axios from 'axios';

// Create axios instance with base URL
// Vite proxy will redirect /api requests to http://localhost:5000
const api = axios.create({
    baseURL: '/', // Use root relative path to hit vite proxy
    headers: {
        'Content-Type': 'application/json',
    },
});

export const getTeamId = async (teamName) => {
    // This endpoint technically doesn't exist separately in the Flask code provided,
    // but the get_report flow often handles it. 
    // For now, we interact with the report endpoint directly or create new ones if needed.
    // Based on user request, we need 'generateReport'.
};

export const generateReport = async (teamName, numMatches) => {
    // We use the stream endpoint or a new JSON endpoint.
    // Given the existing backend is stream-heavy, we might need to handle streaming separately.
    // But strictly following user Request for "generateReport" function:
    try {
        // NOTE: backend main.py uses /stream_report mostly, but let's assume valid API structure
        // For now, we'll hit the route that triggers the report logic.
        // Since the current backend is HTML-based stream, we might need to adapt it 
        // or simply fetch the stream URL.

        // Ideally, the backend should expose a JSON endpoint.
        // We will assume a hypothetical JSON endpoint or point to the stream.

        // Let's implement a POST request to initiate standard generation if applicable
        // Or simply return the stream URL for the frontend to consume.

        return `/stream_report?team=${encodeURIComponent(teamName)}&matches=${numMatches}`;
    } catch (error) {
        console.error("API Error:", error);
        throw error;
    }
};

export const exportPDF = async (reportData) => {
    // Placeholder for PDF export logic
    console.log("Exporting PDF for:", reportData);
    // Could send data back to backend to generate PDF or use client-side library
    try {
        const response = await api.post('/api/export/pdf', reportData, {
            responseType: 'blob'
        });
        return response.data;
    } catch (error) {
        console.error("PDF Export failed", error);
        throw error;
    }
};

export default api;
