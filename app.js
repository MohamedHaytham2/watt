const el = id => document.getElementById(id);
let currentDay = null;
let lang = 'en';
let lastDay = null;
let lastTop = null;
let lastMeta = null;

const T = {
  en: {
    title: 'Watt · the house, hour by hour',
    brand: 'Watt',
    tagline: 'The house hour by hour, and the hours that waste power',
    src: 'UCI data · one house · 2 million minute readings',
    kicker: 'Suspicious hours in 2010',
    hours: 'hours',
    sub_a: 'above the forecast by more than 3x the spread, out of',
    sub_b: 'hours in the year. The extra energy in them is',
    kwh: 'kWh.',
    daytitle: 'Pick a day',
    l_actual: 'consumption', l_pred: 'forecast', l_flag: 'suspicious hour',
    day_flags_title: 'Suspicious hours that day',
    top_title: 'The 8 biggest gaps in the year',
    pick_day: 'Pick a day above',
    s_mae: 'MAE, kW', s_base: 'baseline (same hour last week)', s_improve: 'better than the baseline',
    footer: 'Code from scratch · UCI Individual household electric power consumption · MH©2027',
    vs: 'kW against a forecast of', none: 'No hour over the line that day'
  },
  ar: {
    title: 'واط · استهلاك البيت ساعة بساعة',
    brand: 'واط',
    tagline: 'استهلاك البيت ساعة بساعة، والساعات اللي فيها هدر',
    src: 'بيانات UCI · بيت واحد · ٢ مليون قراءة دقيقة',
    kicker: 'الساعات المشتبه فيها في ٢٠١٠',
    hours: 'ساعة',
    sub_a: 'فوق التوقع بفرق أكبر من ٣ أضعاف التشتت، من',
    sub_b: 'ساعة في السنة. الطاقة الزيادة فيها',
    kwh: 'ك.و.س.',
    daytitle: 'اختار يوم',
    l_actual: 'الاستهلاك', l_pred: 'التوقع', l_flag: 'ساعة مشتبه فيها',
    day_flags_title: 'الساعات المشتبه فيها في اليوم ده',
    top_title: 'أكبر ٨ فروق في السنة',
    pick_day: 'اختار يوم من فوق',
    s_mae: 'MAE ك.و', s_base: 'خط الأساس (نفس الساعة الأسبوع اللي فات)', s_improve: 'تحسّن عن خط الأساس',
    footer: 'الكود من الصفر · UCI Individual household electric power consumption · MH©2027',
    vs: 'ك.و مقابل توقع', none: 'اليوم ده ما فيهوش ساعة فوق الحد'
  }
};

function t(k) { return (T[lang] && T[lang][k]) || T.en[k] || k; }

function applyLang(next) {
  lang = next === 'ar' ? 'ar' : 'en';
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  document.title = t('title');
  document.querySelectorAll('[data-i18n]').forEach(x => { x.textContent = t(x.getAttribute('data-i18n')); });
  document.querySelectorAll('.langs button').forEach(b => b.classList.toggle('on', b.dataset.lang === lang));
  if (lastDay) { paintDay(lastDay); drawChart(lastDay); }
  if (lastTop) paintTop(lastTop);
}


async function meta() {
  const data = await (await fetch('/api/meta')).json();
  lastMeta = data;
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
    .map(h => `<text x="${x(h.hour)}" y="${H - 8}" font-size="10" fill="#6C7A72" text-anchor="middle">${lang === 'en' ? (h.label_en || h.label) : h.label}</text>`).join('');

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
  lastDay = day;
  el('daytitle').textContent = date;
  drawChart(day);
  paintDay(day);
}

function paintDay(day) {
  const flagged = day.hours.filter(h => h.flag);
  el('dayflags').innerHTML = flagged.length ? flagged.map(h => `
    <li><span class="h">${lang === 'en' ? (h.label_en || h.label) : h.label}</span>
        <span class="w">${h.actual.toFixed(2)} ${t('vs')} ${h.pred.toFixed(2)} — ${lang === 'en' ? (h.why_en || h.why) : h.why}</span>
        <span class="g">+${h.gap.toFixed(2)}</span></li>`).join('')
    : '<li class="empty">' + t('none') + '</li>';
}

async function loadTop() {
  const data = await (await fetch('/api/top')).json();
  lastTop = data;
  paintTop(data);
}

function paintTop(data) {
  el('topflags').innerHTML = data.rows.map(r => `
    <li><span class="h">${r.date}<br>${lang === 'en' ? (r.label_en || r.label) : r.label}</span>
        <span class="w">${r.actual.toFixed(2)} ${t('vs')} ${r.pred.toFixed(2)} — ${lang === 'en' ? (r.why_en || r.why) : r.why}</span>
        <span class="g">+${r.gap.toFixed(2)}</span></li>`).join('');
}

document.querySelectorAll('.langs button').forEach(b => b.addEventListener('click', () => applyLang(b.dataset.lang)));

applyLang('en');
meta();
loadTop();
