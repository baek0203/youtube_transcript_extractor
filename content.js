(function () {
  'use strict';

  const SERVER = 'http://localhost:5555';
  let segments = [];
  let showKorean = false;
  let lastVideoId = null;
  let currentIdx = -1;

  function getVideoId() {
    return new URLSearchParams(location.search).get('v');
  }

  function init() {
    const videoId = getVideoId();
    if (!videoId || videoId === lastVideoId) return;
    lastVideoId = videoId;
    currentIdx = -1;

    waitForSidebar().then(() => {
      createPanel();
      loadTranscript(videoId);
      startSync();
    });
  }

  function waitForSidebar() {
    return new Promise(resolve => {
      const timer = setInterval(() => {
        const related = document.querySelector('#related');
        if (related) {
          clearInterval(timer);
          resolve();
        }
      }, 300);
    });
  }

  function createPanel() {
    if (document.getElementById('ai-transcript-panel')) return;

    const panel = document.createElement('div');
    panel.id = 'ai-transcript-panel';
    panel.innerHTML = `
      <div class="ai-header">
        <span>📜 AI Transcript</span>
        <div>
          <button id="ai-translate" title="번역">🌐</button>
          <button id="ai-copy" title="복사">📋</button>
        </div>
      </div>
      <div id="ai-scroll" class="ai-scroll">
        <div class="ai-loading">로딩 중...</div>
      </div>
    `;

    const related = document.querySelector('#related');
    related.parentElement.insertBefore(panel, related);

    document.getElementById('ai-translate').onclick = toggleTranslate;
    document.getElementById('ai-copy').onclick = copyAll;
  }

  async function loadTranscript(videoId, translate = false) {
    const scroll = document.getElementById('ai-scroll');
    if (scroll) scroll.innerHTML = '<div class="ai-loading">로딩 중...</div>';

    try {
      const res = await fetch(`${SERVER}/transcript?v=${videoId}${translate ? '&translate=true' : ''}`);
      const data = await res.json();
      segments = data.segments || [];

      if (segments.length === 0) {
        scroll.innerHTML = '<div class="ai-loading">자막 없음</div>';
      } else {
        renderAll();
      }
    } catch (e) {
      console.error('Transcript error:', e);
      if (scroll) scroll.innerHTML = '<div class="ai-loading">서버 연결 실패<br><small>python -B server.py 실행 필요</small></div>';
    }
  }

  async function toggleTranslate() {
    const btn = document.getElementById('ai-translate');

    // 번역 데이터 없으면 백그라운드에서 가져오기
    if (segments.length && !segments[0].text_ko) {
      btn.textContent = '⏳';
      btn.disabled = true;

      try {
        const res = await fetch(`${SERVER}/transcript?v=${lastVideoId}&translate=true`);
        const data = await res.json();
        if (data.segments) {
          segments = data.segments;
        }
      } catch (e) {
        console.error('Translation error:', e);
      }

      btn.textContent = '🌐';
      btn.disabled = false;
    }

    // 토글
    showKorean = !showKorean;
    btn.style.background = showKorean ? '#3ea6ff' : '';
    renderAll();
  }

  function renderAll() {
    const scroll = document.getElementById('ai-scroll');
    if (!scroll || !segments.length) return;

    scroll.innerHTML = segments.map((s, i) => `
      <div class="ai-seg" data-idx="${i}">
        <span class="ai-time">${fmt(s.start)} - ${fmt(s.end)}</span>
        <div class="ai-text">${showKorean ? (s.text_ko || s.text) : s.text}</div>
      </div>
    `).join('');

    scroll.querySelectorAll('.ai-seg').forEach(el => {
      el.onclick = () => {
        const idx = parseInt(el.dataset.idx);
        document.querySelector('video').currentTime = segments[idx].start;
      };
    });
  }

  function startSync() {
    setInterval(() => {
      const video = document.querySelector('video');
      if (!video || !segments.length) return;

      const t = video.currentTime;
      const idx = segments.findIndex(s => t >= s.start && t < s.end);

      if (idx >= 0 && idx !== currentIdx) {
        currentIdx = idx;
        highlightCurrent(idx);
      }
    }, 300);
  }

  function highlightCurrent(idx) {
    const scroll = document.getElementById('ai-scroll');
    if (!scroll) return;

    scroll.querySelectorAll('.ai-seg').forEach((el, i) => {
      if (i === idx) {
        el.classList.add('active');
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      } else {
        el.classList.remove('active');
      }
    });
  }

  function fmt(sec) {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  }

  function copyAll() {
    const btn = document.getElementById('ai-copy');
    const txt = segments.map(s =>
      `[${fmt(s.start)}] ${showKorean ? (s.text_ko || s.text) : s.text}`
    ).join('\n\n');

    navigator.clipboard.writeText(txt).then(() => {
      btn.textContent = '✓';
      setTimeout(() => btn.textContent = '📋', 1500);
    });
  }

  let lastUrl = location.href;
  new MutationObserver(() => {
    if (location.href !== lastUrl) {
      lastUrl = location.href;
      lastVideoId = null;
      setTimeout(init, 1500);
    }
  }).observe(document, { subtree: true, childList: true });

  setTimeout(init, 2000);
})();
