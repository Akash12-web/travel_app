import React, { useState } from 'react';
import BudgetChart from './components/BudgetChart';
import InteractiveMap from './components/InteractiveMap';

export default function App() {
  // Navigation tabs
  const [activeInputTab, setActiveInputTab] = useState('conversational'); // 'conversational' | 'structured'
  const [loading, setLoading] = useState(false);
  const [loadingStatus, setLoadingStatus] = useState('');
  const [error, setError] = useState(null);
  const [plan, setPlan] = useState(null);

  // Day timeline selection
  const [activeDayIdx, setActiveDayIdx] = useState(0);

  // Conversational Form State
  const [query, setQuery] = useState(
    "Napa Valley for 3 days with 2 travelers, budget 200000. Travel preferences include wine tasting, vineyard tours, and fine dining. Hotel preferences include luxury vineyard resorts. Food preferences: gourmet restaurants."
  );

  // Structured Form State
  const [structuredData, setStructuredData] = useState({
    source_location: 'San Francisco',
    destination: 'Napa Valley',
    number_of_days: 3,
    number_of_travelers: 2,
    budget: 200000.0,
    travel_preferences: 'wine tasting, vineyard tours, fine dining',
    travel_mode_preferences: 'car',
    hotel_preferences: 'luxury vineyard resorts, winery hotels',
    food_preferences: 'gourmet restaurants, wine-pairing'
  });

  const backendUrl = (
    import.meta.env.VITE_API_BASE_URL ||
    (import.meta.env.DEV ? 'http://localhost:8000' : '')
  ).replace(/\/$/, '');

  const handleStructuredChange = (e) => {
    const { name, value } = e.target;
    setStructuredData(prev => ({
      ...prev,
      [name]: name === 'number_of_days' || name === 'number_of_travelers' 
        ? parseInt(value) || 0 
        : name === 'budget' 
        ? parseFloat(value) || 0.0 
        : value
    }));
  };

  const executePlanGeneration = async (endpoint, payload) => {
    setLoading(true);
    setError(null);
    setPlan(null);
    setActiveDayIdx(0);
    
    // Simulating workflow step logs for high-fidelity experience
    const steps = [
      "Analyzing request parameters...",
      "Resolving geolocations & destination coords...",
      "Fetching local attraction sights & premium stays...",
      "Applying daily clustering & routing algorithms...",
      "Calculating stay shifts & hotel matches...",
      "Synthesizing budget split allocations...",
      "Generating narrative day descriptions..."
    ];

    let stepIdx = 0;
    setLoadingStatus(steps[0]);
    const statusInterval = setInterval(() => {
      if (stepIdx < steps.length - 1) {
        stepIdx++;
        setLoadingStatus(steps[stepIdx]);
      }
    }, 900);

    try {
      const response = await fetch(`${backendUrl}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      clearInterval(statusInterval);

      if (!response.ok) {
        const errJson = await response.json();
        throw new Error(errJson.detail || 'Failed to generate itinerary. Check backend logs.');
      }

      const data = await response.json();
      setPlan(data);
    } catch (err) {
      clearInterval(statusInterval);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleConversationalSubmit = (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    executePlanGeneration('/api/v1/plan/text', { query: query.trim() });
  };

  const handleStructuredSubmit = (e) => {
    e.preventDefault();
    
    // Parse comma-separated inputs to arrays
    const payload = {
      source_location: structuredData.source_location.trim(),
      destination: structuredData.destination.trim(),
      number_of_days: structuredData.number_of_days,
      number_of_travelers: structuredData.number_of_travelers,
      budget: structuredData.budget,
      travel_preferences: structuredData.travel_preferences.split(',').map(s => s.trim()).filter(Boolean),
      travel_mode_preferences: structuredData.travel_mode_preferences.split(',').map(s => s.trim()).filter(Boolean),
      hotel_preferences: structuredData.hotel_preferences.split(',').map(s => s.trim()).filter(Boolean),
      food_preferences: structuredData.food_preferences.split(',').map(s => s.trim()).filter(Boolean),
    };

    executePlanGeneration('/api/v1/plan', payload);
  };

  // Helper to fetch dynamic image category cover
  const getDestinationCoverImage = (destination = '') => {
    const dest = destination.toLowerCase();
    if (dest.includes('napa') || dest.includes('sonoma') || dest.includes('tuscany')) {
      return "https://images.unsplash.com/photo-1504279577054-ac31640b53f1?w=1200&q=80"; // Vineyard
    }
    if (dest.includes('corbett') || dest.includes('safari') || dest.includes('national park')) {
      return "https://images.unsplash.com/photo-1615959189197-484c0fc2665a?w=1200&q=80"; // Tiger / Jungle
    }
    if (dest.includes('leh') || dest.includes('ladakh') || dest.includes('mountain') || dest.includes('himalayas')) {
      return "https://images.unsplash.com/photo-1605649487212-47bdab064df7?w=1200&q=80"; // Ladakh Mountains
    }
    if (dest.includes('andaman') || dest.includes('havelock') || dest.includes('goa') || dest.includes('island')) {
      return "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1200&q=80"; // Beach / Ocean
    }
    if (dest.includes('orlando') || dest.includes('disney') || dest.includes('sentosa') || dest.includes('park')) {
      return "https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=1200&q=80"; // Theme park / scenic
    }
    if (dest.includes('shirdi') || dest.includes('tirupati') || dest.includes('temple')) {
      return "https://images.unsplash.com/photo-1600100397608-f010e42ec164?w=1200&q=80"; // Temple glow
    }
    return "https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?w=1200&q=80"; // Adventure highway
  };

  const getParadigmBadge = (destination = '') => {
    const dest = destination.toLowerCase();
    if (dest.includes('napa') || dest.includes('sonoma') || dest.includes('tuscany') || dest.includes('nashik')) {
      return { text: "🍷 Wine Region & Culinary Hub", class: "badge-pink" };
    }
    if (dest.includes('corbett') || dest.includes('safari')) {
      return { text: "🐅 Wildlife Safari Reserve", class: "badge-orange" };
    }
    if (dest.includes('leh') || dest.includes('ladakh') || dest.includes('mountain')) {
      return { text: "🏔️ High-Altitude Sanctuary", class: "badge-cyan" };
    }
    if (dest.includes('andaman') || dest.includes('havelock') || dest.includes('island')) {
      return { text: "🏝️ Island & Ferry Coastal", class: "badge-cyan" };
    }
    if (dest.includes('orlando') || dest.includes('disney') || dest.includes('universal')) {
      return { text: "🎡 Premium Theme Park Hub", class: "badge-violet" };
    }
    if (dest.includes('shirdi') || dest.includes('tirupati') || dest.includes('temple')) {
      return { text: "🙏 Devotional Pilgrimage Route", class: "badge-orange" };
    }
    return null;
  };

  const getVisitDurationIcon = (duration = '') => {
    const d = duration.toLowerCase();
    if (d.includes('wine') || d.includes('tasting')) return '🍷';
    if (d.includes('safari') || d.includes('forest') || d.includes('half-day')) return '🐅';
    if (d.includes('theme') || d.includes('full-day') || d.includes('8 hours')) return '🎡';
    if (d.includes('temple') || d.includes('worship')) return '🙏';
    return '⏱️';
  };

  return (
    <div style={{ maxWidth: '1280px', margin: '0 auto', padding: '40px 24px', minHeight: '100vh', display: 'flex', flexDirection: 'column', gap: '30px' }}>
      
      {/* Brand Header */}
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '36px', background: 'linear-gradient(90deg, #fff 0%, var(--text-secondary) 100%)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', display: 'inline-block' }}>
            JatayuvAI Planner
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginTop: '4px' }}>
            Deterministic AI Engine for Personalized Multi-Day Sojourns
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <span className="badge badge-cyan">v1.0.0 Stable</span>
          <span className="badge badge-violet">Gemini 1.5 Active</span>
        </div>
      </header>

      {/* Main Grid: Control Panel vs Itinerary Result */}
      <main style={{ display: 'grid', gridTemplateColumns: plan ? '380px 1fr' : '1fr', gap: '30px', transition: 'grid-template-columns 0.4s ease' }}>
        
        {/* Left Column: Form Controls (Grows to full-width if no plan is generated) */}
        <section className="glass-card" style={{ height: 'fit-content', alignSelf: 'start' }}>
          
          {/* Tab Selection */}
          <div style={{ display: 'flex', background: 'rgba(0,0,0,0.2)', padding: '4px', borderRadius: '8px', marginBottom: '24px', border: '1px solid var(--glass-border)' }}>
            <button
              onClick={() => setActiveInputTab('conversational')}
              style={{
                flex: 1,
                padding: '8px',
                border: 'none',
                borderRadius: '6px',
                background: activeInputTab === 'conversational' ? 'rgba(255,255,255,0.08)' : 'transparent',
                color: activeInputTab === 'conversational' ? '#fff' : 'var(--text-secondary)',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'var(--transition-fast)'
              }}
            >
              💬 Conversational
            </button>
            <button
              onClick={() => setActiveInputTab('structured')}
              style={{
                flex: 1,
                padding: '8px',
                border: 'none',
                borderRadius: '6px',
                background: activeInputTab === 'structured' ? 'rgba(255,255,255,0.08)' : 'transparent',
                color: activeInputTab === 'structured' ? '#fff' : 'var(--text-secondary)',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'var(--transition-fast)'
              }}
            >
              ⚙️ Structured Form
            </button>
          </div>

          {/* Conversational Layout Form */}
          {activeInputTab === 'conversational' && (
            <form onSubmit={handleConversationalSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                  Write Your Dream Vacation Details
                </label>
                <textarea
                  className="glass-input"
                  rows="6"
                  style={{ resize: 'none', lineHeight: '1.5' }}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="E.g. Shirdi for 2 days from Mumbai, budget 15000, 3 travelers, vegetarian food..."
                />
              </div>
              <button type="submit" className="btn-primary" disabled={loading}>
                {loading ? 'Orchestrating Workflow...' : 'Generate AI Itinerary'}
              </button>
            </form>
          )}

          {/* Structured Layout Form */}
          {activeInputTab === 'structured' && (
            <form onSubmit={handleStructuredSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Source</label>
                  <input type="text" name="source_location" className="glass-input" value={structuredData.source_location} onChange={handleStructuredChange} required />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Destination</label>
                  <input type="text" name="destination" className="glass-input" value={structuredData.destination} onChange={handleStructuredChange} required />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1.2fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Days</label>
                  <input type="number" name="number_of_days" min="1" max="15" className="glass-input" value={structuredData.number_of_days} onChange={handleStructuredChange} required />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Travelers</label>
                  <input type="number" name="number_of_travelers" min="1" className="glass-input" value={structuredData.number_of_travelers} onChange={handleStructuredChange} required />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Budget (INR)</label>
                  <input type="number" name="budget" min="1" className="glass-input" value={structuredData.budget} onChange={handleStructuredChange} required />
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Travel Preferences</label>
                <input type="text" name="travel_preferences" className="glass-input" value={structuredData.travel_preferences} onChange={handleStructuredChange} placeholder="comma separated" />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Hotel Preferences</label>
                <input type="text" name="hotel_preferences" className="glass-input" value={structuredData.hotel_preferences} onChange={handleStructuredChange} placeholder="comma separated" />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Food Preferences</label>
                <input type="text" name="food_preferences" className="glass-input" value={structuredData.food_preferences} onChange={handleStructuredChange} placeholder="comma separated" />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '4px', textTransform: 'uppercase' }}>Transit Modes</label>
                <input type="text" name="travel_mode_preferences" className="glass-input" value={structuredData.travel_mode_preferences} onChange={handleStructuredChange} placeholder="comma separated" />
              </div>

              <button type="submit" className="btn-primary" style={{ marginTop: '8px' }} disabled={loading}>
                {loading ? 'Orchestrating Workflow...' : 'Generate AI Itinerary'}
              </button>
            </form>
          )}

        </section>

        {/* Right Column: Dashboards, Timelines & Skeletons */}
        <section style={{ display: 'flex', flexDirection: 'column', gap: '30px' }}>
          
          {/* SKELETON / LOADING LOOPER */}
          {loading && (
            <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '350px', gap: '20px' }}>
              <div style={{
                width: '60px',
                height: '60px',
                borderRadius: '50%',
                border: '3px solid rgba(6, 182, 212, 0.15)',
                borderTopColor: 'var(--primary-cyan)',
                animation: 'spin 1s linear infinite'
              }} />
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px' }}>
                <h3 style={{ fontSize: '18px', color: '#fff' }}>Computing Optimal Itinerary</h3>
                <p style={{ color: 'var(--primary-cyan)', fontSize: '14px', fontWeight: 500, fontFamily: 'monospace' }}>
                  {loadingStatus}
                </p>
              </div>
              <div style={{ width: '80%', maxWidth: '300px', height: '6px', background: 'rgba(255,255,255,0.05)', borderRadius: '3px', overflow: 'hidden' }}>
                <div className="skeleton" style={{ width: '100%', height: '100%' }} />
              </div>
              <style dangerouslySetInnerHTML={{__html: `@keyframes spin { to { transform: rotate(360deg); } }`}} />
            </div>
          )}

          {/* ERROR RENDER */}
          {error && (
            <div className="glass-card" style={{ borderColor: 'rgba(239, 68, 68, 0.3)', background: 'rgba(239, 68, 68, 0.05)', display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
              <span style={{ fontSize: '24px' }}>⚠️</span>
              <div>
                <h3 style={{ color: 'var(--danger)', fontSize: '16px', fontWeight: 700 }}>Execution Node Error</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', marginTop: '6px', lineHeight: '1.5' }}>
                  {error}
                </p>
                <div style={{ marginTop: '12px', fontSize: '12px', color: 'var(--text-muted)' }}>
                  Tip: Verify that the FastAPI backend server is active at `http://localhost:8000`.
                </div>
              </div>
            </div>
          )}

          {/* INTRO PLACEHOLDER */}
          {!plan && !loading && !error && (
            <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '350px', textAlign: 'center', gap: '16px' }}>
              <span style={{ fontSize: '48px', opacity: 0.8 }}>✈️</span>
              <h2 style={{ fontSize: '20px', fontWeight: 600 }}>No Itinerary Generated Yet</h2>
              <p style={{ color: 'var(--text-secondary)', maxWidth: '400px', fontSize: '14px', lineHeight: '1.5' }}>
                Select a planning mode, input your travel details (destination, days, budget, preferences), and initiate the AI planning workflow.
              </p>
            </div>
          )}

          {/* SUCCESS RESPONSE RENDERS */}
          {plan && !loading && !error && (
            <>
              {/* Dynamic Header Banner */}
              <div className="glass-card" style={{
                padding: '0',
                height: '240px',
                backgroundImage: `linear-gradient(180deg, rgba(11,15,25,0.1) 0%, rgba(11,15,25,0.9) 100%), url(${getDestinationCoverImage(plan.trip_summary.destination)})`,
                backgroundSize: 'cover',
                backgroundPosition: 'center',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'flex-end',
                padding: '24px'
              }}>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    {getParadigmBadge(plan.trip_summary.destination) && (
                      <span className={`badge ${getParadigmBadge(plan.trip_summary.destination).class}`}>
                        {getParadigmBadge(plan.trip_summary.destination).text}
                      </span>
                    )}
                  </div>
                  <h2 style={{ fontSize: '32px', color: '#fff', textShadow: '0 2px 8px rgba(0,0,0,0.8)' }}>
                    Sojourn to {plan.trip_summary.destination}
                  </h2>
                  <div style={{ display: 'flex', gap: '20px', flexWrap: 'wrap', marginTop: '4px', textShadow: '0 1px 4px rgba(0,0,0,0.8)' }}>
                    <span style={{ fontSize: '13px', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      🗓️ <strong>{plan.trip_summary.days} Days</strong>
                    </span>
                    <span style={{ fontSize: '13px', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      👥 <strong>{plan.trip_summary.travelers} Travelers</strong>
                    </span>
                    <span style={{ fontSize: '13px', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      💰 Budget Cap: <strong>{new Intl.NumberFormat('en-IN', { style: 'currency', currency: plan.trip_summary.currency }).format(plan.trip_summary.total_budget)}</strong>
                    </span>
                  </div>
                </div>
              </div>

              {/* Transit Recommendations Card */}
              <div className="glass-card">
                <h3 style={{ fontSize: '16px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                  🚅 Transit Recommendations
                </h3>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', flexWrap: 'wrap' }}>
                  
                  {/* Outbound */}
                  <div style={{ background: 'rgba(0,0,0,0.2)', padding: '16px', borderRadius: '10px', border: '1px solid var(--glass-border)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                      <span style={{ fontSize: '11px', color: 'var(--primary-cyan)', fontWeight: 700, textTransform: 'uppercase' }}>Outbound Travel</span>
                      {plan.outbound_transport?.[0] && (
                        <span className="badge badge-cyan" style={{ fontSize: '10px' }}>
                          {plan.outbound_transport[0].mode}
                        </span>
                      )}
                    </div>
                    {plan.outbound_transport?.[0] ? (
                      <>
                        <h4 style={{ fontSize: '15px', color: '#fff' }}>{plan.outbound_transport[0].carrier}</h4>
                        <div style={{ display: 'flex', justifyContent: 'space-between', margin: '8px 0', fontSize: '13px', color: 'var(--text-secondary)' }}>
                          <span>⏱️ {plan.outbound_transport[0].duration}</span>
                          <span>💳 {plan.outbound_transport[0].estimated_fare} INR</span>
                        </div>
                        <p style={{ fontSize: '12px', color: 'var(--text-muted)', lineHeight: '1.4', marginTop: '6px' }}>
                          {plan.outbound_transport[0].reason}
                        </p>
                      </>
                    ) : (
                      <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Self-drive or local transit setup.</span>
                    )}
                  </div>

                  {/* Return */}
                  <div style={{ background: 'rgba(0,0,0,0.2)', padding: '16px', borderRadius: '10px', border: '1px solid var(--glass-border)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                      <span style={{ fontSize: '11px', color: 'var(--primary-violet)', fontWeight: 700, textTransform: 'uppercase' }}>Return Journey</span>
                      {plan.return_transport?.[0] && (
                        <span className="badge badge-violet" style={{ fontSize: '10px' }}>
                          {plan.return_transport[0].mode}
                        </span>
                      )}
                    </div>
                    {plan.return_transport?.[0] ? (
                      <>
                        <h4 style={{ fontSize: '15px', color: '#fff' }}>{plan.return_transport[0].carrier}</h4>
                        <div style={{ display: 'flex', justifyContent: 'space-between', margin: '8px 0', fontSize: '13px', color: 'var(--text-secondary)' }}>
                          <span>⏱️ {plan.return_transport[0].duration}</span>
                          <span>💳 {plan.return_transport[0].estimated_fare} INR</span>
                        </div>
                        <p style={{ fontSize: '12px', color: 'var(--text-muted)', lineHeight: '1.4', marginTop: '6px' }}>
                          {plan.return_transport[0].reason}
                        </p>
                      </>
                    ) : (
                      <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Self-drive or local return setup.</span>
                    )}
                  </div>

                </div>
              </div>

              {/* Main Dashboard Panels */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 400px', gap: '30px' }}>
                
                {/* Left side: Timeline itinerary */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '30px' }}>
                  
                  <div className="glass-card">
                    {/* Day Selection Tabs */}
                    <div style={{ display: 'flex', gap: '8px', overflowX: 'auto', paddingBottom: '12px', borderBottom: '1px solid var(--glass-border)' }}>
                      {plan.daily_itinerary.map((day, idx) => (
                        <button
                          key={day.day}
                          onClick={() => setActiveDayIdx(idx)}
                          style={{
                            padding: '10px 16px',
                            border: 'none',
                            borderRadius: '8px',
                            background: activeDayIdx === idx 
                              ? 'linear-gradient(135deg, var(--primary-cyan) 0%, var(--primary-violet) 100%)' 
                              : 'rgba(255,255,255,0.05)',
                            color: activeDayIdx === idx ? '#fff' : 'var(--text-secondary)',
                            fontWeight: 600,
                            cursor: 'pointer',
                            transition: 'var(--transition-fast)',
                            whiteSpace: 'nowrap'
                          }}
                        >
                          Day {day.day}
                        </button>
                      ))}
                    </div>

                    {/* Timeline itinerary detail */}
                    {plan.daily_itinerary[activeDayIdx] && (
                      <div style={{ marginTop: '24px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px', marginBottom: '24px' }}>
                          <div>
                            <h3 style={{ fontSize: '20px', color: '#fff' }}>
                              {plan.daily_itinerary[activeDayIdx].title}
                            </h3>
                            <span style={{ fontSize: '13px', color: 'var(--primary-cyan)', fontWeight: 500, display: 'inline-block', marginTop: '4px' }}>
                              🏨 Stay Zone: {plan.daily_itinerary[activeDayIdx].stay_zone}
                            </span>
                          </div>
                        </div>

                        {/* Sequenced Route Timeline */}
                        <div style={{ display: 'flex', flexDirection: 'column', position: 'relative', paddingLeft: '24px' }}>
                          
                          {/* Timeline vertical rail line */}
                          <div style={{
                            position: 'absolute',
                            left: '6px',
                            top: '12px',
                            bottom: '12px',
                            width: '2px',
                            background: 'linear-gradient(180deg, var(--primary-cyan) 0%, var(--primary-violet) 100%)',
                            opacity: 0.3
                          }} />

                          {plan.daily_itinerary[activeDayIdx].route.map((item, idx) => (
                            <div key={item.sequence} style={{ position: 'relative', paddingBottom: '30px' }}>
                              
                              {/* Timeline indicator node */}
                              <div style={{
                                position: 'absolute',
                                left: '-23px',
                                top: '4px',
                                width: '12px',
                                height: '12px',
                                borderRadius: '50%',
                                backgroundColor: 'var(--bg-deep)',
                                border: '3px solid var(--primary-cyan)',
                                boxShadow: '0 0 8px var(--primary-cyan)',
                                zIndex: 1
                              }} />

                              {/* Attraction info details */}
                              <div style={{ background: 'rgba(255,255,255,0.02)', padding: '16px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.04)' }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '8px' }}>
                                  <h4 style={{ fontSize: '16px', fontWeight: 700, color: '#fff' }}>
                                    {item.sequence}. {item.place_name}
                                  </h4>
                                  <span className="badge badge-cyan" style={{ fontSize: '11px' }}>
                                    {getVisitDurationIcon(item.visit_duration)} {item.visit_duration}
                                  </span>
                                </div>

                                <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '8px', lineHeight: '1.5' }}>
                                  {item.description}
                                </p>

                                <div style={{ display: 'flex', gap: '20px', flexWrap: 'wrap', marginTop: '12px', fontSize: '12px', color: 'var(--text-muted)' }}>
                                  {item.opening_hours && (
                                    <span>🕒 {item.opening_hours}</span>
                                  )}
                                  {item.estimated_cost > 0 ? (
                                    <span style={{ color: 'var(--accent-orange)', fontWeight: 500 }}>
                                      💰 Entry Fee: {item.estimated_cost} INR
                                    </span>
                                  ) : (
                                    <span>💰 Entry Free</span>
                                  )}
                                </div>

                                {/* Transit between attractions indicator */}
                                {item.transit_to_next && (
                                  <div style={{
                                    marginTop: '16px',
                                    padding: '8px 12px',
                                    background: 'rgba(0,0,0,0.15)',
                                    borderRadius: '6px',
                                    fontSize: '12px',
                                    color: 'var(--primary-violet)',
                                    fontWeight: 500,
                                    border: '1px dashed rgba(139, 92, 246, 0.2)',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '8px'
                                  }}>
                                    🚗 {item.transit_to_next}
                                  </div>
                                )}
                              </div>

                            </div>
                          ))}

                        </div>

                        {/* Local Culinary Recommendations for the Active Day */}
                        {plan.daily_itinerary[activeDayIdx].food_recommendations?.length > 0 && (
                          <div style={{ marginTop: '10px', borderTop: '1px solid var(--glass-border)', paddingTop: '24px' }}>
                            <h4 style={{ fontSize: '15px', color: '#fff', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                              🍽️ Daily Gastronomy Sights
                            </h4>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                              {plan.daily_itinerary[activeDayIdx].food_recommendations.map((food, fIdx) => (
                                <div key={fIdx} style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '16px', background: 'rgba(0,0,0,0.15)', padding: '14px', borderRadius: '8px', border: '1px solid var(--glass-border)' }}>
                                  <div>
                                    <h5 style={{ fontSize: '14px', color: '#fff' }}>{food.spot_name}</h5>
                                    <p style={{ fontSize: '11px', color: 'var(--accent-pink)', fontWeight: 600, marginTop: '2px' }}>
                                      Famous Dish: {food.dish}
                                    </p>
                                    <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '6px', lineHeight: '1.4' }}>
                                      {food.description}
                                    </p>
                                    {food.address && (
                                      <span style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)', marginTop: '8px' }}>
                                        📍 {food.address}
                                      </span>
                                    )}
                                  </div>
                                  <div style={{ textAlign: 'right' }}>
                                    <span style={{ fontSize: '13px', color: 'var(--warning)', fontWeight: 700 }}>
                                      ⭐ {food.rating || '4.5'}
                                    </span>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                      </div>
                    )}
                  </div>

                </div>

                {/* Right side: SVG Map, Accommodation & Budget split charts */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '30px' }}>
                  
                  {/* Map Visualizer */}
                  {plan.daily_itinerary[activeDayIdx] && (
                    <div className="glass-card" style={{ padding: '20px' }}>
                      <h3 style={{ fontSize: '15px', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        🗺️ Active Route Visualization
                      </h3>
                      <InteractiveMap 
                        attractions={plan.daily_itinerary[activeDayIdx].route.filter(r => r.place_name !== 'Explore Central ' + plan.trip_summary.destination)}
                        isIsland={plan.trip_summary.destination.toLowerCase().includes('andaman') || plan.trip_summary.destination.toLowerCase().includes('havelock') || plan.trip_summary.destination.toLowerCase().includes('island')}
                      />
                    </div>
                  )}

                  {/* Lodging Optimizer Card */}
                  {plan.stay_optimization && (
                    <div className="glass-card">
                      <h3 style={{ fontSize: '15px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        🏨 Stay Optimization Hub
                      </h3>
                      
                      {/* Fatigue Shifting Warning */}
                      <div style={{
                        padding: '12px 14px',
                        borderRadius: '8px',
                        background: plan.stay_optimization.should_shift_hotels ? 'rgba(245, 158, 11, 0.1)' : 'rgba(16, 185, 129, 0.1)',
                        border: plan.stay_optimization.should_shift_hotels ? '1px solid rgba(245, 158, 11, 0.3)' : '1px solid rgba(16, 185, 129, 0.3)',
                        display: 'flex',
                        gap: '10px',
                        alignItems: 'center',
                        marginBottom: '16px'
                      }}>
                        <span style={{ fontSize: '20px' }}>
                          {plan.stay_optimization.should_shift_hotels ? '⚠️' : '✅'}
                        </span>
                        <div style={{ fontSize: '12px', lineHeight: '1.4' }}>
                          <strong>
                            {plan.stay_optimization.should_shift_hotels ? 'Stay Shifting Required!' : 'No Stay Shifting Required.'}
                          </strong>
                          <p style={{ color: 'var(--text-secondary)', marginTop: '2px' }}>
                            {plan.stay_optimization.should_shift_hotels 
                              ? 'Hotels will be shifted between zones to prevent stay fatigue and driving overhead.'
                              : 'Single base hotel is sufficient to cover all scheduled geographic clusters.'
                            }
                          </p>
                        </div>
                      </div>

                      {/* Hotel Recommendations */}
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                        {plan.stay_optimization.hotel_recommendations.map((hotel, hIdx) => (
                          <div key={hIdx} style={{ background: 'rgba(255,255,255,0.02)', padding: '14px', borderRadius: '8px', border: '1px solid var(--glass-border)' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
                              <h4 style={{ fontSize: '14px', color: '#fff', fontWeight: 600 }}>{hotel.name}</h4>
                              <span style={{ fontSize: '13px', color: 'var(--warning)', fontWeight: 700 }}>
                                ⭐ {hotel.rating}
                              </span>
                            </div>
                            <span style={{ display: 'inline-block', fontSize: '11px', color: 'var(--primary-cyan)', marginTop: '2px', fontWeight: 500 }}>
                              📍 Zone: {hotel.zone}
                            </span>
                            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '6px', lineHeight: '1.4' }}>
                              {hotel.description}
                            </p>
                            <div style={{ borderTop: '1px dashed var(--glass-border)', marginTop: '10px', paddingTop: '8px', display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-muted)' }}>
                              <span>Address: {hotel.address || 'Central District'}</span>
                              <span style={{ color: 'var(--success)', fontWeight: 600 }}>
                                {hotel.estimated_price_per_night} INR/night
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Budget Allocation Split Chart */}
                  {plan.budget_breakdown && (
                    <div className="glass-card">
                      <h3 style={{ fontSize: '15px', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        📊 Budget Allocation splits
                      </h3>
                      <BudgetChart breakdown={plan.budget_breakdown} currency={plan.trip_summary.currency} />
                    </div>
                  )}

                  {/* Packing list & travel tips Card */}
                  {plan.travel_tips && (
                    <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                      <h3 style={{ fontSize: '15px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        🎒 Preparation & Advisories
                      </h3>
                      
                      {/* Weather update */}
                      <div style={{ background: 'rgba(0,0,0,0.15)', padding: '12px 14px', borderRadius: '8px', border: '1px solid var(--glass-border)' }}>
                        <span style={{ display: 'block', fontSize: '10px', color: 'var(--primary-cyan)', fontWeight: 700, textTransform: 'uppercase' }}>Weather Outlook</span>
                        <p style={{ fontSize: '13px', color: 'var(--text-primary)', marginTop: '4px', lineHeight: '1.4' }}>
                          ⛅ {plan.travel_tips.weather_advisory}
                        </p>
                      </div>

                      {/* Travel and safety tips */}
                      {plan.travel_tips.general_tips?.length > 0 && (
                        <div>
                          <span style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', marginBottom: '10px' }}>
                            AI Travel Advisories
                          </span>
                          <ul style={{ display: 'flex', flexDirection: 'column', gap: '10px', paddingLeft: '16px', listStyleType: 'square', fontSize: '13px', color: 'var(--text-secondary)', lineHeight: '1.4' }}>
                            {plan.travel_tips.general_tips.map((tip, idx) => {
                              const isSafetyChauffeurAlert = tip.includes("chauffeur") || tip.includes("rideshares") || tip.includes("acclimatization");
                              return (
                                <li 
                                  key={idx} 
                                  style={{ 
                                    color: isSafetyChauffeurAlert ? 'var(--accent-orange)' : 'var(--text-secondary)',
                                    fontWeight: isSafetyChauffeurAlert ? 600 : 400
                                  }}
                                >
                                  {tip}
                                </li>
                              );
                            })}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}

                </div>

              </div>
            </>
          )}

        </section>

      </main>

    </div>
  );
}
