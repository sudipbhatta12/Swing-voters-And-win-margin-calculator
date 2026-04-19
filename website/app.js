/**
 * Nepal Election Analytics Dashboard
 * Static-first: loads from pre-built JSON files, no backend needed.
 */

// ── State ──────────────────────────────────────────────────────
let constituencyList = [];       // index.json
let statsData = null;            // current constituency JSON
let originalStats = null;        // unfiltered copy for reset
let currentConstituency = null;  // { district, number }
let isNationalView = true;

// KTM-7 specific data (loaded only for Kathmandu-7)
let zonesData = null;
let swotData = null;
let allCandidates2082 = null;
let nationalGeoJSON = null;  // all 165 constituency boundaries

const PHOTO_BASE = 'https://result.election.gov.np/Images/Candidate/';

const PARTY_COLORS = {
    'RSP': { bg: 'linear-gradient(135deg, #f97316, #ea580c)', color: '#f97316', light: 'rgba(249,115,22,0.12)' },
    'UML': { bg: 'linear-gradient(135deg, #ef4444, #dc2626)', color: '#ef4444', light: 'rgba(239,68,68,0.12)' },
    'NC': { bg: 'linear-gradient(135deg, #3b82f6, #2563eb)', color: '#3b82f6', light: 'rgba(59,130,246,0.12)' },
    'MC': { bg: 'linear-gradient(135deg, #8b5cf6, #7c3aed)', color: '#8b5cf6', light: 'rgba(139,92,246,0.12)' },
    'JSP': { bg: 'linear-gradient(135deg, #10b981, #059669)', color: '#10b981', light: 'rgba(16,185,129,0.12)' },
    'IND': { bg: 'linear-gradient(135deg, #6b7280, #4b5563)', color: '#6b7280', light: 'rgba(107,114,128,0.12)' },
    'default': { bg: 'linear-gradient(135deg, #64748b, #475569)', color: '#64748b', light: 'rgba(100,116,139,0.12)' },
};

// ── Initialize ─────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    try {
        await loadConstituencyList();
        initConstituencySelector();
        initializeNavigation();
        initializeIcons();
        hideLoading();

        renderNationalDashboard();
    } catch (error) {
        console.error('Init failed:', error);
        document.querySelector('.main-content').innerHTML = `
            <div class="loader" style="color: #ff6b35;">
                <p>Error loading data.</p>
                <p style="font-size: 0.8rem; color: var(--text-muted);">${error.message}</p>
            </div>
        `;
    }
});

// ── Load constituency index ────────────────────────────────────
async function loadConstituencyList() {
    const res = await fetch('data/constituencies/index.json');
    if (!res.ok) throw new Error('Failed to load constituency index');
    constituencyList = await res.json();
}

// ── Switch constituency ────────────────────────────────────────
async function switchConstituency(district, number) {
    isNationalView = false;
    currentConstituency = { district, number };

    showConstituencyLoading(district, number);

    try {
        const filename = `${district.replace(/ /g, '_')}_${number}.json`;
        const res = await fetch(`data/constituencies/${filename}`);
        if (!res.ok) throw new Error(`Data not found for ${district}-${number}`);
        statsData = await res.json();
        originalStats = JSON.parse(JSON.stringify(statsData));

        // Load KTM-7 specific data if applicable
        if (district === 'Kathmandu' && number === 7) {
            try {
                const [zResp, sResp, cResp] = await Promise.all([
                    fetch('data/zones.json'), fetch('data/swot_analysis.json'), fetch('data/ktm7_candidates_2082.json')
                ]);
                zonesData = await zResp.json();
                // Build wards dict from all_wards array for rendering functions
                if (zonesData.all_wards && Array.isArray(zonesData.all_wards)) {
                    zonesData.wards = {};
                    zonesData.all_wards.forEach(w => {
                        zonesData.wards[String(w.ward)] = w;
                    });
                }
                swotData = await sResp.json();
                allCandidates2082 = await cResp.json();
            } catch (e) { console.warn('KTM-7 specific data not available:', e); }
        } else {
            zonesData = null; swotData = null; allCandidates2082 = null;
        }

        updateBrandTitle();
        destroyAllCharts();
        initializeGlobalFilters();
        renderCurrentSection();

        hideConstituencyLoading();
    } catch (err) {
        hideConstituencyLoading();
        console.error('Failed to load constituency data:', err);
        alert(`Failed to load data for ${district}-${number}: ${err.message}`);
    }
}

function showConstituencyLoading(d, n) {
    const overlay = document.getElementById('loading');
    if (overlay) {
        overlay.style.display = 'flex';
        overlay.querySelector('.loader span').textContent = `Loading ${d}-${n}...`;
    }
}

function hideConstituencyLoading() {
    const overlay = document.getElementById('loading');
    if (overlay) overlay.style.display = 'none';
}

function updateBrandTitle() {
    const title = document.getElementById('brand-title');
    const subtitle = document.getElementById('brand-subtitle');
    const dashTitle = document.getElementById('dashboard-title');
    const dashSub = document.getElementById('dashboard-subtitle');

    if (isNationalView) {
        if (title) title.textContent = 'Election Analytics';
        if (subtitle) subtitle.textContent = 'निर्वाचन विश्लेषण';
        if (dashTitle) dashTitle.textContent = 'Election Dashboard';
        if (dashSub) dashSub.textContent = 'Select a constituency to begin analysis';
    } else {
        const { district, number } = currentConstituency;
        if (title) title.textContent = `${district}-${number}`;
        if (subtitle) subtitle.textContent = 'निर्वाचन विश्लेषण';
        if (dashTitle) dashTitle.textContent = `${district} — Constituency ${number}`;
        if (dashSub) dashSub.textContent = statsData
            ? `${statsData.province} • ${statsData.local_levels?.join(', ') || ''}`
            : '';
    }
}

function destroyAllCharts() {
    Chart.helpers?.each(Chart.instances, c => c.destroy());
}

// ── Constituency Selector ──────────────────────────────────────
function initConstituencySelector() {
    const provSelect = document.getElementById('province-select');
    const distSelect = document.getElementById('district-select');
    const conSelect = document.getElementById('constituency-select');
    const loadBtn = document.getElementById('load-constituency-btn');

    if (!provSelect || !distSelect || !conSelect) return;

    // Build province list
    const provinces = [...new Set(constituencyList.map(c => c.province))].sort();
    provinces.forEach(p => {
        const opt = document.createElement('option');
        opt.value = p;
        opt.textContent = p;
        provSelect.appendChild(opt);
    });

    provSelect.onchange = () => {
        distSelect.innerHTML = '<option value="">District</option>';
        conSelect.innerHTML = '<option value="">Constituency</option>';
        distSelect.disabled = !provSelect.value;
        conSelect.disabled = true;
        if (loadBtn) loadBtn.disabled = true;

        if (provSelect.value) {
            const districts = [...new Set(
                constituencyList.filter(c => c.province === provSelect.value).map(c => c.district)
            )].sort();
            districts.forEach(d => {
                const opt = document.createElement('option');
                opt.value = d;
                opt.textContent = d;
                distSelect.appendChild(opt);
            });
        }
    };

    distSelect.onchange = () => {
        conSelect.innerHTML = '<option value="">Constituency</option>';
        conSelect.disabled = !distSelect.value;
        if (loadBtn) loadBtn.disabled = true;

        if (distSelect.value) {
            const cons = constituencyList
                .filter(c => c.province === provSelect.value && c.district === distSelect.value)
                .sort((a, b) => a.constituency - b.constituency);
            cons.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c.constituency;
                opt.textContent = `Constituency ${c.constituency}`;
                conSelect.appendChild(opt);
            });
        }
    };

    conSelect.onchange = () => {
        if (loadBtn) loadBtn.disabled = !conSelect.value;
    };

    if (loadBtn) {
        loadBtn.onclick = () => {
            if (distSelect.value && conSelect.value) {
                switchConstituency(distSelect.value, parseInt(conSelect.value));
            }
        };
    }
}

// ── Icons ──────────────────────────────────────────────────────
function initializeIcons() {
    if (typeof lucide !== 'undefined') lucide.createIcons();
}
function hideLoading() {
    const el = document.getElementById('loading');
    if (el) el.style.display = 'none';
}

// ── Navigation ─────────────────────────────────────────────────
let currentSection = 'dashboard';

function initializeNavigation() {
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const section = link.dataset.section;
            if (section === currentSection) return;
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            link.classList.add('active');
            currentSection = section;
            document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
            document.getElementById(section)?.classList.add('active');
            renderSection(section);
        });
    });
}

function renderCurrentSection() { renderSection(currentSection); }

function renderSection(section) {
    if (isNationalView && section === 'dashboard') { renderNationalDashboard(); return; }
    if (!statsData) return;
    switch (section) {
        case 'dashboard': renderDashboard(); break;
        case 'demographics': renderDemographics(); break;
        case 'communities': renderCommunities(); break;
        case 'swing-voters': renderSwingVoters(); break;
        case 'stations': renderStations(); break;
        case 'zones': renderZones(); break;
        case 'swot': renderSwotAnalysis(); break;
        case 'search': break; // No search without backend
    }
    initializeIcons();
}

// ── National Dashboard ─────────────────────────────────────────
function renderNationalDashboard() {
    const total = constituencyList.reduce((s, c) => s + c.total_voters, 0);
    const totalMale = constituencyList.reduce((s, c) => s + (c.total_male || 0), 0);
    const totalFemale = constituencyList.reduce((s, c) => s + (c.total_female || 0), 0);
    const totalSwing = constituencyList.reduce((s, c) => s + (c.swing_voters || 0), 0);
    const totalFirstTime = constituencyList.reduce((s, c) => s + (c.first_time_voters || 0), 0);
    const localLevels = new Set();
    constituencyList.forEach(c => c.local_levels?.forEach(l => localLevels.add(l)));

    animateCounter('total-voters', total);
    animateCounter('male-voters', totalMale);
    animateCounter('female-voters', totalFemale);
    animateCounter('swing-voters', totalSwing);
    animateCounter('first-time-voters', totalFirstTime);
    animateCounter('polling-stations', constituencyList.length);

    // Override KPI labels
    const psLabel = document.querySelector('[data-counter="polling-stations"]')?.closest('.kpi-content')?.querySelector('.kpi-label');
    if (psLabel) psLabel.textContent = 'Constituencies';

    // Province summary cards using rc- class structure
    const regionContainer = document.getElementById('region-cards');
    if (regionContainer) {
        const provinces = {};
        constituencyList.forEach(c => {
            if (!provinces[c.province]) provinces[c.province] = { voters: 0, male: 0, female: 0, constituencies: 0 };
            provinces[c.province].voters += c.total_voters;
            provinces[c.province].male += (c.total_male || 0);
            provinces[c.province].female += (c.total_female || 0);
            provinces[c.province].constituencies += 1;
        });
        regionContainer.innerHTML = Object.entries(provinces)
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([name, d]) => {
                const malePct = d.voters > 0 ? ((d.male / d.voters) * 100).toFixed(1) : '0';
                const femalePct = d.voters > 0 ? ((d.female / d.voters) * 100).toFixed(1) : '0';
                return `
                <div class="region-card reveal">
                    <div class="rc-header"><h4>${name}</h4></div>
                    <div class="rc-stats-grid">
                        <div class="rc-stat-box">
                            <span class="rc-stat-label">Total Voters</span>
                            <span class="rc-stat-value rc-highlight">${d.voters.toLocaleString()}</span>
                        </div>
                        <div class="rc-stat-box">
                            <span class="rc-stat-label">Constituencies</span>
                            <span class="rc-stat-value">${d.constituencies}</span>
                        </div>
                        <div class="rc-stat-box">
                            <span class="rc-stat-label">Male</span>
                            <span class="rc-stat-value">${d.male.toLocaleString()}</span>
                            <span class="rc-stat-pct">${malePct}%</span>
                        </div>
                        <div class="rc-stat-box">
                            <span class="rc-stat-label">Female</span>
                            <span class="rc-stat-value">${d.female.toLocaleString()}</span>
                            <span class="rc-stat-pct">${femalePct}%</span>
                        </div>
                    </div>
                    <div class="rc-gender-bar">
                        <div class="rc-gender-male" style="width:${malePct}%"></div>
                        <div class="rc-gender-female" style="width:${femalePct}%"></div>
                    </div>
                </div>
            `;
            }).join('');
        observeReveals();
    }

    // Clear charts on national view
    destroyAllCharts();

    const predGrid = document.getElementById('winner-prediction-grid');
    if (predGrid) predGrid.innerHTML = '<p style="color:var(--text-muted);padding:1rem;">Select a constituency to see predictions.</p>';
}

// ── Global Filters ─────────────────────────────────────────────
function initializeGlobalFilters() {
    if (!statsData) return;
    const regionSelect = document.getElementById('global-region-filter');
    const wardSelect = document.getElementById('global-ward-filter');
    const resetBtn = document.getElementById('reset-filters');

    if (!regionSelect) return;

    // Populate local level filter
    regionSelect.innerHTML = '<option value="">All Local Levels</option>';
    const localLevels = [...new Set(statsData.polling_stations?.map(s => s.municipality) || [])].sort();
    localLevels.forEach(l => {
        const opt = document.createElement('option');
        opt.value = l;
        opt.textContent = l;
        regionSelect.appendChild(opt);
    });

    wardSelect.innerHTML = '<option value="">All Wards</option>';
    wardSelect.disabled = true;

    regionSelect.onchange = () => {
        wardSelect.innerHTML = '<option value="">All Wards</option>';
        if (regionSelect.value) {
            const wards = [...new Set(
                statsData.polling_stations
                    .filter(s => s.municipality === regionSelect.value)
                    .map(s => s.ward)
            )].sort((a, b) => parseInt(a) - parseInt(b));
            wards.forEach(w => {
                const opt = document.createElement('option');
                opt.value = w;
                opt.textContent = `Ward ${w}`;
                wardSelect.appendChild(opt);
            });
            wardSelect.disabled = false;
        } else {
            wardSelect.disabled = true;
        }
        applyFilters();
    };

    wardSelect.onchange = () => applyFilters();

    if (resetBtn) {
        resetBtn.onclick = () => {
            regionSelect.value = '';
            wardSelect.innerHTML = '<option value="">All Wards</option>';
            wardSelect.disabled = true;
            statsData = JSON.parse(JSON.stringify(originalStats));
            destroyAllCharts();
            renderDashboard();
            updateFilterInfo();
        };
    }
}

function applyFilters() {
    if (!originalStats) return;
    const region = document.getElementById('global-region-filter')?.value;
    const ward = document.getElementById('global-ward-filter')?.value;

    let filtered = originalStats.polling_stations || [];
    if (region) filtered = filtered.filter(s => s.municipality === region);
    if (ward) filtered = filtered.filter(s => s.ward === ward);

    // Rebuild statsData from filtered stations
    statsData = {
        ...originalStats,
        polling_stations: filtered,
        total_voters: filtered.reduce((s, st) => s + (st.total || 0), 0),
        total_male: filtered.reduce((s, st) => s + (st.male || 0), 0),
        total_female: filtered.reduce((s, st) => s + (st.female || 0), 0),
        swing_voters: filtered.reduce((s, st) => s + (st.swing_voters || 0), 0),
        first_time_voters: filtered.reduce((s, st) => s + (st.first_time || 0), 0),
        top_communities: {},
    };

    // Rebuild community counts from filtered stations
    filtered.forEach(st => {
        if (st.top_community) {
            for (const [name, count] of Object.entries(st.top_community)) {
                statsData.top_communities[name] = (statsData.top_communities[name] || 0) + count;
            }
        }
    });

    // Show/hide ward sections
    const wardSection = document.getElementById('ward-breakdown-section');
    const wardStations = document.getElementById('ward-stations-section');
    if (wardSection) wardSection.style.display = region ? 'block' : 'none';
    if (wardStations) wardStations.style.display = ward ? 'block' : 'none';

    if (region && !ward) {
        renderWardCards(region);
    }
    if (ward) {
        renderWardStations(region, ward);
    }

    destroyAllCharts();
    renderDashboard();
    updateFilterInfo();
}

function renderWardCards(region) {
    const container = document.getElementById('ward-cards');
    if (!container) return;
    const wards = {};
    (originalStats.polling_stations || [])
        .filter(s => s.municipality === region)
        .forEach(s => {
            if (!wards[s.ward]) wards[s.ward] = { total: 0, male: 0, female: 0, stations: 0 };
            wards[s.ward].total += s.total || 0;
            wards[s.ward].male += s.male || 0;
            wards[s.ward].female += s.female || 0;
            wards[s.ward].stations += 1;
        });
    container.innerHTML = Object.entries(wards)
        .sort(([a], [b]) => parseInt(a) - parseInt(b))
        .map(([w, d]) => {
            const malePct = d.total > 0 ? ((d.male / d.total) * 100).toFixed(1) : '0';
            const femalePct = d.total > 0 ? ((d.female / d.total) * 100).toFixed(1) : '0';
            return `
            <div class="region-card reveal" style="cursor:pointer;" onclick="document.getElementById('global-ward-filter').value='${w}';applyFilters();">
                <div class="rc-header">
                    <h4>Ward ${w}</h4>
                </div>
                <div class="rc-stats-grid">
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Total Voters</span>
                        <span class="rc-stat-value rc-highlight">${d.total.toLocaleString()}</span>
                    </div>
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Stations</span>
                        <span class="rc-stat-value">${d.stations}</span>
                    </div>
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Male</span>
                        <span class="rc-stat-value">${d.male.toLocaleString()}</span>
                        <span class="rc-stat-pct">${malePct}%</span>
                    </div>
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Female</span>
                        <span class="rc-stat-value">${d.female.toLocaleString()}</span>
                        <span class="rc-stat-pct">${femalePct}%</span>
                    </div>
                </div>
                <div class="rc-gender-bar">
                    <div class="rc-gender-male" style="width:${malePct}%"></div>
                    <div class="rc-gender-female" style="width:${femalePct}%"></div>
                </div>
            </div>
        `;
        }).join('');
}

function renderWardStations(region, ward) {
    const container = document.getElementById('ward-stations-grid');
    const title = document.getElementById('ward-stations-title');
    if (!container) return;
    if (title) title.textContent = `— ${region} Ward ${ward}`;
    const stations = (originalStats.polling_stations || [])
        .filter(s => s.municipality === region && s.ward === ward);
    container.innerHTML = stations.map(s => buildStationCard(s)).join('');
}

function updateFilterInfo() {
    const el = document.getElementById('filter-info');
    if (!el) return;
    const region = document.getElementById('global-region-filter')?.value;
    const ward = document.getElementById('global-ward-filter')?.value;
    if (!region && !ward) { el.textContent = ''; return; }
    const parts = [];
    if (region) parts.push(region);
    if (ward) parts.push(`Ward ${ward}`);
    el.textContent = `Filtered: ${parts.join(' › ')} • ${statsData.total_voters.toLocaleString()} voters`;
}

// ── Dashboard ──────────────────────────────────────────────────
function renderDashboard() {
    if (!statsData) return;
    animateCounter('total-voters', statsData.total_voters);
    animateCounter('male-voters', statsData.total_male);
    animateCounter('female-voters', statsData.total_female);
    animateCounter('swing-voters', statsData.swing_voters);
    animateCounter('first-time-voters', statsData.first_time_voters || 0);
    animateCounter('polling-stations', statsData.polling_stations?.length || 0);

    const psLabel = document.querySelector('[data-counter="polling-stations"]')?.closest('.kpi-content')?.querySelector('.kpi-label');
    if (psLabel) psLabel.textContent = 'Polling Stations';

    renderGenderChart();
    renderAgeChart();
    renderCommunityChart();
    renderRegionCards();
    renderWinnerPrediction();
}

function animateCounter(id, target) {
    const el = document.querySelector(`[data-counter="${id}"]`);
    if (!el) return;
    if (!target) { el.textContent = '0'; return; }
    el.classList.add('counting');
    const duration = 800;
    const start = performance.now();
    function update(current) {
        const elapsed = current - start;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.floor(eased * target).toLocaleString();
        if (progress < 1) requestAnimationFrame(update);
        else {
            el.textContent = target.toLocaleString();
            setTimeout(() => el.classList.remove('counting'), 400);
        }
    }
    requestAnimationFrame(update);
}

// ── Charts ─────────────────────────────────────────────────────
function renderGenderChart() {
    const ctx = document.getElementById('gender-chart')?.getContext('2d');
    if (!ctx || !statsData) return;
    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Male', 'Female'],
            datasets: [{ data: [statsData.total_male, statsData.total_female], backgroundColor: ['#3b82f6', '#ec4899'] }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: '#94a3b8' } } } }
    });
}

function renderAgeChart() {
    const ctx = document.getElementById('age-chart')?.getContext('2d');
    if (!ctx || !statsData?.age_distribution) return;
    const order = ['18-25', '26-35', '36-50', '51-65', '65+'];
    const labels = order.filter(k => statsData.age_distribution[k]);
    const data = labels.map(k => statsData.age_distribution[k]);
    new Chart(ctx, {
        type: 'bar',
        data: { labels, datasets: [{ label: 'Voters', data, backgroundColor: '#8b5cf6' }] },
        options: { responsive: true, maintainAspectRatio: false, scales: { y: { ticks: { color: '#94a3b8' } }, x: { ticks: { color: '#94a3b8' } } }, plugins: { legend: { display: false } } }
    });
}

function renderCommunityChart() {
    const ctx = document.getElementById('community-chart')?.getContext('2d');
    if (!ctx || !statsData?.top_communities) return;
    const entries = getCommunityEntries(15);
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: entries.map(e => e[0]),
            datasets: [{ label: 'Voters', data: entries.map(e => e[1]), backgroundColor: '#f97316' }]
        },
        options: {
            indexAxis: 'y', responsive: true, maintainAspectRatio: false,
            scales: { x: { ticks: { color: '#94a3b8' } }, y: { ticks: { color: '#94a3b8', font: { size: 11 } } } },
            plugins: { legend: { display: false } }
        }
    });
}

function renderRegionCards() {
    const container = document.getElementById('region-cards');
    if (!container || !statsData) return;

    // Group by municipality
    const regions = {};
    (statsData.polling_stations || []).forEach(s => {
        const r = s.municipality || 'Unknown';
        if (!regions[r]) regions[r] = { total: 0, male: 0, female: 0, stations: 0 };
        regions[r].total += s.total || 0;
        regions[r].male += s.male || 0;
        regions[r].female += s.female || 0;
        regions[r].stations += 1;
    });

    container.innerHTML = Object.entries(regions)
        .sort(([, a], [, b]) => b.total - a.total)
        .map(([name, d]) => {
            const malePct = d.total > 0 ? ((d.male / d.total) * 100).toFixed(1) : '0';
            const femalePct = d.total > 0 ? ((d.female / d.total) * 100).toFixed(1) : '0';
            return `
            <div class="region-card reveal">
                <div class="rc-header">
                    <h4>${name}</h4>
                </div>
                <div class="rc-stats-grid">
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Total Voters</span>
                        <span class="rc-stat-value rc-highlight">${d.total.toLocaleString()}</span>
                    </div>
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Stations</span>
                        <span class="rc-stat-value">${d.stations}</span>
                    </div>
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Male</span>
                        <span class="rc-stat-value">${d.male.toLocaleString()}</span>
                        <span class="rc-stat-pct">${malePct}%</span>
                    </div>
                    <div class="rc-stat-box">
                        <span class="rc-stat-label">Female</span>
                        <span class="rc-stat-value">${d.female.toLocaleString()}</span>
                        <span class="rc-stat-pct">${femalePct}%</span>
                    </div>
                </div>
                <div class="rc-gender-bar">
                    <div class="rc-gender-male" style="width:${malePct}%"></div>
                    <div class="rc-gender-female" style="width:${femalePct}%"></div>
                </div>
            </div>
        `;
        }).join('');
    observeReveals();
}

// ── Winner Prediction / Election Intelligence ──────────────────
function renderWinnerPrediction() {
    const grid = document.getElementById('winner-prediction-grid');
    if (!grid || !statsData) return;

    const e2079 = statsData.election_2079 || {};
    const ptv = statsData.path_to_victory || {};
    const migScore = statsData.migration_risk_score || 0;
    const partyColor = PARTY_COLORS[e2079.winner_party]?.color || '#888';
    const rspColor = PARTY_COLORS['RSP']?.color || '#f97316';

    // Difficulty badge colors
    const diffColors = {
        favorable: '#22c55e', competitive: '#eab308',
        challenging: '#f97316', difficult: '#ef4444'
    };
    const diffColor = diffColors[ptv.difficulty] || '#888';

    // RSP rank label
    const rankLabels = { 1: '1st (Winner)', 2: '2nd', 3: '3rd' };
    const rankLabel = e2079.rsp_rank ? (rankLabels[e2079.rsp_rank] || `${e2079.rsp_rank}th`) : 'Did not contest';

    let cards = '';

    // Card 1: 2079 Election Result
    if (e2079.winner_party) {
        cards += `
        <div style="background:var(--card-bg); border-radius:12px; padding:1.25rem; border-left:4px solid ${partyColor};">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
                <h4 style="color:var(--text-secondary); font-size:0.8rem; text-transform:uppercase; letter-spacing:0.05em; margin:0;">2079 Election Result</h4>
                <span style="background:${partyColor}22; color:${partyColor}; padding:2px 8px; border-radius:6px; font-size:0.75rem; font-weight:600;">${e2079.winner_party}</span>
            </div>
            <div style="font-size:1.8rem; font-weight:700; color:var(--text-primary); margin-bottom:0.25rem;">${e2079.margin_pct}%</div>
            <div style="color:var(--text-secondary); font-size:0.85rem;">Victory margin (${e2079.margin_absolute?.toLocaleString()} votes)</div>
            <div style="color:var(--text-muted); font-size:0.8rem; margin-top:0.5rem;">Runner-up: <strong>${e2079.runner_up_party}</strong></div>
        </div>`;
    }

    // Card 2: RSP Position
    cards += `
    <div style="background:var(--card-bg); border-radius:12px; padding:1.25rem; border-left:4px solid ${rspColor};">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
            <h4 style="color:var(--text-secondary); font-size:0.8rem; text-transform:uppercase; letter-spacing:0.05em; margin:0;">RSP Position (2079)</h4>
            <span style="background:${rspColor}22; color:${rspColor}; padding:2px 8px; border-radius:6px; font-size:0.75rem; font-weight:600;">${rankLabel}</span>
        </div>
        <div style="font-size:1.8rem; font-weight:700; color:var(--text-primary); margin-bottom:0.25rem;">${e2079.rsp_vote_share || 0}%</div>
        <div style="color:var(--text-secondary); font-size:0.85rem;">Vote share (${(e2079.rsp_votes || 0).toLocaleString()} votes)</div>
        ${e2079.gap_to_winner_abs ? `<div style="color:var(--text-muted); font-size:0.8rem; margin-top:0.5rem;">Gap to winner: ${e2079.gap_to_winner_abs.toLocaleString()} votes (${e2079.gap_to_winner_pct}%)</div>` : ''}
    </div>`;

    // Card 3: Path to Victory
    if (ptv.required_capture_rate !== undefined) {
        const captureRate = ptv.required_capture_rate;
        const barWidth = Math.min(captureRate, 100);
        cards += `
        <div style="background:var(--card-bg); border-radius:12px; padding:1.25rem; border-left:4px solid ${diffColor};">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
                <h4 style="color:var(--text-secondary); font-size:0.8rem; text-transform:uppercase; letter-spacing:0.05em; margin:0;">Path to Victory</h4>
                <span style="background:${diffColor}22; color:${diffColor}; padding:2px 8px; border-radius:6px; font-size:0.75rem; font-weight:600; text-transform:capitalize;">${ptv.difficulty}</span>
            </div>
            <div style="font-size:1.8rem; font-weight:700; color:var(--text-primary); margin-bottom:0.25rem;">${captureRate}%</div>
            <div style="color:var(--text-secondary); font-size:0.85rem; margin-bottom:0.75rem;">Required swing capture rate</div>
            <div style="background:var(--bg-tertiary); border-radius:4px; height:8px; overflow:hidden;">
                <div style="background:${diffColor}; height:100%; width:${barWidth}%; border-radius:4px; transition:width 0.8s ease;"></div>
            </div>
            <div style="display:flex; justify-content:space-between; margin-top:0.5rem; font-size:0.75rem; color:var(--text-muted);">
                <span>Base: ${ptv.rsp_base_votes?.toLocaleString() || 0} RSP members</span>
                <span>Need: ${ptv.votes_needed?.toLocaleString() || 0} more votes</span>
            </div>
            ${ptv.rsp_2079_votes ? `<div style="color:var(--text-muted); font-size:0.75rem; margin-top:0.25rem;">2079 benchmark: ${ptv.rsp_2079_votes.toLocaleString()} votes (${ptv.rsp_2079_share}% share)</div>` : ''}
        </div>`;
    }

    // Card 4: Migration Risk + Summary
    cards += `
    <div style="background:var(--card-bg); border-radius:12px; padding:1.25rem; border-left:4px solid ${migScore > 15 ? '#ef4444' : migScore > 5 ? '#eab308' : '#22c55e'};">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
            <h4 style="color:var(--text-secondary); font-size:0.8rem; text-transform:uppercase; letter-spacing:0.05em; margin:0;">Voter Intelligence</h4>
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.75rem;">
            <div>
                <div style="color:var(--text-muted); font-size:0.75rem;">Total Voters</div>
                <div style="color:var(--text-primary); font-weight:600;">${statsData.total_voters.toLocaleString()}</div>
            </div>
            <div>
                <div style="color:var(--text-muted); font-size:0.75rem;">Polling Stations</div>
                <div style="color:var(--text-primary); font-weight:600;">${statsData.polling_stations?.length || 0}</div>
            </div>
            <div>
                <div style="color:var(--text-muted); font-size:0.75rem;">Migration Risk</div>
                <div style="color:${migScore > 15 ? '#ef4444' : migScore > 5 ? '#eab308' : '#22c55e'}; font-weight:600;">${migScore}% high-risk stations</div>
            </div>
            <div>
                <div style="color:var(--text-muted); font-size:0.75rem;">First-Time Voters</div>
                <div style="color:var(--text-primary); font-weight:600;">${(statsData.first_time_voters || 0).toLocaleString()}</div>
            </div>
        </div>
    </div>`;

    grid.innerHTML = cards;
}

// ── Demographics ───────────────────────────────────────────────
function renderDemographics() {
    renderAgeBreakdownChart();
    renderAgeInsights();
    renderAgeTable();
}

function renderAgeBreakdownChart() {
    const ctx = document.getElementById('age-breakdown-chart')?.getContext('2d');
    if (!ctx || !statsData?.age_distribution) return;
    const order = ['18-25', '26-35', '36-50', '51-65', '65+'];
    const labels = order.filter(k => statsData.age_distribution[k]);
    const data = labels.map(k => statsData.age_distribution[k]);
    const colors = ['#10b981', '#3b82f6', '#8b5cf6', '#f59e0b', '#ef4444'];
    new Chart(ctx, {
        type: 'doughnut',
        data: { labels, datasets: [{ data, backgroundColor: colors.slice(0, labels.length) }] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { color: '#94a3b8' } } } }
    });
}

function renderAgeInsights() {
    const container = document.getElementById('age-insights');
    if (!container || !statsData?.age_distribution) return;
    const total = Object.values(statsData.age_distribution).reduce((s, v) => s + v, 0);
    const young = (statsData.age_distribution['18-25'] || 0) + (statsData.age_distribution['26-35'] || 0);
    const senior = statsData.age_distribution['65+'] || 0;
    container.innerHTML = `
        <div class="info-item"><span class="info-label">Average Age</span><span class="info-value">${statsData.average_age || 'N/A'}</span></div>
        <div class="info-item"><span class="info-label">Young Voters (18-35)</span><span class="info-value">${young.toLocaleString()} (${(young / total * 100).toFixed(1)}%)</span></div>
        <div class="info-item"><span class="info-label">Senior Voters (65+)</span><span class="info-value">${senior.toLocaleString()} (${(senior / total * 100).toFixed(1)}%)</span></div>
        <div class="info-item"><span class="info-label">Largest Group</span><span class="info-value">${Object.entries(statsData.age_distribution).sort(([, a], [, b]) => b - a)[0]?.[0] || 'N/A'}</span></div>
    `;
}

function renderAgeTable() {
    const tbody = document.querySelector('#age-table tbody');
    if (!tbody || !statsData?.age_distribution) return;
    const total = Object.values(statsData.age_distribution).reduce((s, v) => s + v, 0);
    const order = ['18-25', '26-35', '36-50', '51-65', '65+'];
    const strategies = { '18-25': 'Social media, campus campaigns', '26-35': 'Economic messaging, jobs', '36-50': 'Infrastructure, services', '51-65': 'Health, stability', '65+': 'Pension, elder care' };
    tbody.innerHTML = order.filter(k => statsData.age_distribution[k]).map(k => {
        const count = statsData.age_distribution[k];
        const pct = (count / total * 100).toFixed(1);
        return `<tr><td>${k}</td><td>${count.toLocaleString()}</td><td>${pct}%</td><td>${strategies[k] || ''}</td></tr>`;
    }).join('');
}

// ── Communities ────────────────────────────────────────────────
function renderCommunities() {
    renderCommunityFullChart();
    renderCommunityGrid();
}

function renderCommunityFullChart() {
    const ctx = document.getElementById('community-full-chart')?.getContext('2d');
    if (!ctx || !statsData?.top_communities) return;
    const entries = getCommunityEntries(30);
    const colors = entries.map((_, i) => `hsl(${(i * 12) % 360}, 70%, 55%)`);
    new Chart(ctx, {
        type: 'bar',
        data: { labels: entries.map(e => e[0]), datasets: [{ label: 'Voters', data: entries.map(e => e[1]), backgroundColor: colors }] },
        options: {
            indexAxis: 'y', responsive: true, maintainAspectRatio: false,
            scales: { x: { ticks: { color: '#94a3b8' } }, y: { ticks: { color: '#94a3b8', font: { size: 10 } } } },
            plugins: { legend: { display: false } }
        }
    });
}

function getCommunityEntries(limit) {
    if (!statsData?.top_communities) return [];
    const entries = Object.entries(statsData.top_communities);
    return entries.sort(([, a], [, b]) => b - a).slice(0, limit);
}

function renderCommunityGrid() {
    const container = document.getElementById('community-grid');
    if (!container) return;
    const entries = getCommunityEntries(20);
    const total = entries.reduce((s, [, v]) => s + v, 0);
    const max = entries.length > 0 ? entries[0][1] : 1;
    container.innerHTML = entries.map(([name, count]) => {
        const pct = (count / total * 100).toFixed(1);
        const barWidth = (count / max * 100).toFixed(0);
        return `
        <div class="community-card reveal">
            <div class="cc-top">
                <span class="cc-name">${name}</span>
                <span class="cc-pct">${pct}%</span>
            </div>
            <div class="cc-count">${count.toLocaleString()}</div>
            <div class="cc-bar-track">
                <div class="cc-bar-fill" style="width:${barWidth}%"></div>
            </div>
        </div>`;
    }).join('');
    observeReveals();
}

// ── Swing Voters ───────────────────────────────────────────────
function renderSwingVoters() {
    if (!statsData) return;
    const el = id => document.getElementById(id);

    const total = statsData.total_voters || 1;
    const swing = statsData.swing_voters || 0;
    const firstTime = statsData.first_time_voters || 0;
    const pct = (swing / total * 100).toFixed(1);

    if (el('swing-voter-count')) el('swing-voter-count').textContent = swing.toLocaleString();
    if (el('swing-percentage')) el('swing-percentage').textContent = pct + '%';
    if (el('first-time-count')) el('first-time-count').textContent = firstTime.toLocaleString();

    // Gauge
    const gaugeArc = el('gauge-arc');
    const gaugeVal = el('gauge-value');
    const gaugeLabel = el('gauge-label');
    if (gaugeArc) {
        const score = Math.min(parseFloat(pct), 30) / 30;
        gaugeArc.setAttribute('stroke-dasharray', `${score * 251} 251`);
    }
    if (gaugeVal) gaugeVal.textContent = pct + '%';
    if (gaugeLabel) gaugeLabel.textContent = parseFloat(pct) > 15 ? 'High Swing' : parseFloat(pct) > 8 ? 'Medium Swing' : 'Low Swing';

    // Factor cards
    const factorsGrid = el('swing-factors-grid');
    if (factorsGrid) {
        const young = (statsData.age_distribution?.['18-25'] || 0) + (statsData.age_distribution?.['26-35'] || 0);
        const youngPct = (young / total * 100).toFixed(1);
        const genderRatio = statsData.total_female && statsData.total_male
            ? (statsData.total_female / statsData.total_male).toFixed(2)
            : 'N/A';
        const avgAge = statsData.average_age || 'N/A';

        factorsGrid.innerHTML = [
            { icon: 'target', title: 'Swing Voter Ratio', value: pct + '%', desc: `${swing.toLocaleString()} persuadable voters`, color: '#f97316' },
            { icon: 'sparkles', title: 'First-Time Voters', value: firstTime.toLocaleString(), desc: `${(firstTime / total * 100).toFixed(1)}% of electorate`, color: '#10b981' },
            { icon: 'users', title: 'Youth Factor', value: youngPct + '%', desc: `${young.toLocaleString()} voters aged 18-35`, color: '#3b82f6' },
            { icon: 'user', title: 'Gender Ratio (F:M)', value: genderRatio, desc: `M:${statsData.total_male?.toLocaleString()} F:${statsData.total_female?.toLocaleString()}`, color: '#ec4899' },
            { icon: 'map-pin', title: 'Polling Density', value: statsData.polling_stations?.length || 0, desc: `stations in constituency`, color: '#6366f1' },
            { icon: 'calendar', title: 'Avg Age', value: avgAge, desc: 'Voter base median age', color: '#f59e0b' },
        ].map(f => `
            <div class="swing-factor-card">
                <div class="factor-icon" style="color:${f.color}"><i data-lucide="${f.icon}"></i></div>
                <div class="factor-content">
                    <div class="factor-title">${f.title}</div>
                    <div class="factor-value">${f.value}</div>
                    <div class="factor-desc">${f.desc}</div>
                </div>
            </div>
        `).join('');
    }

    // National comparison
    const compCard = el('national-comparison-card');
    if (compCard) {
        const natTotal = constituencyList.reduce((s, c) => s + c.total_voters, 0);
        const natAvg = natTotal / constituencyList.length;
        const ratio = (total / natAvg * 100).toFixed(0);
        const compBars = el('national-comparison-bars');
        if (compBars) {
            compBars.innerHTML = `
                <div style="margin-bottom:0.75rem;">
                    <div style="display:flex;justify-content:space-between;color:var(--text-secondary);font-size:0.85rem;">
                        <span>This constituency</span><span>${total.toLocaleString()}</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.05);border-radius:4px;height:8px;margin-top:4px;">
                        <div style="background:#f97316;height:100%;border-radius:4px;width:${Math.min(ratio, 200)}%;"></div>
                    </div>
                </div>
                <div>
                    <div style="display:flex;justify-content:space-between;color:var(--text-secondary);font-size:0.85rem;">
                        <span>National avg</span><span>${Math.round(natAvg).toLocaleString()}</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.05);border-radius:4px;height:8px;margin-top:4px;">
                        <div style="background:#64748b;height:100%;border-radius:4px;width:100%;"></div>
                    </div>
                </div>
            `;
        }
    }

    renderSwingStationChart();
    initializeIcons();
}

function renderSwingStationChart() {
    const ctx = document.getElementById('swing-station-chart')?.getContext('2d');
    if (!ctx || !statsData?.polling_stations) return;
    // Sort by swing voter percentage (highest first)
    const sorted = [...statsData.polling_stations].sort((a, b) => {
        const pctA = a.total > 0 ? (a.swing_voters || 0) / a.total : 0;
        const pctB = b.total > 0 ? (b.swing_voters || 0) / b.total : 0;
        return pctB - pctA;
    });
    const stations = sorted.slice(0, 30);

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: stations.map(s => s.name?.substring(0, 25) || 'Station'),
            datasets: [
                { label: 'Regular', data: stations.map(s => (s.total || 0) - (s.swing_voters || 0)), backgroundColor: '#3b82f6', stack: 'a' },
                { label: 'Swing', data: stations.map(s => s.swing_voters || 0), backgroundColor: '#f97316', stack: 'a' }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false, indexAxis: 'y',
            scales: { x: { stacked: true, ticks: { color: '#94a3b8' } }, y: { stacked: true, ticks: { color: '#94a3b8', font: { size: 10 } } } },
            plugins: { legend: { labels: { color: '#94a3b8' } } }
        }
    });
}

// ── Polling Stations ───────────────────────────────────────────
function renderStations() {
    populateRegionFilter();
    renderStationGrid();
    initializeStationSearch();
}

function populateRegionFilter() {
    const select = document.getElementById('region-filter');
    if (!select || !statsData) return;
    select.innerHTML = '<option value="">All Regions</option>';
    const regions = [...new Set(statsData.polling_stations?.map(s => s.municipality) || [])].sort();
    regions.forEach(r => { const o = document.createElement('option'); o.value = r; o.textContent = r; select.appendChild(o); });
    select.onchange = () => renderStationGrid(select.value);
}

function renderStationGrid(filterRegion = '') {
    const container = document.getElementById('station-grid');
    if (!container || !statsData) return;
    let stations = statsData.polling_stations || [];
    if (filterRegion) stations = stations.filter(s => s.municipality === filterRegion);
    container.innerHTML = stations.map(s => buildStationCard(s)).join('');
    observeReveals();
}

function buildStationCard(s) {
    const total = s.total || 0;
    const male = s.male || 0;
    const female = s.female || 0;
    const malePct = total > 0 ? ((male / total) * 100).toFixed(1) : '0';
    const femalePct = total > 0 ? ((female / total) * 100).toFixed(1) : '0';
    const swing = s.swing_voters || 0;
    const swingPct = total > 0 ? ((swing / total) * 100).toFixed(1) : '0';

    return `
        <div class="station-card reveal">
            <div class="sc-header">
                <div class="sc-title">${s.name || 'Unknown Station'}</div>
                <span class="sc-ward-badge">${s.municipality || ''} Ward ${s.ward || ''}</span>
            </div>
            <div class="sc-stats-grid">
                <div class="sc-stat-box sc-stat-total">
                    <span class="sc-stat-label">Total Voters</span>
                    <span class="sc-stat-value">${total.toLocaleString()}</span>
                </div>
                <div class="sc-stat-box sc-stat-male">
                    <span class="sc-stat-label">Male</span>
                    <span class="sc-stat-value">${male.toLocaleString()}</span>
                    <span class="sc-stat-pct">${malePct}%</span>
                </div>
                <div class="sc-stat-box sc-stat-female">
                    <span class="sc-stat-label">Female</span>
                    <span class="sc-stat-value">${female.toLocaleString()}</span>
                    <span class="sc-stat-pct">${femalePct}%</span>
                </div>
            </div>
            ${swing > 0 ? `
            <div class="sc-swing-bar">
                <div class="sc-swing-info">
                    <span class="sc-swing-label">Swing Voters</span>
                    <span class="sc-swing-count">${swing.toLocaleString()} (${swingPct}%)</span>
                </div>
                <div class="sc-swing-track">
                    <div class="sc-swing-fill" style="width:${Math.min(swingPct, 100)}%"></div>
                </div>
            </div>` : ''}
        </div>
    `;
}

function initializeStationSearch() {
    const input = document.getElementById('station-search');
    if (!input) return;
    input.oninput = () => {
        const q = input.value.toLowerCase();
        document.querySelectorAll('#station-grid .station-card').forEach(card => {
            card.style.display = card.textContent.toLowerCase().includes(q) ? '' : 'none';
        });
    };
}

// ── Zones ──────────────────────────────────────────────────────
function renderZones() {
    if (zonesData && currentConstituency?.district === 'Kathmandu' && currentConstituency?.number === 7) {
        // Update election winner banner for KTM-7
        const bannerTitle = document.getElementById('winner-banner-title');
        const bannerDetail = document.getElementById('winner-banner-detail');
        if (bannerTitle) bannerTitle.textContent = 'Kathmandu-7 Zone Analysis';
        if (bannerDetail) bannerDetail.textContent = '10 wards classified across 3 zones';

        // Show map container
        const mapContainer = document.querySelector('.zone-map-container');
        if (mapContainer) mapContainer.style.display = '';
        const voteProj = document.getElementById('vote-projection-section');
        if (voteProj) voteProj.style.display = '';

        renderZoneMap();
        renderZoneSummaryCards();
        renderWardAnalysisGrid();
        renderVoteProjection(zonesData);
    } else {
        renderGenericZoneAnalysis();
    }
}

function renderGenericZoneAnalysis() {
    if (!statsData) return;
    // Show ward-level analysis using polling station data
    const wardAnalysis = {};
    (statsData.polling_stations || []).forEach(s => {
        const key = `${s.municipality}_W${s.ward}`;
        if (!wardAnalysis[key]) wardAnalysis[key] = { municipality: s.municipality, ward: s.ward, total: 0, swing: 0, stations: 0 };
        wardAnalysis[key].total += s.total || 0;
        wardAnalysis[key].swing += s.swing_voters || 0;
        wardAnalysis[key].stations += 1;
    });

    const sorted = Object.values(wardAnalysis).sort((a, b) => b.total - a.total);
    const wardGrid = document.getElementById('ward-analysis-grid');
    if (wardGrid) {
        wardGrid.innerHTML = sorted.map(w => {
            const swingPct = w.total > 0 ? (w.swing / w.total * 100).toFixed(1) : '0';
            const zone = parseFloat(swingPct) > 15 ? 'red' : parseFloat(swingPct) > 8 ? 'yellow' : 'green';
            return `
                <div class="ward-analysis-card ${zone}-zone-card">
                    <div class="ward-header">
                        <span class="ward-name">${w.municipality} Ward ${w.ward}</span>
                        <span class="zone-badge ${zone}">${zone.charAt(0).toUpperCase() + zone.slice(1)}</span>
                    </div>
                    <div class="ward-stats">
                        <span>Voters: ${w.total.toLocaleString()}</span>
                        <span>Swing: ${swingPct}%</span>
                        <span>Stations: ${w.stations}</span>
                    </div>
                </div>
            `;
        }).join('');
    }

    // Update banner
    const bannerTitle = document.getElementById('winner-banner-title');
    const bannerDetail = document.getElementById('winner-banner-detail');
    if (bannerTitle) bannerTitle.textContent = `${currentConstituency?.district}-${currentConstituency?.number} Zone Analysis`;
    if (bannerDetail) bannerDetail.textContent = `${sorted.length} wards analyzed`;

    // Show constituency boundary map for all constituencies
    const mapContainer = document.querySelector('.zone-map-container');
    if (mapContainer) mapContainer.style.display = '';
    const mapTitle = document.getElementById('zone-map-title');
    if (mapTitle) mapTitle.textContent = `${currentConstituency?.district}-${currentConstituency?.number} Constituency Map`;
    renderConstituencyMap();

    // Populate zone summary cards from computed swing voter zones
    const zoneGroups = { green: [], yellow: [], red: [] };
    sorted.forEach(w => {
        const swingPct = w.total > 0 ? (w.swing / w.total * 100) : 0;
        const zone = swingPct > 15 ? 'red' : swingPct > 8 ? 'yellow' : 'green';
        zoneGroups[zone].push(w);
    });
    ['green', 'yellow', 'red'].forEach(zone => {
        const countEl = document.getElementById(`${zone}-count`);
        const wardsEl = document.getElementById(`${zone}-wards`);
        if (countEl) countEl.textContent = `${zoneGroups[zone].length} wards`;
        if (wardsEl) wardsEl.innerHTML = zoneGroups[zone].map(w =>
            `<span class="ward-tag">${w.municipality} W${w.ward}</span>`
        ).join('');
    });

    // Hide vote projection (only for KTM-7)
    const voteProj = document.getElementById('vote-projection-section');
    if (voteProj) voteProj.style.display = 'none';
}

/**
 * Render constituency map with ward-level zone coloring.
 * Tries to load per-constituency ward GeoJSON from data/ward_boundaries/{District}_{Number}.geojson
 * Falls back to constituency-level boundary if ward data unavailable.
 */
async function renderConstituencyMap() {
    const container = document.getElementById('zone-map');
    if (!container || !currentConstituency) return;

    const mapWrap = document.querySelector('.zone-map-container');
    if (mapWrap) mapWrap.style.display = '';

    if (mapInstance) { mapInstance.remove(); mapInstance = null; }

    const dist = currentConstituency.district;
    const num = currentConstituency.number;

    // Build ward -> stats lookup from polling station data
    const wardStats = {};
    if (statsData && statsData.polling_stations) {
        statsData.polling_stations.forEach(s => {
            const key = `${s.municipality}||${s.ward}`;
            if (!wardStats[key]) wardStats[key] = {
                total: 0, male: 0, female: 0, swing: 0, firstTime: 0, stations: 0,
                communities: {}
            };
            const w = wardStats[key];
            w.total += s.total || 0;
            w.male += s.male || 0;
            w.female += s.female || 0;
            w.swing += s.swing_voters || 0;
            w.firstTime += s.first_time || 0;
            w.stations += 1;
            if (s.top_community) {
                Object.entries(s.top_community).forEach(([comm, count]) => {
                    w.communities[comm] = (w.communities[comm] || 0) + count;
                });
            }
        });
    }

    // Get RSP member counts from constituency data
    const rspMembers = statsData?.rsp_members || {};

    const ZONE_COLORS = {
        green: { fill: '#22c55e', border: '#16a34a' },
        yellow: { fill: '#eab308', border: '#ca8a04' },
        red: { fill: '#ef4444', border: '#dc2626' },
        unknown: { fill: '#8b5cf6', border: '#a78bfa' }
    };

    const getZone = (key) => {
        const s = wardStats[key];
        if (!s) return 'unknown';
        const pct = s.total > 0 ? (s.swing / s.total * 100) : 0;
        return pct > 15 ? 'red' : pct > 8 ? 'yellow' : 'green';
    };

    // Try to load ward-level GeoJSON
    let wardGeoJSON = null;
    try {
        const wardRes = await fetch(`data/ward_boundaries/${dist}_${num}.geojson`);
        if (wardRes.ok) wardGeoJSON = await wardRes.json();
    } catch (e) {
        console.warn('Ward boundaries not available:', e);
    }

    // Initialize map
    mapInstance = L.map('zone-map').setView([28.3, 84.1], 7);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '\u00a9 OpenStreetMap', maxZoom: 18
    }).addTo(mapInstance);

    if (wardGeoJSON && wardGeoJSON.features && wardGeoJSON.features.length > 0) {
        // Render ward-level zone-colored map
        const wardLayer = L.geoJSON(wardGeoJSON, {
            style: feature => {
                const key = `${feature.properties.municipality}||${feature.properties.ward}`;
                const zone = getZone(key);
                const colors = ZONE_COLORS[zone];
                return {
                    fillColor: colors.fill,
                    fillOpacity: 0.55,
                    color: colors.border,
                    weight: 2
                };
            },
            onEachFeature: (feature, layer) => {
                const p = feature.properties;
                const key = `${p.municipality}||${p.ward}`;
                const zone = getZone(key);
                const zoneName = zone.charAt(0).toUpperCase() + zone.slice(1);
                const s = wardStats[key] || {};
                const swingPct = s.total > 0 ? (s.swing / s.total * 100).toFixed(1) : '0';
                const rspCount = rspMembers[key] || 0;

                // Top 3 communities
                const topComm = Object.entries(s.communities || {})
                    .sort((a, b) => b[1] - a[1])
                    .slice(0, 3)
                    .map(([name, count]) => `${name} (${count.toLocaleString()})`)
                    .join(', ') || '-';

                const popupContent = `
                    <div style="min-width:220px;font-family:inherit;line-height:1.5">
                        <div style="font-size:14px;font-weight:bold;margin-bottom:6px;border-bottom:2px solid ${ZONE_COLORS[zone].fill};padding-bottom:4px">
                            ${p.municipality} Ward ${p.ward}
                        </div>
                        <div style="display:inline-block;background:${ZONE_COLORS[zone].fill};color:#fff;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:bold;margin-bottom:8px">
                            ${zoneName} Zone
                        </div>
                        <table style="width:100%;font-size:12px;border-collapse:collapse">
                            <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">RSP Members</td>
                                <td style="font-weight:bold;text-align:right">${rspCount.toLocaleString()}</td></tr>
                            <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Total Voters</td>
                                <td style="font-weight:bold;text-align:right">${(s.total || 0).toLocaleString()}</td></tr>
                            <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Male / Female</td>
                                <td style="text-align:right">${(s.male || 0).toLocaleString()} / ${(s.female || 0).toLocaleString()}</td></tr>
                            <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Swing Voters</td>
                                <td style="font-weight:bold;text-align:right;color:${ZONE_COLORS[zone].fill}">${(s.swing || 0).toLocaleString()} (${swingPct}%)</td></tr>
                            <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">First-time Voters</td>
                                <td style="text-align:right">${(s.firstTime || 0).toLocaleString()}</td></tr>
                            <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Polling Stations</td>
                                <td style="text-align:right">${s.stations || 0}</td></tr>
                        </table>
                        <div style="margin-top:6px;font-size:11px;color:#94a3b8">
                            Top Communities: <span style="color:#e2e8f0">${topComm}</span>
                        </div>
                    </div>
                `;
                layer.bindPopup(popupContent, { maxWidth: 300 });
            }
        }).addTo(mapInstance);

        mapInstance.fitBounds(wardLayer.getBounds().pad(0.1));

    } else {
        // Fallback: constituency-level boundary from national GeoJSON
        if (!nationalGeoJSON) {
            try {
                const res = await fetch('data/nepal_constituencies.geojson');
                if (res.ok) nationalGeoJSON = await res.json();
            } catch (e) {
                console.warn('Could not load national GeoJSON:', e);
            }
        }

        if (nationalGeoJSON) {
            const targetFeature = nationalGeoJSON.features.find(f => {
                return f.properties.district === dist && parseInt(f.properties.constituency) === parseInt(num);
            });

            L.geoJSON(nationalGeoJSON, {
                style: feature => {
                    const isTarget = feature === targetFeature;
                    return {
                        fillColor: isTarget ? '#8b5cf6' : '#334155',
                        fillOpacity: isTarget ? 0.5 : 0.1,
                        color: isTarget ? '#a78bfa' : '#475569',
                        weight: isTarget ? 3 : 0.5
                    };
                },
                onEachFeature: (feature, layer) => {
                    const p = feature.properties;
                    layer.bindPopup(`<strong>${p.district}-${p.constituency}</strong><br>Province: ${p.province}`);
                }
            }).addTo(mapInstance);

            if (targetFeature) {
                const targetLayer = L.geoJSON(targetFeature);
                mapInstance.fitBounds(targetLayer.getBounds().pad(0.2));
            }
        } else {
            container.innerHTML = '<p style="color:var(--text-muted);padding:1rem;text-align:center;">Map data unavailable</p>';
            return;
        }
    }

    setTimeout(() => mapInstance.invalidateSize(), 200);
}


let mapInstance = null;
let fullscreenMapInstance = null;

// Store last rendered map config for fullscreen recreation
let lastMapConfig = null;

function openFullscreenMap() {
    const overlay = document.getElementById('fullscreen-map-overlay');
    if (!overlay) return;
    overlay.style.display = 'block';
    document.body.style.overflow = 'hidden';

    // Remove old fullscreen map
    if (fullscreenMapInstance) { fullscreenMapInstance.remove(); fullscreenMapInstance = null; }

    const dist = currentConstituency?.district;
    const num = currentConstituency?.number;

    fullscreenMapInstance = L.map('fullscreen-map').setView([28.3, 84.1], 7);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '\u00a9 OpenStreetMap', maxZoom: 18
    }).addTo(fullscreenMapInstance);

    // Build ward stats
    const wardStats = {};
    if (statsData?.polling_stations) {
        statsData.polling_stations.forEach(s => {
            const key = `${s.municipality}||${s.ward}`;
            if (!wardStats[key]) wardStats[key] = { total: 0, male: 0, female: 0, swing: 0, firstTime: 0, stations: 0, communities: {} };
            const w = wardStats[key];
            w.total += s.total || 0; w.male += s.male || 0; w.female += s.female || 0;
            w.swing += s.swing_voters || 0; w.firstTime += s.first_time || 0; w.stations += 1;
            if (s.top_community) Object.entries(s.top_community).forEach(([c, n]) => { w.communities[c] = (w.communities[c] || 0) + n; });
        });
    }
    const rspMembers = statsData?.rsp_members || {};
    const ZONE_COLORS = {
        green: { fill: '#22c55e', border: '#16a34a' },
        yellow: { fill: '#eab308', border: '#ca8a04' },
        red: { fill: '#ef4444', border: '#dc2626' },
        unknown: { fill: '#8b5cf6', border: '#a78bfa' }
    };
    const getZone = (key) => {
        const s = wardStats[key];
        if (!s) return 'unknown';
        const pct = s.total > 0 ? (s.swing / s.total * 100) : 0;
        return pct > 15 ? 'red' : pct > 8 ? 'yellow' : 'green';
    };

    const addWardLayer = (geojson, isKtm7) => {
        const wardZoneLookup = {};
        if (isKtm7 && zonesData) {
            ['green', 'yellow', 'red'].forEach(zone => {
                (zonesData[zone] || []).forEach(w => {
                    const key = `${(w.municipality || '').toLowerCase()}_${w.ward}`;
                    wardZoneLookup[key] = { zone, ...w };
                    if (!wardZoneLookup[`_${w.ward}`]) wardZoneLookup[`_${w.ward}`] = { zone, ...w };
                });
            });
        }

        const layer = L.geoJSON(geojson, {
            style: feature => {
                let zone;
                if (isKtm7) {
                    const ward = feature.properties?.ward || feature.properties?.WARD_NO;
                    const muni = (feature.properties?.municipality || '').toLowerCase();
                    const info = wardZoneLookup[`${muni}_${ward}`] || wardZoneLookup[`_${ward}`];
                    zone = info?.zone || 'unknown';
                } else {
                    const key = `${feature.properties.municipality}||${feature.properties.ward}`;
                    zone = getZone(key);
                }
                return { fillColor: ZONE_COLORS[zone].fill, fillOpacity: 0.55, color: ZONE_COLORS[zone].border, weight: 2 };
            },
            onEachFeature: (feature, layer) => {
                const p = feature.properties;
                let ward, muniRaw, zone;
                if (isKtm7) {
                    ward = p?.ward || p?.WARD_NO;
                    muniRaw = p?.municipality || '';
                    const muni = muniRaw.toLowerCase();
                    const info = wardZoneLookup[`${muni}_${ward}`] || wardZoneLookup[`_${ward}`];
                    zone = info?.zone || 'unknown';
                } else {
                    ward = p.ward; muniRaw = p.municipality;
                    zone = getZone(`${muniRaw}||${ward}`);
                }
                const zoneName = zone.charAt(0).toUpperCase() + zone.slice(1);
                const wKey = `${muniRaw}||${ward}`;
                const s = wardStats[wKey] || {};
                const swingPct = s.total > 0 ? (s.swing / s.total * 100).toFixed(1) : '0';
                const rspCount = rspMembers[wKey] || 0;
                const topComm = Object.entries(s.communities || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([n, c]) => `${n} (${c.toLocaleString()})`).join(', ') || '-';
                const clr = ZONE_COLORS[zone];
                layer.bindPopup(`
                    <div style="min-width:240px;font-family:inherit;line-height:1.6">
                        <div style="font-size:15px;font-weight:bold;margin-bottom:6px;border-bottom:2px solid ${clr.fill};padding-bottom:4px">
                            ${muniRaw} Ward ${ward}
                        </div>
                        <div style="display:inline-block;background:${clr.fill};color:#fff;padding:2px 10px;border-radius:10px;font-size:12px;font-weight:bold;margin-bottom:8px">
                            ${zoneName} Zone
                        </div>
                        <table style="width:100%;font-size:13px;border-collapse:collapse">
                            <tr><td style="padding:3px 10px 3px 0;color:#94a3b8">RSP Members</td>
                                <td style="font-weight:bold;text-align:right">${rspCount.toLocaleString()}</td></tr>
                            <tr><td style="padding:3px 10px 3px 0;color:#94a3b8">Total Voters</td>
                                <td style="font-weight:bold;text-align:right">${(s.total || 0).toLocaleString()}</td></tr>
                            <tr><td style="padding:3px 10px 3px 0;color:#94a3b8">Male / Female</td>
                                <td style="text-align:right">${(s.male || 0).toLocaleString()} / ${(s.female || 0).toLocaleString()}</td></tr>
                            <tr><td style="padding:3px 10px 3px 0;color:#94a3b8">Swing Voters</td>
                                <td style="font-weight:bold;text-align:right;color:${clr.fill}">${(s.swing || 0).toLocaleString()} (${swingPct}%)</td></tr>
                            <tr><td style="padding:3px 10px 3px 0;color:#94a3b8">First-time Voters</td>
                                <td style="text-align:right">${(s.firstTime || 0).toLocaleString()}</td></tr>
                            <tr><td style="padding:3px 10px 3px 0;color:#94a3b8">Polling Stations</td>
                                <td style="text-align:right">${s.stations || 0}</td></tr>
                        </table>
                        <div style="margin-top:6px;font-size:12px;color:#94a3b8">
                            Top Communities: <span style="color:#e2e8f0">${topComm}</span>
                        </div>
                    </div>
                `, { maxWidth: 320 });
            }
        }).addTo(fullscreenMapInstance);
        fullscreenMapInstance.fitBounds(layer.getBounds().pad(0.05));
    };

    // Determine which GeoJSON to load
    const isKtm7 = dist === 'Kathmandu' && num === 7;
    const geoUrl = isKtm7 ? 'data/ktm7_wards.geojson' : `data/ward_boundaries/${dist}_${num}.geojson`;

    fetch(geoUrl)
        .then(r => { if (!r.ok) throw new Error('Not found'); return r.json(); })
        .then(geojson => addWardLayer(geojson, isKtm7))
        .catch(e => console.warn('Fullscreen map: ward data unavailable', e));

    setTimeout(() => fullscreenMapInstance.invalidateSize(), 300);
}

function closeFullscreenMap() {
    const overlay = document.getElementById('fullscreen-map-overlay');
    if (overlay) overlay.style.display = 'none';
    document.body.style.overflow = '';
    if (fullscreenMapInstance) { fullscreenMapInstance.remove(); fullscreenMapInstance = null; }
}

// Close fullscreen on Escape key
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeFullscreenMap(); });

function renderZoneMap() {
    const container = document.getElementById('zone-map');
    if (!container) return;

    // Show the map container
    const mapWrap = document.querySelector('.zone-map-container');
    if (mapWrap) mapWrap.style.display = '';

    if (mapInstance) { mapInstance.remove(); mapInstance = null; }

    mapInstance = L.map('zone-map').setView([27.72, 85.32], 13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap', maxZoom: 18
    }).addTo(mapInstance);

    // Set map title for KTM-7
    const mapTitle = document.getElementById('zone-map-title');
    if (mapTitle) mapTitle.textContent = 'KTM-7 Ward Map';

    // Build ward-to-zone lookup from green/yellow/red arrays
    const wardZoneLookup = {};
    ['green', 'yellow', 'red'].forEach(zone => {
        (zonesData?.[zone] || []).forEach(w => {
            const key = `${(w.municipality || '').toLowerCase()}_${w.ward}`;
            wardZoneLookup[key] = { zone, ...w };
            if (!wardZoneLookup[`_${w.ward}`]) {
                wardZoneLookup[`_${w.ward}`] = { zone, ...w };
            }
        });
    });

    // Build ward stats from polling stations
    const wardStats = {};
    if (statsData?.polling_stations) {
        statsData.polling_stations.forEach(s => {
            const key = `${s.municipality}||${s.ward}`;
            if (!wardStats[key]) wardStats[key] = { total: 0, male: 0, female: 0, swing: 0, firstTime: 0, stations: 0, communities: {} };
            const w = wardStats[key];
            w.total += s.total || 0; w.male += s.male || 0; w.female += s.female || 0;
            w.swing += s.swing_voters || 0; w.firstTime += s.first_time || 0; w.stations += 1;
            if (s.top_community) Object.entries(s.top_community).forEach(([c, n]) => { w.communities[c] = (w.communities[c] || 0) + n; });
        });
    }
    const rspMembers = statsData?.rsp_members || {};
    const ZONE_CLR = { green: { fill: '#10b981', border: '#059669' }, yellow: { fill: '#f59e0b', border: '#d97706' }, red: { fill: '#ef4444', border: '#dc2626' }, unknown: { fill: '#64748b', border: '#475569' } };

    fetch('data/ktm7_wards.geojson')
        .then(r => r.json())
        .then(geojson => {
            L.geoJSON(geojson, {
                style: feature => {
                    const ward = feature.properties?.ward || feature.properties?.WARD_NO || feature.properties?.Ward_No;
                    const muni = (feature.properties?.municipality || '').toLowerCase();
                    const info = wardZoneLookup[`${muni}_${ward}`] || wardZoneLookup[`_${ward}`];
                    const zone = info?.zone || 'unknown';
                    return { fillColor: ZONE_CLR[zone].fill, fillOpacity: 0.5, color: '#fff', weight: 2 };
                },
                onEachFeature: (feature, layer) => {
                    const ward = feature.properties?.ward || feature.properties?.WARD_NO || feature.properties?.Ward_No;
                    const muniRaw = feature.properties?.municipality || '';
                    const muni = muniRaw.toLowerCase();
                    const info = wardZoneLookup[`${muni}_${ward}`] || wardZoneLookup[`_${ward}`];
                    const zone = info?.zone || 'unknown';
                    const zoneName = zone.charAt(0).toUpperCase() + zone.slice(1);
                    // Try to find ward stats by municipality||ward key
                    const wKey = `${muniRaw}||${ward}`;
                    const s = wardStats[wKey] || {};
                    const swingPct = s.total > 0 ? (s.swing / s.total * 100).toFixed(1) : (info?.swing_voters_pct || '0');
                    const rspCount = rspMembers[wKey] || info?.rsp_members || 0;
                    const topComm = Object.entries(s.communities || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([n, c]) => `${n} (${c.toLocaleString()})`).join(', ') || '-';
                    const clr = ZONE_CLR[zone];
                    layer.bindPopup(`
                        <div style="min-width:220px;font-family:inherit;line-height:1.5">
                            <div style="font-size:14px;font-weight:bold;margin-bottom:6px;border-bottom:2px solid ${clr.fill};padding-bottom:4px">
                                ${muniRaw} Ward ${ward}
                            </div>
                            <div style="display:inline-block;background:${clr.fill};color:#fff;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:bold;margin-bottom:8px">
                                ${zoneName} Zone
                            </div>
                            <table style="width:100%;font-size:12px;border-collapse:collapse">
                                <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">RSP Members</td>
                                    <td style="font-weight:bold;text-align:right">${rspCount.toLocaleString()}</td></tr>
                                <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Total Voters</td>
                                    <td style="font-weight:bold;text-align:right">${(s.total || info?.total_voters || 0).toLocaleString()}</td></tr>
                                <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Male / Female</td>
                                    <td style="text-align:right">${(s.male || 0).toLocaleString()} / ${(s.female || 0).toLocaleString()}</td></tr>
                                <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Swing Voters</td>
                                    <td style="font-weight:bold;text-align:right;color:${clr.fill}">${(s.swing || 0).toLocaleString()} (${swingPct}%)</td></tr>
                                <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">First-time Voters</td>
                                    <td style="text-align:right">${(s.firstTime || 0).toLocaleString()}</td></tr>
                                <tr><td style="padding:2px 8px 2px 0;color:#94a3b8">Polling Stations</td>
                                    <td style="text-align:right">${s.stations || 0}</td></tr>
                            </table>
                            <div style="margin-top:6px;font-size:11px;color:#94a3b8">
                                Top Communities: <span style="color:#e2e8f0">${topComm}</span>
                            </div>
                        </div>
                    `, { maxWidth: 300 });
                }
            }).addTo(mapInstance);
            setTimeout(() => mapInstance.invalidateSize(), 200);
        })
        .catch(e => console.warn('GeoJSON load failed:', e));
}

function renderZoneSummaryCards() {
    if (!zonesData) return;
    ['green', 'yellow', 'red'].forEach(zone => {
        const zoneWards = zonesData[zone] || [];
        const countEl = document.getElementById(`${zone}-count`);
        const wardsEl = document.getElementById(`${zone}-wards`);
        if (countEl) countEl.textContent = `${zoneWards.length} wards`;
        if (wardsEl) wardsEl.innerHTML = zoneWards.map(w => `<span class="ward-tag">${w.municipality} W${w.ward}</span>`).join('');
    });
}

function renderWardAnalysisGrid() {
    if (!zonesData?.all_wards) return;
    const grid = document.getElementById('ward-analysis-grid');
    if (!grid) return;

    const wardsSorted = [...zonesData.all_wards].sort((a, b) => a.ward - b.ward);
    grid.innerHTML = wardsSorted.map(data => `
            <div class="ward-analysis-card ${data.zone}-zone-card reveal">
                <div class="ward-header">
                    <span class="ward-name">${data.municipality || ''} Ward ${data.ward}</span>
                    <span class="zone-badge ${data.zone}">${data.zone?.charAt(0).toUpperCase()}${data.zone?.slice(1) || ''}</span>
                </div>
                <div class="ward-stats">
                    <span>Voters: ${(data.total_voters || 0).toLocaleString()}</span>
                    <span>Swing: ${data.swing_voters_pct || 0}%</span>
                    ${data.rsp_members ? `<span>RSP: ${data.rsp_members.toLocaleString()}</span>` : ''}
                </div>
            </div>
        `).join('');
    observeReveals();
}

function renderVoteProjection(data) {
    if (!data?.all_wards) return;
    const section = document.getElementById('vote-projection-section');
    if (section) section.style.display = '';

    const setEl = (id, val) => { const e = document.getElementById(id); if (e) e.textContent = val; };

    let totalVoters = 0, rspBase = 0, swingV = 0, firstTimeV = 0, youngV = 0, projected = 0;
    const rows = [];

    [...data.all_wards].sort((a, b) => a.ward - b.ward).forEach(w => {
        const tv = w.total_voters || 0;
        const rb = w.rsp_members || 0;
        const sw = Math.round(tv * (w.swing_voters_pct || 0) / 100);
        const ft = Math.round(tv * (w.first_time_voters_pct || 0) / 100);
        const yg = Math.round(tv * (w.young_voters_pct || 0) / 100);
        const proj = rb + Math.round(sw * 0.6) + Math.round(ft * 0.5) + Math.round(yg * 0.3);
        totalVoters += tv; rspBase += rb; swingV += sw; firstTimeV += ft; youngV += yg; projected += proj;
        rows.push(`<tr><td>Ward ${w.ward}</td><td class="zone-${w.zone}">${w.zone?.charAt(0).toUpperCase()}${w.zone?.slice(1) || ''}</td><td>${tv.toLocaleString()}</td><td>${rb.toLocaleString()}</td><td>${sw.toLocaleString()}</td><td>${ft.toLocaleString()}</td><td>${yg.toLocaleString()}</td><td><strong>${proj.toLocaleString()}</strong></td></tr>`);
    });

    setEl('proj-total', projected.toLocaleString());
    setEl('proj-total-voters', totalVoters.toLocaleString());
    setEl('proj-percentage', totalVoters > 0 ? (projected / totalVoters * 100).toFixed(1) : '0');
    setEl('proj-rsp-base', rspBase.toLocaleString());
    setEl('proj-swing', swingV.toLocaleString());
    setEl('proj-firsttime', firstTimeV.toLocaleString());
    setEl('proj-young', youngV.toLocaleString());

    const tbody = document.getElementById('projection-tbody');
    if (tbody) tbody.innerHTML = rows.join('');
}

// ── SWOT ───────────────────────────────────────────────────────
function renderSwotAnalysis() {
    if (swotData && currentConstituency?.district === 'Kathmandu' && currentConstituency?.number === 7) {
        const subtitle = document.getElementById('swot-subtitle');
        if (subtitle) subtitle.textContent = 'Strategic analysis of KTM-7 candidates';
        populateSwotWardFilter();
        renderSwotCandidates('all');
        renderAllCandidatesListKtm7();
    } else {
        renderGenericSwot();
    }
}

function populateSwotWardFilter() {
    const select = document.getElementById('swot-ward-select');
    if (!select || !swotData) return;
    select.innerHTML = '<option value="all">All Wards (Overview)</option>';
    if (swotData.wards) {
        Object.keys(swotData.wards).sort((a, b) => parseInt(a) - parseInt(b)).forEach(w => {
            const opt = document.createElement('option');
            opt.value = w;
            opt.textContent = `Ward ${w}`;
            select.appendChild(opt);
        });
    }
    select.onchange = () => renderSwotCandidates(select.value);
}

function renderSwotCandidates(wardKey) {
    const container = document.getElementById('swot-candidates');
    if (!container || !swotData) return;

    // Get candidates from the candidates array
    let candidates = swotData.candidates || [];
    if (wardKey !== 'all') {
        candidates = candidates.filter(c => {
            const projWards = c.projected_wards || [];
            return projWards.some(pw => pw.includes(`_${wardKey}`)) ||
                c.ward_strategy?.[Object.keys(c.ward_strategy || {}).find(k => k.endsWith(`_${wardKey}`))];
        });
    }

    // Show top candidates with SWOT data
    const sectionLabels = ['strengths', 'weaknesses', 'opportunities', 'threats'];
    const sectionIcons = { strengths: '💪', weaknesses: '⚠️', opportunities: '🚀', threats: '🔴' };

    container.innerHTML = candidates.filter(c => c.swot).map(c => {
        const pc = PARTY_COLORS[c.party] || PARTY_COLORS.default;
        return `
            <div class="swot-card" style="border-left: 3px solid ${pc.color};">
                <div class="swot-card-header" style="background: ${pc.light};">
                    <h3>${c.name} <span style="font-size:0.8em;color:${pc.color};">(${c.party})</span></h3>
                    <p style="font-size:0.75rem;color:var(--text-muted);margin:0.25rem 0 0;">
                        ${c.party_full} • ${c.trend || ''}
                        ${c.win_probability ? ` • Win: ${c.win_probability}%` : ''}
                    </p>
                </div>
                <div class="swot-grid">
                    ${sectionLabels.map(s => `
                        <div class="swot-section ${s}">
                            <h4>${sectionIcons[s]} ${s.charAt(0).toUpperCase() + s.slice(1)}</h4>
                            <ul>${(c.swot[s] || []).map(item => `<li>${item}</li>`).join('')}</ul>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }).join('') || '<p style="color:var(--text-muted);padding:1rem;">No SWOT data available for this selection.</p>';
}

function renderAllCandidatesListKtm7() {
    const container = document.getElementById('swot-all-list');
    const title = document.getElementById('swot-all-title');
    if (!container || !allCandidates2082) return;
    if (title) title.textContent = `All Registered Candidates (${allCandidates2082.length})`;

    container.innerHTML = allCandidates2082.map(c => {
        const pc = PARTY_COLORS[c.party] || PARTY_COLORS.default;
        const photoUrl = c.photo ? `${PHOTO_BASE}${c.photo}` : '';
        return `
            <div class="candidate-card" style="border-left: 3px solid ${pc.color};">
                ${photoUrl ? `<img src="${photoUrl}" alt="${c.name}" class="candidate-photo" onerror="this.style.display='none'">` : ''}
                <div class="candidate-info">
                    <strong>${c.name || 'Unknown'}</strong>
                    <span class="party-tag" style="background:${pc.light};color:${pc.color};">${c.party || 'IND'}</span>
                    ${c.education ? `<span class="candidate-meta">${c.education}</span>` : ''}
                </div>
            </div>
        `;
    }).join('');
}

function renderGenericSwot() {
    const subtitle = document.getElementById('swot-subtitle');
    if (subtitle) subtitle.textContent = 'SWOT data available for Kathmandu-7 only';

    const container = document.getElementById('swot-candidates');
    if (container) {
        container.innerHTML = `
            <div style="text-align:center; padding:3rem; color:var(--text-muted);">
                <i data-lucide="info" style="width:48px;height:48px;margin-bottom:1rem;display:inline-block;"></i>
                <p>Detailed SWOT analysis is currently available for <strong>Kathmandu-7</strong> only.</p>
                <p>Select Kathmandu → Constituency 7 from the dropdown above to view it.</p>
            </div>
        `;
    }

    const allList = document.getElementById('swot-all-list');
    if (allList) allList.innerHTML = '';
    initializeIcons();
}

// ── Scroll-Triggered Reveal Animation Engine ───────────────────
let revealObserver = null;
function observeReveals() {
    if (!revealObserver) {
        revealObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('revealed');
                    revealObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });
    }
    document.querySelectorAll('.reveal:not(.revealed)').forEach(el => {
        revealObserver.observe(el);
    });
}
// Observe on initial load and after dynamic content renders
document.addEventListener('DOMContentLoaded', () => setTimeout(observeReveals, 100));
