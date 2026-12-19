'use strict';

// Pixel-constant symbols over a local, projected OSM background and GTFS tracks.
const mapView = (() => {
  const area = document.querySelector('#map');
  const svg = document.querySelector('#network');
  const ends = Object.values(schedule.destination);
  const destination = [0, 1].map((i) => ends.reduce((sum, p) => sum + p[i], 0) / ends.length);
  const places = [
    ['Coburg', 381, -6108],
    ['Brunswick', -610, -3460],
    ['Northcote', 3603, -3017],
    ['Parkville', -870, -1430],
    ['Fitzroy', 1920, 290],
    ['Docklands', -2050, 1880],
    ['Melbourne', -510, 1610, 'city'],
    ['Kew', 6453, 373],
    ['Richmond', 3620, 2280],
    ['Hawthorn', 6300, 2570],
    ['Camberwell', 10039, 4269],
    ['Port Melbourne', -3220, 3730],
    ['South Yarra', 3300, 3760],
    ['Toorak', 5071, 4460],
    ['Glen Iris', 9300, 6040],
    ['Malvern', 6606, 6100],
    ['Prahran', 3120, 5800],
    ['St Kilda', 1290, 7090],
    ['Caulfield', 5841, 9760],
    ['Brighton', 3100, 12010],
    ['Carnegie', 8440, 10364],
    ['Elwood', 2010, 8730],
    ['Port Phillip Bay', -1690, 8240, 'water'],
    ['South Melbourne', -865, 3410],
    ['Albert Park', 470, 5150, 'park'],
    ['Yarra River', 1950, 2285, 'water river'],
    ['Carlton', 1100, -715],
    ['Southbank', -210, 2630],
    ['Windsor', 3380, 6480],
    ['Collingwood', 2690, 50],
  ];
  let cx = 0,
    cy = 0,
    scale = 0,
    w = 0,
    h = 0,
    raf = 0,
    phase = 0,
    length = 0,
    started = 0,
    playing = false;
  const pixel = ([x, y]) => [(x - cx) * scale + w / 2, (y - cy) * scale + h / 2];
  const pos = ([x, y]) => `left:${x}px;top:${y}px`;
  const size = () => {
    w = area.clientWidth;
    h = area.clientHeight;
  };
  const compact = () => w < 630;
  function reset() {
    size();
    if (!w) {
      scale = 0;
      return;
    }
    scale = Math.min((h - (compact() ? 122 : 160)) / 9100, w / (compact() ? 8000 : 11200));
    cx = compact() ? 1930 : 2860;
    cy = compact() ? 4140 : 3990;
    update();
  }
  function fit() {
    size();
    cx = 3925;
    cy = 3300;
    scale = Math.min((h - (compact() ? 124 : 184)) / 19400, (w - 100) / 10100);
    update();
  }
  function zoom(factor, x = w / 2, y = h / 2) {
    const min = Math.min((h - 125) / 19500, (w - 85) / 10300);
    const next = Math.min(1, Math.max(min, scale * factor));
    cx += (x - w / 2) * (1 / scale - 1 / next);
    cy += (y - h / 2) * (1 / scale - 1 / next);
    scale = next;
    update();
  }
  function ensureVisible(s) {
    if (!w || !scale) return;
    let [x, y] = pixel(s.point);
    if (x < 33 || x > w - 43 || y < (compact() ? 52 : 82) || y > h - (compact() ? 64 : 84)) {
      [cx, cy] = s.point;
      update();
    }
  }
  function detail(s) {
    // Spread the affected platforms out so neighbouring stops are selectable.
    scale = Math.max(scale, 0.16);
    [cx, cy] = s.point;
    update();
  }
  function shape(status) {
    if (status === 'on_time') return '<circle r="5"/>';
    if (status === 'late') return '<path d="M-5.7 4.7 0-5.9 5.7 4.7Z"/>';
    if (status === 'no_service')
      return '<rect x="-5" y="-5" width="10" height="10" rx="1.5"/><path d="M-2 0H2" stroke-width="1.6"/>';
    return '<path d="M-6 0 0-6 6 0 0 6Z"/>';
  }
  function marker(s) {
    const r = result(s),
      lost = state.removed && loss(s),
      picked = s.id === state.id;
    const scaleMark = Math.min(1.28, Math.max(compact() ? 0.56 : 0.66, Math.sqrt(scale * 15)));
    const label = escapeText(`${s.name} · ${names()[r.status]} ${short(r.arrival)}`);
    return `<g role="button" tabindex="${picked ? 0 : -1}" aria-label="${label}" data-stop="${s.id}" data-status="${r.status}" class="marker ${r.status} ${lost ? 'loss' : ''} ${picked ? 'selected' : ''}"
      transform="translate(${pixel(s.point)}) scale(${picked ? 1.34 : scaleMark})">
      <circle r="9" class="hit"/>
      ${lost ? '<circle r="8.5" class="halo"/>' : ''}
      ${picked ? '<circle r="12" class="glow"/><circle r="8.5" class="rim"/>' : ''}
      ${shape(r.status)}
    </g>`;
  }
  function line(points) {
    return (
      'M' +
      points
        .map((p) =>
          pixel(p)
            .map((n) => n.toFixed(1))
            .join(','),
        )
        .join('L')
    );
  }
  function highlight(stop) {
    const r = result(stop);
    if (!r.trip_id) return '';
    const pts = schedule.tracks[r.shape_id];
    // All selected trips in this extract have a verified nearby shape vertex.
    let nearest = Infinity,
      index = 0;
    pts.forEach(([x, y], i) => {
      const dist = Math.hypot(x - stop.point[0], y - stop.point[1]);
      if (dist < nearest) {
        index = i;
        nearest = dist;
      }
    });
    return line(pts.slice(index));
  }
  function labels() {
    const [sx, sy] = pixel(current().point);
    const [dx, dy] = pixel(destination);
    const occupied = [];
    const markers = stops.map((s) => pixel(s.point));
    const html = [];
    for (let [name, x, y, cls = ''] of places) {
      const point = pixel([x, y]);
      let [px, py] = point;
      const radius = (cls === 'city' ? (compact() ? 4 : 6) : compact() ? 3 : 4) * name.length;
      if (compact() && cls === 'city') point[0] = px -= 32;
      if (
        compact() &&
        !cls &&
        (scale < 0.015 ||
          ![
            'Brunswick',
            'Fitzroy',
            'Richmond',
            'Prahran',
            'St Kilda',
            'Caulfield',
            'Docklands',
            'South Yarra',
          ].includes(name))
      )
        continue;
      if (px < radius || px > w - radius || py < 12 || py > h - 20) continue;
      if (
        (Math.abs(px - sx) < radius + 175 && Math.abs(py - sy) < (compact() ? 24 : 45)) ||
        (Math.abs(px - dx) < radius + 178 && Math.abs(py - dy) < (compact() ? 24 : 34))
      )
        continue;
      if (compact() && py < 43) continue;
      // Leave room around boarding markers. Shift the text a little or omit it.
      const offset = [0, -17, 17, -29, 29].find(
        (d) =>
          !markers.some(
            ([mx, my]) =>
              Math.abs(px - mx) < radius + 6 && Math.abs(py + d - my) < (compact() ? 10 : 15),
          ),
      );
      if (offset === undefined) continue;
      point[1] = py += offset;
      if (occupied.some(([a, b, c]) => Math.abs(a - px) < radius + c && Math.abs(b - py) < 26)) continue;
      occupied.push([px, py, radius]);
      html.push(`<span class="place ${cls}" style="${pos(point)}">${name}</span>`);
    }
    $('#labels').innerHTML = html.join('');
    const s = current(),
      r = result(s);
    const collide = Math.abs(sy - dy) < 70;
    const left = (compact() || sx > w - 265) && sx > (compact() ? 176 : 245);
    const destLeft = (dx > w - 206 || (collide && !left)) && dx > 176;
    $('#pins').innerHTML = `
      <div class="university ${destLeft ? 'reverse' : ''}" style="${pos([dx, dy])}"><i>${icon('graduation-cap', 20)}</i>
          <strong>${T('Melbourne University', '墨尔本大学')}</strong></div>
      <button class="callout ${left ? 'reverse' : ''}" data-act="evidence" style="${pos([sx, sy])}">
        <b>${stopName(s)}</b><span class="${r.status}">${r.trip_id ? short(r.arrival) : names()[r.status]}</span></button>
      <i id="vehicle" hidden>${icon('tram-front', 16)}</i>`;
  }
  function update() {
    if (area.parentElement.hidden) return;
    if (!scale && area.clientWidth) return reset();
    if (!scale) return;
    size();
    cx = Math.max(-6400, Math.min(13600, cx));
    cy = Math.max(-7500, Math.min(14700, cy));
    const ground = $('#ground');
    ground.style.cssText = `${pos(pixel([-15000, -12000]))};width:${35000 * scale}px;height:${34500 * scale}px`;
    const tracks = Object.values(schedule.tracks).map(line).join('');
    const trip = highlight(current());
    const order = (s) => (s.id === state.id ? 2 : state.removed && loss(s) ? 1 : 0);
    svg.innerHTML = `<path class="case" d="${tracks}"/><path class="rail" d="${tracks}"/>
      ${trip ? `<path class="back" d="${trip}"/><path id="ride" d="${trip}"/>` : ''}
      ${[...stops]
        .sort((a, b) => order(a) - order(b))
        .map(marker)
        .join('')}`;
    labels();
    length = $('#ride')?.getTotalLength() || 0;
    if (playing || phase) vehicle();
    $('#hint').hidden = true;
  }
  function vehicle() {
    const path = $('#ride');
    if (!path) return;
    const { x, y } = path.getPointAtLength(phase * length);
    const tram = $('#vehicle');
    tram.hidden = false;
    tram.style.cssText = pos([x, y]);
  }
  function stop(rewind = true) {
    cancelAnimationFrame(raf);
    playing = false;
    if (rewind) phase = 0;
    if ($('#vehicle') && rewind) $('#vehicle').hidden = true;
    if ($('[data-act=play]')) drawPlayButton();
  }
  function tick(now) {
    phase = Math.min(1, (now - started) / 11500);
    vehicle();
    if (phase === 1) stop();
    else raf = requestAnimationFrame(tick);
  }
  function play() {
    if (playing) return stop(false);
    if (!length) return;
    const [x, y] = pixel(destination),
      [u, v] = pixel(current().point);
    if ([x, u].some((a) => a < 30 || a > w - 30) || [y, v].some((a) => a < 62 || a > h - 65)) fit();
    started = performance.now() - phase * 11500;
    playing = true;
    drawPlayButton();
    raf = requestAnimationFrame(tick);
  }

  const pointers = new Map();
  let origin,
    dragged = false,
    pointed;
  const span = () => {
    const [a, b] = pointers.values();
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  area.addEventListener('pointerdown', (event) => {
    if (event.target.closest('button') || event.button !== 0) return;
    const { pointerId, clientX: x, clientY: y } = event;
    if (!pointers.size) {
      origin = { x, y };
      dragged = false;
      pointed = event.target.closest('[data-stop]')?.dataset.stop;
    } else dragged = true;
    pointers.set(pointerId, { x, y });
    area.setPointerCapture(pointerId);
  });
  area.addEventListener('pointermove', (event) => {
    const { pointerId, clientX: x, clientY: y } = event,
      prev = pointers.get(pointerId);
    if (prev) {
      const distance = pointers.size === 2 ? span() : 0;
      if (!dragged && Math.hypot(x - origin.x, y - origin.y) < 5) return;
      pointers.set(pointerId, { x, y });
      dragged = true;
      if (distance > 0) {
        const [a, b] = pointers.values(),
          rect = area.getBoundingClientRect();
        zoom(span() / distance, (a.x + b.x) / 2 - rect.left, (a.y + b.y) / 2 - rect.top);
      } else {
        cx -= (x - prev.x) / scale;
        cy -= (y - prev.y) / scale;
        update();
      }
      return;
    }
    const stop = event.target.closest('[data-stop]')?.dataset.stop;
    const hint = $('#hint');
    hint.hidden = !stop || stop === state.id || event.pointerType === 'touch';
    if (!hint.hidden) {
      const s = stops.find((v) => v.id === stop),
        r = result(s);
      const [u, v] = pixel(s.point);
      hint.textContent = `${s.name} · ${names()[r.status]} ${short(r.arrival)}`;
      hint.style.cssText = pos([Math.max(130, Math.min(w - 130, u)), Math.max(67, v - 14)]);
    }
  });
  area.addEventListener('pointerleave', () => ($('#hint').hidden = true));
  area.addEventListener('pointercancel', (e) => {
    pointers.delete(e.pointerId);
    dragged = true;
  });
  area.addEventListener('pointerup', (e) => {
    if (!pointers.has(e.pointerId)) return;
    pointers.delete(e.pointerId);
    if (!dragged && pointed) {
      const s = stops.find((v) => v.id === pointed);
      if (s.id === state.id) dialog('evidence');
      else selectStop(s);
    }
  });
  area.addEventListener(
    'wheel',
    (e) => {
      if (e.ctrlKey || !compact()) {
        e.preventDefault();
        const rect = area.getBoundingClientRect();
        zoom(Math.exp(-e.deltaY * 0.002), e.clientX - rect.left, e.clientY - rect.top);
      }
    },
    { passive: false },
  );
  area.addEventListener('keydown', (e) => {
    if (['Enter', ' '].includes(e.key) && e.target.closest('[data-stop]')) {
      e.preventDefault();
      dialog('evidence');
    }
    if (e.key === '+' || e.key === '=') zoom(1.45);
    if (e.key === '-') zoom(1 / 1.45);
    if (!e.key.startsWith('Arrow')) return;
    e.preventDefault();
    cx += (((e.key === 'ArrowRight') - (e.key === 'ArrowLeft')) * 70) / scale;
    cy += (((e.key === 'ArrowDown') - (e.key === 'ArrowUp')) * 70) / scale;
    update();
    area.focus({ preventScroll: true });
  });
  new ResizeObserver(() => {
    if (!area.clientWidth || !area.clientHeight) return;
    if (!scale || area.clientWidth !== w || Math.abs(area.clientHeight - h) > 60) reset();
    else if (area.clientHeight !== h) update();
  }).observe(area);
  return {
    reset,
    fit,
    zoom,
    detail,
    update,
    ensureVisible,
    play,
    stop,
    get playing() {
      return playing;
    },
  };
})();
