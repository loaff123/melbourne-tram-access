'use strict';

const $ = (selector) => document.querySelector(selector);
const { stops, routes } = schedule;
const defaults = {
  id: '19115',
  route: 'aus:vic:vic-03-3:',
  removed: false,
  list: false,
  search: '',
  filter: 'all',
};
const state = { ...defaults, zh: false };
const T = (en, zh) => (state.zh ? zh : en);
const icon = (name, size = 18) =>
  `<svg aria-hidden="true" class="icon" width="${size}" height="${size}"><use href="#i-${name}"/></svg>`;
const escapeText = (text) =>
  String(text)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
const source = 'https://github.com/loaff123/melbourne-tram-access';
const external = (url, label) =>
  `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`;
const csvLink = () =>
  `<a href="./platforms.csv" class="csv" download>${icon('download', 16)}${T('Download CSV', '下载 CSV')}</a>`;
const keyNames = ['on_time', 'late', 'no_service', 'uncertain'];
const names = () => ({
  on_time: T('On time', '准时'),
  late: T('Late', '迟到'),
  no_service: T('No direct service', '无直达车'),
  uncertain: T('Insufficient data', '数据不足'),
  lost: T('Lost on-time trip', '失去准时班次'),
});
const statusIcon = (key) => `<i aria-hidden="true" class="symbol ${key}"></i>`;
const statusTag = (status) =>
  `<span class="status ${status}">${statusIcon(status)}${names()[status]}</span>`;
const current = () => stops.find((s) => s.id === state.id);
const alternative = (s) => s.without[state.route] || s.base;
const result = (s) => (state.removed ? alternative(s) : s.base);
const loss = (s) => s.base.status === 'on_time' && alternative(s).status !== 'on_time';
const changes = () => stops.filter(loss);
const target = () => routes[state.route].number;
const routeName = (n) => T('Route ' + n, n + ' 路');
const short = (time) => (time ? time.slice(0, 5) : '—');
const mins = (seconds) => seconds / 60 + T(' min', ' 分钟');
const routePill = (n) => `<span class="route-pill">${icon('tram-front', 14)} ${n}</span>`;
const stopName = (s) => escapeText(s.name.split(/[/#]/)[0].trim());
const statusCount = (key, fn = result) => stops.filter((s) => fn(s).status === key).length;
const initialCount = statusCount('on_time');
const dateLabel = () => T('Wed, 3 Mar 2027', '2027 年 3 月 3 日 周三');
const stopMeta = (s) => {
  const number = s.name.split('#')[1];
  const road = s.name.split('#')[0].split('/').slice(1).join('/').trim();
  return [number && T('Stop ' + number, number + ' 号站'), escapeText(road)].filter(Boolean).join(' · ');
};

function renderHeader() {
  document.documentElement.lang = T('en', 'zh-Hans');
  document.title = T('Melbourne trams · University access', '墨尔本电车 · 大学通勤');
  $('#header').innerHTML = `
    <div class="brand"><img width="38" height="38" alt="" src="./logo.svg">${T('Melbourne trams', '墨尔本电车')}</div>
    <div class="date">${icon('calendar-days', 17)}${dateLabel()}<span>${T('Melbourne time', '墨尔本时间')}</span></div>
    <nav>
      <button data-act="about" aria-label="${T('How it works', '使用说明')}">${icon('info', 17)}<span>${T('How it works', '使用说明')}</span></button>
      ${external(source, icon('github', 18) + `<span>${T('Source', '源码')} ${icon('arrow-up-right', 14)}</span><span class="sr">GitHub</span>`)}
      <div class="lang"><button lang="en" data-act="en" aria-pressed="${!state.zh}">EN</button><button lang="zh-Hans" data-act="zh" aria-pressed="${state.zh}">中文</button></div>
    </nav>`;
}

function renderOverview() {
  const count = statusCount('on_time');
  const newlyLate = stops.filter((s) => loss(s) && result(s).status === 'late').length;
  const newlyGone = stops.filter(
    (s) => s.base.status !== 'no_service' && result(s).status === 'no_service',
  ).length;
  const n = target();
  const active = state.removed;
  $('#overview').innerHTML = `
    <div class="mobile-date">${dateLabel()} · ${T('Melbourne time', '墨尔本时间')}</div>
    <h1>${T('Which stops still get you to class by <em>08:45?</em>', '从哪些车站出发，能在 <em>08:45</em> 准时到校？')}</h1>
    <div class="goal">${icon('clock-3', 17)} ${T('08:00 start', '08:00 到站')} ${icon('arrow-right', 16)} ${icon('graduation-cap', 19)} ${T('Melbourne University', '墨尔本大学')}</div>
    <div class="summary">
      <div class="total"><strong id="count">${count}</strong><span>/</span> ${stops.length}</div>
      <div class="metric">${active ? T('platforms still on time', '个站台仍可准时到达') : T('platforms on time', '个站台可准时到达')}</div>
      <div class="scenario">${active ? T(`${initialCount - count} fewer · Simulated`, `减少 ${initialCount - count} 个 · 模拟`) : T(`All ${Object.keys(routes).length} routes · Scheduled`, `全部 ${Object.keys(routes).length} 条线路 · 时刻表`)}</div>
    </div>
    <div class="actions">
      <label class="dropdown">${icon('tram-front', 18)} ${routeName(n)} ${icon('chevron-down', 16)}
        <select id="route" aria-label="${T('Route to remove', '选择停运线路')}">
          ${Object.entries(routes)
            .map(
              ([k, v]) =>
                `<option value="${k}" ${k === state.route ? 'selected' : ''}>${routeName(v.number)} · ${escapeText(v.name)}</option>`,
            )
            .join('')}
        </select>
      </label>
      <button id="remove" data-act="remove" class="primary" aria-pressed="${active}">${icon(active ? 'circle-plus' : 'circle-minus', 18)} ${active ? T('Restore route ' + n, '恢复 ' + n + ' 路') : T('Remove one route', '移除一条线路')}</button>
    </div>
    ${active ? `<div class="impact">${T(`<b>${newlyLate}</b> newly late · <b>${newlyGone}</b> lost service · <b>${statusCount('uncertain')}</b> uncertain`, `<b>${newlyLate}</b> 个新增迟到 · <b>${newlyGone}</b> 个失去直达车 · <b>${statusCount('uncertain')}</b> 个不确定`)}</div>` : ''}`;
}

function timeline(r) {
  if (!r.trip_id)
    return `<p class="empty">${r.status === 'uncertain' ? T('Missing times or a frequency service may affect this trip.', '缺失的时间或按频率发车的班次可能影响此行程。') : T('No direct tram leaves this platform for the university from 08:00 to 10:00.', '08:00 至 10:00，此站台没有直达大学的电车。')}</p>`;
  return `<div class="timeline">
    <div class="times"><span>08:00</span><span>${short(r.departure)}</span><span>${short(r.arrival)}</span></div>
    <div class="track"><i></i><i></i><i></i></div>
    <div class="captions"><span>${T('Start', '到站')}</span><span>${T('Board', '上车')} ${routePill(routes[r.route_id].number)}</span><span>${T('Arrive', '到达')}</span></div>
    <div class="duration">${icon('timer', 16)} ${T('Wait ', '候车 ')}${mins(r.wait_s)}<span></span>${icon('tram-front', 16)} ${T('Ride ', '乘车 ')}${mins(r.ride_s)}</div>
  </div>`;
}

function renderSelection() {
  const s = current(),
    r = result(s),
    changed = changes().length;
  $('#selection').innerHTML = `
    <div class="selection-head"><span>${icon('map-pin', 16)}${T('Selected platform', '已选站台')}</span>
      <button data-act="next" ${!changed ? 'disabled' : ''}>${changed ? T('Next change', '下一个变化') : T('No on-time losses', '无准时班次损失')} ${icon('arrow-right', 15)}</button>
    </div>
    <div class="stop-title"><div><h2 id="stop-name">${stopName(s)}</h2><div class="meta">${stopMeta(s)}</div></div>${statusTag(r.status)}</div>
    ${timeline(r)}
    ${state.removed ? `<div class="old">${T('Original', '原班次')} ${journey(s.base)} ${s.base === r ? T(' · Unchanged', ' · 不变') : ''}</div>` : ''}
    <div class="tools"><button data-act="evidence">${icon('list', 17)} ${T('Compare trips', '对比班次')} ${icon('chevron-right', 15)}</button>
    <button data-act="play" ${r.trip_id ? '' : 'disabled'}></button></div>
    <div class="note">${T('Scheduled direct trams only. Walk to class excluded.', '仅含计划直达电车，不含步行到教室的时间。')}</div>`;
  drawPlayButton();
}
function journey(r) {
  return r.trip_id
    ? `${routePill(routes[r.route_id].number)} ${short(r.departure)} → ${short(r.arrival)}`
    : names()[r.status];
}
function drawPlayButton() {
  const button = $('[data-act="play"]');
  button.innerHTML = mapView.playing
    ? icon('pause', 15) + T('Pause', '暂停')
    : icon('play', 15) + T('Play trip', '播放行程');
}

function renderModes() {
  $('#mode').innerHTML = `<div class="switch">
    <button data-act="map" aria-pressed="${!state.list}">${icon('map', 17)}${T('Map', '地图')}</button>
    <button data-act="list" aria-pressed="${state.list}">${icon('list', 17)}${T('Stop list', '车站列表')}</button>
    </div><button class="reset" data-act="reset">${icon('rotate-ccw', 16)}${T('Reset', '重置')}</button>`;
  $('#map-area').hidden = state.list;
  $('#list').hidden = !state.list;
  if (state.list) return renderList();
  $('#zoom').innerHTML = [
    ['in', 'plus', 'Zoom in', '放大'],
    ['out', 'minus', 'Zoom out', '缩小'],
    ['fit', 'scan', 'Fit all platforms', '显示全部站台'],
  ]
    .map(
      ([k, i, en, cn]) =>
        `<button data-act="${k}" title="${T(en, cn)}" aria-label="${T(en, cn)}">${icon(i, 19)}</button>`,
    )
    .join('');
  $('#legend').innerHTML = [...keyNames, ...(state.removed ? ['lost'] : [])]
    .map(
      (k) =>
        `<span data-status="${k}">${statusIcon(k)}${names()[k]} <b>${k === 'lost' ? changes().length : statusCount(k)}</b></span>`,
    )
    .join('');
  $('#credit').innerHTML =
    `${external('https://opendata.transport.vic.gov.au/dataset/gtfs-schedule', 'Transport Victoria')} · ${external('https://creativecommons.org/licenses/by/4.0/', 'CC BY 4.0')} &nbsp; ${external('https://www.openstreetmap.org/copyright', '© OpenStreetMap contributors')}`;
  $('#map').setAttribute(
    'aria-label',
    T(
      'Platform map. Arrow keys pan. Use + and − to zoom. Use the stop list for all platforms.',
      '站台地图。方向键移动，加减键缩放。可在车站列表中查看所有站台。',
    ),
  );
  mapView.update();
}

function renderList() {
  const label = T('Search by stop, street or ID', '搜索车站、街道或编号');
  $('#list').innerHTML = `
    <div class="list-row"><h2>${T('Boarding platforms', '上车站台')}</h2>${csvLink()}</div>
    <div class="filters"><label>${icon('search', 17)}<input id="search" type="search" value="${escapeText(state.search)}" aria-label="${label}" placeholder="${label}"></label>
      <select aria-label="${T('Filter stops', '筛选车站')}" id="filter">
        ${Object.entries({
          all: T('All platforms', '全部站台'),
          lost: names().lost,
          changed: T('Trip changed', '班次有变化'),
          ...names(),
        })
          .map(([k, v]) => `<option value="${k}" ${state.filter === k ? 'selected' : ''}>${v}</option>`)
          .join('')}
      </select>
    </div>
    <div class="columns"><span id="found"></span><span>${T('Scheduled', '时刻表')}</span><span>${T('Without ', '移除 ')}${routeName(target())}</span></div>
    <div id="rows"></div>`;
  fillRows(true);
}
function fillRows(scroll = false) {
  const match = (s) => {
    if (!s.name.toLowerCase().includes(state.search.toLowerCase()) && !s.id.includes(state.search))
      return false;
    if (state.filter === 'all') return true;
    if (state.filter === 'changed') return alternative(s) !== s.base;
    if (state.filter === 'lost') return loss(s);
    return result(s).status === state.filter;
  };
  const filtered = stops.filter(match);
  $('#found').textContent = T(filtered.length + ' platforms', filtered.length + ' 个站台');
  const cell = (r) => `<span class="cell">${journey(r)} ${r.trip_id ? statusTag(r.status) : ''}</span>`;
  $('#rows').innerHTML =
    filtered
      .map(
        (s) => `<button class="row ${s.id === state.id ? 'chosen' : ''}" data-stop="${s.id}">
    <span>${state.removed && loss(s) ? statusIcon('lost') : ''}<b>${stopName(s)}</b><small>${stopMeta(s)} · ID ${s.id}</small></span>
    ${cell(s.base)}${cell(alternative(s))}
  </button>`,
      )
      .join('') || `<p class="empty">${T('No platforms match.', '无匹配的站台。')}</p>`;
  const chosen = $('#rows .chosen');
  if (chosen && scroll)
    $('#rows').scrollTop = chosen.offsetTop - $('#rows').clientHeight / 2 + chosen.clientHeight / 2;
}

function evidenceCard(label, r) {
  const trip = r.trip_id
    ? `<p class="ride">${journey(r)}</p>
    <p>${T('Wait ', '候车 ')}${mins(r.wait_s)} · ${T('Ride ', '乘车 ')}${mins(r.ride_s)} · ${T('Total ', '共 ')}${mins(r.wait_s + r.ride_s)}</p>
    <details><summary>${T('Timetable evidence', '时刻表依据')}</summary>
      <dl>
      <dt>trip_id</dt><dd>${r.trip_id}</dd>
      <dt>route_id</dt><dd>${r.route_id}</dd>
      <dt>service_id</dt><dd>${r.service_id} · ${r.service_date}</dd>
      <dt>stop_id</dt><dd>${state.id} → ${r.destination_id}</dd>
      <dt>stop_sequence</dt><dd>${r.sequence} → ${r.destination_sequence}</dd>
      <dt>shape_id</dt><dd>${r.shape_id}</dd>
      </dl>
    </details>`
    : timeline(r);
  return `<section class="evidence"><div class="list-row"><b>${label}</b>${statusTag(r.status)}</div>
    ${trip}${r.gaps ? `<p>${T('Coverage gaps', '数据缺口')} · ${r.gaps}</p>` : ''}</section>`;
}
function dialog(which) {
  const d = $('#dialog'),
    s = current();
  const about = which === 'about';
  const body = about
    ? `
    <h3>${T('Start on the platform at 08:00', '08:00 到达上车站台')}</h3>
    <p>${T('Choose a marker or a row in the stop list. We check all direct departures from 08:00 through 10:00 on Wednesday 3 March 2027, Melbourne time. The first arrival at Melbourne University/Swanston St, stop 1, wins. Arrival by 08:45:00 counts, including waiting.', '点选地图标记或车站列表中的一行。按墨尔本当地时间，检查 2027 年 3 月 3 日星期三 08:00 至 10:00 发车的全部直达电车，取最早到达墨尔本大学 Swanston St 1 号站的班次。计入候车时间，08:45:00 或之前到达即为准时。')}</p>
    <h3>${T('Remove one route', '模拟单条线路停运')}</h3>
    <p>${T('The default removes Route 3 to show where Route 16 can still take you to the university. Switch routes to repeat the check on the same 279 platforms. Pink rings mark lost on-time trips. Next change cycles through those platforms. A platform can lose service even if it was already late.', '默认移除 3 路，以查看 16 路能否替代。可切换其他线路，在同样的 279 个站台上重新比较。粉色圆环标示失去准时班次的站台，点击“下一个变化”可逐个查看。原本迟到的站台也可能失去直达车。')}</p>
    <h3>${T('What the numbers mean', '如何理解数字')}</h3>
    <p>${T('The baseline measures a cached timetable. A route removal is simulated. The start and deadline are assumptions. There are no live delays, transfers, or walks to class in this comparison. Playback illustrates the path at an accelerated, constant speed.', '基准结果来自缓存的时刻表。线路停运为模拟情景，出发与上课时间是假设值。不含实时延误、换乘或步行至教室的时间。动画以加速匀速演示路线。')}</p>
    <details><summary>${T('Platforms, gaps and map controls', '站台、数据缺口与地图操作')}</summary>
      <p>${T('The sample includes each distinct boarding stop ID upstream of a university drop-off on a scheduled tram that day. The two destination platforms (19696 and 19489) are excluded. No direct service means no eligible departure in the window. Missing times or unsupported frequency services can leave the answer uncertain.', '样本包括当日有车可直达大学的所有上游站台，按站台编号去重，排除终点 19696 和 19489。无直达车表示在时间窗口内没有可用班次。缺失时间或不支持的按频率发车服务可能使结果无法确定。')}</p>
      <p>${T('The map uses GTFS paths. Drag to pan, use + and − to zoom, or focus the map and use the arrow keys. The square button fits every platform. All stops are also available by keyboard in the list.', '地图采用 GTFS 线路。拖动平移，使用加减键缩放，也可聚焦地图后使用方向键。方框按钮可显示所有站台。也可使用键盘在列表中选择任意车站。')}</p>
    </details>
    <p class="attribution">${T('Adapted from', '数据改编自')} ${external('https://opendata.transport.vic.gov.au/dataset/gtfs-schedule', 'Transport Victoria GTFS Schedule')} · Department of Transport and Planning, Victoria · 2026-12-19 · ${external('https://creativecommons.org/licenses/by/4.0/', 'CC BY 4.0')}. ${T('The tram calendar extends beyond the advertised 30 days. Service may change.', '电车时刻表超过标注的 30 天范围，实际服务可能调整。')} ${external('https://www.openstreetmap.org/copyright', '© OpenStreetMap contributors')} · ODbL.</p>`
    : `<p>${stopMeta(s)} · ID ${s.id}</p>
      ${evidenceCard(T('All routes', '全部线路'), s.base)}
      ${evidenceCard(T('Without route ', '移除线路 ') + target() + T(' · Simulated', ' · 模拟'), alternative(s))}
      <p>${T('Arrivals at Melbourne University, stop 1. Waiting starts at 08:00.', '到达墨尔本大学 1 号站的时间。08:00 开始候车。')}</p>`;
  d.innerHTML = `<div class="dialog-head"><h2 id="dialog-title">${about ? T('How it works', '使用说明') : stopName(s)}</h2><button data-act="close" aria-label="${T('Close', '关闭')}">${icon('x', 22)}</button></div>
    ${body}
    <div class="dialog-foot">${csvLink()} ${about ? '' : `<button class="primary" data-act="${state.list ? 'map' : 'list'}">${state.list ? T('Show on map', '地图定位') : T('View in list', '在列表中查看')} ${icon('arrow-right', 15)}</button>`}</div>`;
  d.showModal();
  d.scrollTop = 0;
}

function render({ focus, fit = false } = {}) {
  renderHeader();
  renderOverview();
  renderSelection();
  renderModes();
  if (fit) mapView.ensureVisible(current());
  if (focus) $(focus)?.focus({ preventScroll: true });
  $('#announce').textContent =
    `${statusCount('on_time')} / ${stops.length} ${names().on_time}. ${current().name} · ${names()[result(current()).status]} ${short(result(current()).arrival)}`;
}

function selectStop(s) {
  mapView.stop();
  state.id = s.id;
  renderSelection();
  $('#announce').textContent = `${s.name} · ${names()[result(s).status]} ${short(result(s).arrival)}`;
  if (state.list) {
    $('#rows .chosen')?.classList.remove('chosen');
    $('#rows [data-stop="' + s.id + '"]')?.classList.add('chosen');
    dialog('evidence');
  } else {
    mapView.update();
    mapView.ensureVisible(s);
  }
}

function pickChange() {
  const affected = changes();
  const pool = affected.length ? affected : stops.filter((s) => s.without[state.route]);
  if (pool.length && !pool.some((s) => s.id === state.id)) state.id = pool[0].id;
}

document.addEventListener('click', (e) => {
  const stop = e.target.closest('#rows [data-stop]');
  if (stop) return selectStop(stops.find((s) => s.id === stop.dataset.stop));
  const action = e.target.closest('[data-act]')?.dataset.act;
  if (!action) return;
  const d = $('#dialog');
  if (action === 'evidence' || action === 'about') return dialog(action);
  if (d.open) d.close();
  if (action === 'close') return;
  if (action === 'in' || action === 'out') return mapView.zoom(action === 'in' ? 1.45 : 1 / 1.45);
  if (action === 'fit') return mapView.fit();
  if (action === 'play') {
    if (state.list) {
      state.list = false;
      renderModes();
    }
    return mapView.play();
  }
  if (action === 'zh' || action === 'en') {
    const scroll = $('#rows')?.scrollTop;
    state.zh = action === 'zh';
    render({ focus: '[data-act="' + action + '"]' });
    if (scroll !== undefined) $('#rows').scrollTop = scroll;
    return;
  }
  mapView.stop();
  if (action === 'remove') {
    state.removed = !state.removed;
    if (state.removed && !state.list) pickChange();
  }
  if (action === 'next') {
    state.removed = true;
    const affected = changes();
    state.id = affected[(affected.findIndex((s) => s.id === state.id) + 1) % affected.length].id;
    state.filter = 'all';
    state.search = '';
  }
  if (action === 'reset') {
    Object.assign(state, defaults);
    mapView.reset();
  }
  if (action === 'list') {
    state.list = true;
    state.search = '';
    state.filter = 'all';
  }
  if (action === 'map') state.list = false;
  render({ focus: '[data-act="' + action + '"]', fit: !state.list });
  if (action === 'next' && !state.list) mapView.detail(current());
  if (action === 'reset') window.scrollTo(0, 0);
});
document.addEventListener('change', (e) => {
  if (e.target.id === 'route') {
    mapView.stop();
    state.route = e.target.value;
    if (state.removed) pickChange();
    render({ focus: '#route', fit: !state.list });
  }
  if (e.target.id === 'filter') {
    state.filter = e.target.value;
    fillRows();
  }
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'search') {
    state.search = e.target.value.trim();
    fillRows();
  }
});
// Register the map observer only once its UI callbacks and state exist.
const mapView = createMapView();
render();
