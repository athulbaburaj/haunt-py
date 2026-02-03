import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import '../styles/HomeTactical.css';

const Home = () => {
    const [teamName, setTeamName] = useState('');
    const [depth, setDepth] = useState('standard');
    const navigate = useNavigate();

    const handleGenerate = () => {
        if (!teamName) return;

        // Map depth to matches count
        const matchesMap = {
            'quick': 5,
            'standard': 10,
            'deep': 20
        };

        const matches = matchesMap[depth] || 10;

        // Navigate to Report (Veto View by default)
        navigate(`/report/veto/${encodeURIComponent(teamName)}?matches=${matches}`);
    };

    return (
        <div className="home-container">
            {/* Subtle background */}
            <div className="bg-grid"></div>

            {/* Top bar */}
            <header className="top-bar">
                <div className="logo">
                    <span className="logo-icon">⚡</span>
                    <span className="logo-text">VALORANT SCOUT</span>
                </div>
                <div className="status">
                    <span className="status-dot"></span>
                    <span className="status-text">READY</span>
                </div>
            </header>

            {/* Main content - centered, single card */}
            <main className="main-content">
                <div className="content-card">
                    {/* Left side - Info */}
                    <div className="info-section">
                        <h1 className="title">
                            COMPETITIVE<br />
                            INTELLIGENCE
                        </h1>
                        <p className="subtitle">
                            AI-powered scouting reports for professional VALORANT teams.
                            Map veto strategy + match preparation in 30 seconds.
                        </p>

                        <div className="features">
                            <div className="feature">
                                <span className="feature-icon">⚡</span>
                                <span className="feature-text">Instant Analysis</span>
                            </div>
                            <div className="feature">
                                <span className="feature-icon">🗺️</span>
                                <span className="feature-text">Map-Specific Intel</span>
                            </div>
                            <div className="feature">
                                <span className="feature-icon">🎯</span>
                                <span className="feature-text">Actionable Insights</span>
                            </div>
                        </div>
                    </div>

                    {/* Right side - Input */}
                    <div className="input-section">
                        <div className="input-box">
                            <label className="label">OPPONENT TEAM</label>
                            <input
                                type="text"
                                className="input-field"
                                placeholder="e.g., Sentinels, Team Liquid"
                                value={teamName}
                                onChange={(e) => setTeamName(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleGenerate()}
                            />
                        </div>

                        <div className="input-box">
                            <label className="label">ANALYSIS DEPTH</label>
                            <div className="depth-options">
                                <button
                                    className={`depth-btn ${depth === 'quick' ? 'active' : ''}`}
                                    onClick={() => setDepth('quick')}
                                >
                                    <span className="depth-num">5</span>
                                    <span className="depth-label">Quick</span>
                                </button>
                                <button
                                    className={`depth-btn ${depth === 'standard' ? 'active' : ''}`}
                                    onClick={() => setDepth('standard')}
                                >
                                    <span className="depth-num">10</span>
                                    <span className="depth-label">Standard</span>
                                </button>
                                <button
                                    className={`depth-btn ${depth === 'deep' ? 'active' : ''}`}
                                    onClick={() => setDepth('deep')}
                                >
                                    <span className="depth-num">20</span>
                                    <span className="depth-label">Deep</span>
                                </button>
                            </div>
                        </div>

                        <button className="generate-btn" onClick={handleGenerate}>
                            GENERATE REPORT
                        </button>

                        <div className="quick-select">
                            <span className="quick-label">Quick:</span>
                            {['Sentinels', 'Team Liquid', 'FNATIC'].map(team => (
                                <button
                                    key={team}
                                    className="quick-btn"
                                    onClick={() => setTeamName(team)}
                                >
                                    {team}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>
            </main>

            {/* Bottom stats */}
            <footer className="bottom-bar">
                <div className="stat">
                    <span className="stat-value">10,000+</span>
                    <span className="stat-label">Matches</span>
                </div>
                <div className="stat">
                    <span className="stat-value">&lt;30s</span>
                    <span className="stat-label">Generation</span>
                </div>
                <div className="stat">
                    <span className="stat-value">11</span>
                    <span className="stat-label">Maps</span>
                </div>
            </footer>
        </div>
    );
};

export default Home;
