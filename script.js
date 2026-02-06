let rugbyData = [];
let currentCategory = "";

async function init() {
    try {
        let rootData;

        // Intentar usar rugbyAppData precargado (sin necesidad de servidor)
        if (typeof rugbyAppData !== 'undefined') {
            rootData = rugbyAppData;
        } else {
            // Fallback a fetch si data.js no está cargado
            const response = await fetch('data.json');
            rootData = await response.json();
        }

        rugbyData = rootData.categories || [];

        // Mostrar marca de tiempo de última actualización
        const existingTs = document.querySelector('.last-updated');
        if (rootData.last_updated && !existingTs) {
            const header = document.querySelector('header');
            const timestamp = document.createElement('p');
            timestamp.className = 'last-updated fade-in';
            timestamp.innerHTML = `Última actualización: <span>${rootData.last_updated}</span>`;
            header.appendChild(timestamp);
        }

        // Por defecto la primera categoría si está disponible
        if (rugbyData.length > 0) {
            setupSwitcher();
            switchCategory(rugbyData[0].category);
        }
    } catch (error) {
        console.error("Error cargando datos:", error);
        document.getElementById('main-content').innerHTML = `
            <div class="card fade-in">
                <p>Error al cargar los datos. Asegúrate de que el scraper se haya ejecutado y data.js / data.json existan.</p>
                <p style="font-size: 0.9rem; margin-top: 1rem; color: var(--text-secondary);">
                    Sugerencia: Si abres localmente, haz doble clic en index.html después de ejecutar el scraper.
                </p>
            </div>
        `;
    }
}

function setupSwitcher() {
    const switcher = document.getElementById('category-switcher');
    switcher.innerHTML = '';

    rugbyData.forEach(cat => {
        const btn = document.createElement('button');
        btn.className = 'category-btn';
        btn.innerText = cat.category.split(' - ')[0]; // Nombre simplificado
        btn.onclick = () => switchCategory(cat.category);
        btn.id = `btn-${cat.category.replace(/\s+/g, '-')}`;
        switcher.appendChild(btn);
    });
}

function switchCategory(catName) {
    currentCategory = catName;
    const data = rugbyData.find(c => c.category === catName);

    // Actualizar botones
    document.querySelectorAll('.category-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    const activeBtn = document.getElementById(`btn-${catName.replace(/\s+/g, '-')}`);
    if (activeBtn) activeBtn.classList.add('active');

    renderDashboard(data);
}

function renderDashboard(data) {
    renderNextMatch(data.next_match);
    renderResults(data.results);
    renderStandings(data.standings);
}

function renderNextMatch(match) {
    const container = document.getElementById('next-match-content');
    if (!match) {
        container.innerHTML = '<p>No se encontraron partidos programados.</p>';
        return;
    }

    container.innerHTML = `
        <div class="next-match-details fade-in">
            <div class="subtitle">Próximo Partido</div>
            <div class="next-match-teams">${match.local} vs ${match.visitor}</div>
            <div class="next-match-meta">
                <div class="meta-item">📅 ${match.date} @ ${match.time}</div>
                <div class="meta-item">📍 ${match.location || 'Ubicación por confirmar'}</div>
            </div>
            ${match.score ? `<div class="res-score" style="margin-top: 1rem; width: auto; display: inline-block;">${match.score}</div>` : ''}
        </div>
    `;
}

function renderResults(results) {
    const container = document.getElementById('results-list');
    container.innerHTML = '';

    if (results.length === 0) {
        container.innerHTML = '<p>No se encontraron resultados recientes para esta categoría.</p>';
        return;
    }

    results.forEach((res, index) => {
        const item = document.createElement('div');
        item.className = 'result-item fade-in';
        item.style.animationDelay = `${index * 0.1}s`;

        item.innerHTML = `
            <div class="res-date">${res.date}</div>
            <div class="res-team home">${res.local}</div>
            <div class="res-score">${res.score}</div>
            <div class="res-team">${res.visitor}</div>
        `;
        container.appendChild(item);
    });
}

function renderStandings(standings) {
    const container = document.getElementById('standings-content');
    if (!standings || standings.length === 0) {
        container.innerHTML = '<p>Información de la tabla no disponible.</p>';
        return;
    }

    let html = `
        <table class="standings-table fade-in">
            <thead>
                <tr>
                    <th class="pos-col">#</th>
                    <th>Equipo</th>
                    <th>PJ</th>
                    <th>PG</th>
                    <th class="pts-col">Pts</th>
                </tr>
            </thead>
            <tbody>
    `;

    standings.forEach(row => {
        const isHighlight = row.team.includes("Torrelodones") || row.team.includes("Arquitectura");
        html += `
            <tr class="${isHighlight ? 'highlight' : ''}">
                <td class="pos-col">${row.pos}</td>
                <td>${row.team}</td>
                <td>${row.played}</td>
                <td>${row.won}</td>
                <td class="pts-col">${row.points}</td>
            </tr>
        `;
    });

    html += '</tbody></table>';
    container.innerHTML = html;
}

// Iniciar
document.addEventListener('DOMContentLoaded', init);
