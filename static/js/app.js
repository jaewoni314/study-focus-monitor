const STATES = {
    focused:    { label: '집중',      sub: '공부하고 있어요' },
    rest:       { label: '휴식',      sub: '책이나 노트북이 보이지 않아요' },
    distracted: { label: '스마트폰 사용', sub: '스마트폰을 내려놓으세요' },
    absent:     { label: '자리 비움',  sub: '자리에 사람이 없어요' }
};
const RANGE = { distance: [30, 50], temperature: [20, 23], humidity: [40, 60] };
const SCALE = { distance: [0, 100], temperature: [10, 40], humidity: [0, 100] };

const $ = s => document.querySelectorAll(s);
const setText = (key, v) => $(`[data-text="${key}"]`).forEach(el => { el.textContent = v; });
const css = name => getComputedStyle(document.body).getPropertyValue(name).trim();
const pct = (key, v) => {
    const [lo, hi] = SCALE[key];
    return Math.min(100, Math.max(0, (v - lo) / (hi - lo) * 100));
};
const clock = s => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;

function advice(key, v) {
    const [lo, hi] = RANGE[key];
    if (key === 'distance') {
        if (v > 100) return '자리 비움';
        return v < lo ? '뒤로 가세요' : v > hi ? '앞으로 오세요' : '적정 거리';
    }
    return v < lo ? '낮음' : v > hi ? '높음' : '적정';
}

// 게이지의 적정 범위 표시
$('[data-gauge]').forEach(el => {
    const key = el.dataset.gauge;
    el.innerHTML = '<i class="zone"></i><i class="mark"></i>';
    el.querySelector('.zone').style.left = pct(key, RANGE[key][0]) + '%';
    el.querySelector('.zone').style.width = pct(key, RANGE[key][1]) - pct(key, RANGE[key][0]) + '%';
});

// 적정 범위를 배경 띠로 그리는 Chart.js 플러그인
const band = {
    id: 'band',
    beforeDatasetsDraw(c, _, o) {
        const { ctx, chartArea: a, scales: { y } } = c;
        ctx.fillStyle = css('--zone');
        ctx.fillRect(a.left, y.getPixelForValue(o.hi), a.width, y.getPixelForValue(o.lo) - y.getPixelForValue(o.hi));
    }
};
const charts = {};
$('canvas[data-chart]').forEach(cv => {
    const key = cv.dataset.chart, [lo, hi] = RANGE[key], [min, max] = SCALE[key];
    const tick = { color: css('--muted'), font: { family: css('--font'), size: 11 } };
    charts[key] = new Chart(cv, {
        type: 'line',
        data: { labels: [], datasets: [{ data: [], borderColor: css('--ink'), borderWidth: 1.5, pointRadius: 0, tension: 0 }] },
        options: {
            responsive: true, maintainAspectRatio: false, animation: false,
            plugins: { legend: { display: false }, band: { lo, hi } },
            scales: {
                x: { grid: { display: false }, border: { color: css('--line') }, ticks: { ...tick, maxTicksLimit: 3, maxRotation: 0 } },
                y: { min, max, grid: { color: css('--line') }, border: { display: false }, ticks: { ...tick, maxTicksLimit: 4 } }
            }
        },
        plugins: [band]
    });
});

function render(d) {
    const st = STATES[d.status] || STATES.absent;
    document.body.dataset.status = d.status;
    setText('status', st.label);
    setText('status-sub', st.sub);
    setText('focus-time', clock(d.focus_time));
    setText('absent-time', clock(d.absent_time));
    setText('distraction-count', d.distraction_count);

    for (const key of ['distance', 'temperature', 'humidity']) {
        const v = d[key], failed = key === 'distance' && v >= 999;   // 999는 초음파 측정 실패 값
        const [lo, hi] = RANGE[key];
        setText(key, failed ? '--' : v.toFixed(1));
        setText(key + '-advice', failed ? '측정 안 됨' : advice(key, v));
        $(`[data-item="${key}"]`).forEach(el => el.classList.toggle('off', failed || v < lo || v > hi));
        $(`[data-gauge="${key}"] .mark`).forEach(el => {
            el.hidden = failed;
            el.style.left = pct(key, v) + '%';
        });
    }
    for (const [k, on] of Object.entries(d.objects)) {
        $(`[data-object="${k}"]`).forEach(el => el.classList.toggle('on', on));
    }
    const now = new Date().toTimeString().slice(0, 8);
    for (const [key, c] of Object.entries(charts)) {
        if (c.data.labels.length >= 20) { c.data.labels.shift(); c.data.datasets[0].data.shift(); }
        c.data.labels.push(now);
        c.data.datasets[0].data.push(d[key]);
        c.update('none');
    }
}

function update() {
    fetch('/api/status')
        .then(r => r.json())
        .then(d => { document.body.classList.remove('offline'); render(d); })
        .catch(() => document.body.classList.add('offline'));
}

const video = document.getElementById('video');
video.onerror = () => setTimeout(() => { video.src = video.src.split('?')[0] + '?t=' + Date.now(); }, 1000);

update();
setInterval(update, 1000);
