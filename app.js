const el = id => document.getElementById(id);
let currentDay = null;

async function meta() {
  const data = await (await fetch('/api/meta')).json();
  const r = data.results;
  el('flags').textContent = r.flagged_hours;
  el('testhours').textContent = r.test_hours.toLocaleString('en-US');
  el('avoid').textContent = r.avoidable_kwh;
  el('s-mae').textContent = r.mae_kw.toFixed(3);
  el('s-base').textContent = r.baseline_lag168_mae_kw.toFixed(3);
  el('s-r2').textContent = r.r2.toFixed(3);
  el('s-improve').textContent = r.mae_improvement_pct.toFixed(1) + '%';

  const days = el('days');
  days.innerHTML = '';
  data.days.slice(0, 40).forEach((d, i) => {
    const b = document.createElement('button');
    b.textContent = d.date + ' · ' + d.flags;
    b.addEventListener('click', () => {
      [...days.children].forEach(c => c.classList.remove('on'));
      b.classList.add('on');
      showDay(d.date);
    });
    days.appendChild(b);
    if (i === 0) { b.classList.add('on'); showDay(d.date); }
  });
}

function drawChart(day) {
  const W = 900, H = 260, pad = { t: 14, r: 10, b: 26, l: 34 };
  const max = Math.max(...day.hours.map(h => Math.max(h.actual, h.pred))) * 1.12;
  const x = i => pad.l + (W - pad.l - pad.r) * (i / 23);
  const y = v => H - pad.b - (H - pad.t - pad.b) * (v / max);
  const path = key => day.hours.map((h, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(h[key]).toFixed(1)}`).join(' ');

  const grid = [0, 0.25, 0.5, 0.75, 1].map(f => {
    const yy = y(max * f);
    return `<line x1="${pad.l}" x2="${W - pad.r}" y1="${yy}" y2="${yy}" stroke="rgba(18,32,25,.09)" stroke-width="1"/>
            <text x="${pad.l - 8}" y="${yy + 4}" font-size="10" fill="#6C7A72" text-anchor="end">${(max * f).toFixed(1)}</text>`;
  }).join('');

  const labels = day.hours.filter(h => h.hour % 6 === 0)
    .map(h => `<text x="${x(h.hour)}" y="${H - 8}" font-size="10" fill="#6C7A72" text-anchor="middle">${h.label}</text>`).join('');

  const flags = day.hours.filter(h => h.flag)
    .map(h => `<circle cx="${x(h.hour)}" cy="${y(h.actual)}" r="4.5" fill="#D98A2B"/>`).join('');

  el('chart').innerHTML = `<svg viewBox="0 0 ${W} ${H}">
    ${grid}
    <path d="${path('pred')}" fill="none" stroke="#6C7A72" stroke-opacity=".55" stroke-width="1.6" stroke-dasharray="4 4"/>
    <path d="${path('actual')}" fill="none" stroke="#1E6F5C" stroke-width="2.2" stroke-linejoin="round"/>
    ${flags}${labels}
  </svg>`;
}

async function showDay(date) {
  currentDay = date;
  const day = await (await fetch('/api/day?date=' + date)).json();
  el('daytitle').textContent = date;
  drawChart(day);
  const flagged = day.hours.filter(h => h.flag);
  el('dayflags').innerHTML = flagged.length ? flagged.map(h => `
    <li><span class="h">${h.label}</span>
        <span class="w">${h.actual.toFixed(2)} ك.و مقابل توقع ${h.pred.toFixed(2)} — ${h.why}</span>
        <span class="g">+${h.gap.toFixed(2)}</span></li>`).join('')
    : '<li class="empty">اليوم ده ما فيهوش ساعة فوق الحد</li>';
}

async function loadTop() {
  const data = await (await fetch('/api/top')).json();
  el('topflags').innerHTML = data.rows.map(r => `
    <li><span class="h">${r.date}<br>${r.label}</span>
        <span class="w">${r.actual.toFixed(2)} ك.و مقابل توقع ${r.pred.toFixed(2)} — ${r.why}</span>
        <span class="g">+${r.gap.toFixed(2)}</span></li>`).join('');
}

meta();
loadTop();
