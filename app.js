/* ── State ──────────────────────────────────────────── */
let currentJobId = null;
let pollTimer = null;
let nClips = 5;
let clipDur = 60;

/* ── DOM refs ───────────────────────────────────────── */
const urlInput   = document.getElementById('youtube-url');
const btnAnalyze = document.getElementById('btn-analyze');
const btnStart   = document.getElementById('btn-start');
const optPanel   = document.getElementById('options-panel');
const progSec    = document.getElementById('progress-section');
const resSec     = document.getElementById('results-section');
const clipsGrid  = document.getElementById('clips-grid');
const clipCount  = document.getElementById('clip-count');
const progressBar= document.getElementById('progress-bar');
const stageText  = document.getElementById('stage-text');
const pctText    = document.getElementById('pct-text');
const vidInfo    = document.getElementById('vid-info');
const vidThumb   = document.getElementById('vid-thumb');
const vidTitle   = document.getElementById('vid-title');
const vidDur     = document.getElementById('vid-duration');
const histList   = document.getElementById('history-list');
const stepsEls   = document.querySelectorAll('.ps');

/* ── Steppers ───────────────────────────────────────── */
document.querySelectorAll('.step-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.target;
    const delta  = parseInt(btn.dataset.delta);
    if (target === 'n_clips') {
      nClips = Math.min(10, Math.max(1, nClips + delta));
      document.getElementById('n_clips-val').textContent = nClips;
    } else if (target === 'clip_dur') {
      clipDur = Math.min(180, Math.max(15, clipDur + delta));
      document.getElementById('clip_dur-val').textContent = clipDur;
    }
  });
});

/* ── Analyze button: validate & show options ────────── */
btnAnalyze.addEventListener('click', () => {
  const url = urlInput.value.trim();
  if (!isValidYtUrl(url)) {
    shake(urlInput.parentElement);
    return;
  }
  btnStart.style.display = 'flex';
  btnStart.classList.add('fade-in');
});

urlInput.addEventListener('keydown', e => {
  if (e.key === 'Enter') btnAnalyze.click();
});

/* ── Start processing ───────────────────────────────── */
btnStart.addEventListener('click', async () => {
  const url = urlInput.value.trim();
  if (!isValidYtUrl(url)) return;

  const options = {
    n_clips: nClips,
    clip_duration: clipDur,
    vertical: document.getElementById('opt-vertical').checked,
    subtitle: document.getElementById('opt-subtitle').checked,
  };

  btnStart.disabled = true;
  btnStart.innerHTML = '<span style="opacity:.5">⏳ Memulai...</span>';

  try {
    const res = await fetch('/api/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, options }),
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    currentJobId = data.job_id;
    showProgress();
    pollStatus(data.job_id);
  } catch (err) {
    alert('Gagal memulai proses: ' + err.message);
    btnStart.disabled = false;
    btnStart.innerHTML = '<span class="btn-icon">✂</span> Mulai Proses';
  }
});

/* ── Poll job status ────────────────────────────────── */
function pollStatus(jobId) {
  clearInterval(pollTimer);
  pollTimer = setInterval(async () => {
    try {
      const res = await fetch(`/api/status/${jobId}`);
      const job = await res.json();
      updateProgress(job);
      loadHistory();
      if (job.status === 'done' || job.status === 'error') {
        clearInterval(pollTimer);
      }
    } catch (_) {}
  }, 1200);
}

/* ── UI updaters ────────────────────────────────────── */
function updateProgress(job) {
  const pct = job.progress || 0;
  progressBar.style.width = pct + '%';
  pctText.textContent = pct + '%';
  stageText.textContent = job.stage || '';

  if (job.video_title) {
    vidInfo.style.display = 'flex';
    vidTitle.textContent = job.video_title;
    vidDur.textContent = job.video_duration
      ? '⏱ ' + fmtSeconds(job.video_duration)
      : '';
    if (job.thumbnail) vidThumb.src = job.thumbnail;
  }

  // Steps indicator
  updateSteps(pct);

  // Show clips as they come
  if (job.clips && job.clips.length > 0) {
    renderClips(job.clips);
  }

  if (job.status === 'done') {
    stageText.textContent = '✅ Semua clip berhasil dibuat!';
    progressBar.style.background = 'linear-gradient(90deg, #4ade80, #22d3ee)';
    btnStart.disabled = false;
    btnStart.innerHTML = '<span class="btn-icon">✂</span> Buat Lagi';
    markAllStepsDone();
  }

  if (job.status === 'error') {
    stageText.textContent = '❌ ' + (job.error || 'Terjadi kesalahan');
    progressBar.style.background = '#f87171';
    btnStart.disabled = false;
    btnStart.innerHTML = '<span class="btn-icon">✂</span> Coba Lagi';
  }
}

function updateSteps(pct) {
  const thresholds = {
    download: 15, audio: 35, transcribe: 50, detect: 65, cut: 90, done: 100
  };
  stepsEls.forEach(el => {
    const key = el.dataset.step;
    const threshold = thresholds[key];
    if (pct >= threshold) {
      el.classList.remove('active');
      el.classList.add('done');
    } else if (pct >= threshold - 25) {
      el.classList.add('active');
      el.classList.remove('done');
    } else {
      el.classList.remove('active', 'done');
    }
  });
}

function markAllStepsDone() {
  stepsEls.forEach(el => { el.classList.remove('active'); el.classList.add('done'); });
}

function renderClips(clips) {
  resSec.style.display = 'block';
  clipCount.textContent = clips.length;
  clipsGrid.innerHTML = '';

  clips.forEach(clip => {
    const maxScore = Math.max(...clips.map(c => c.score), 1);
    const scorePct = Math.min(100, Math.round((clip.score / maxScore) * 100));
    const card = document.createElement('div');
    card.className = 'clip-card';
    card.innerHTML = `
      <div class="clip-top">
        <div class="clip-num">${clip.index}</div>
        <div class="clip-title">${clip.title}</div>
      </div>
      <div class="clip-meta">
        <div class="clip-stat"><span>Durasi</span><span>${clip.duration}s</span></div>
        <div class="clip-stat"><span>Mulai</span><span>${fmtSeconds(clip.start)}</span></div>
        <div class="clip-stat"><span>Selesai</span><span>${fmtSeconds(clip.end)}</span></div>
        <div class="clip-stat"><span>Skor AI</span><span>${clip.score}</span></div>
        <div class="score-bar"><div class="score-fill" style="width:${scorePct}%"></div></div>
        ${clip.reason ? `<div class="clip-reason">💡 ${clip.reason}</div>` : ''}
      </div>
      <div class="clip-actions">
        <a href="/api/download/${currentJobId}/${clip.filename}" class="dl-btn" download>⬇ Download</a>
        <button onclick="previewClip('${clip.url}')">▶ Preview</button>
      </div>
    `;
    clipsGrid.appendChild(card);
  });

  document.getElementById('btn-download-all').onclick = () => {
    clips.forEach((clip, i) => {
      setTimeout(() => {
        const a = document.createElement('a');
        a.href = `/api/download/${currentJobId}/${clip.filename}`;
        a.download = clip.filename;
        a.click();
      }, i * 600);
    });
  };
}

/* ── Progress section visibility ────────────────────── */
function showProgress() {
  progSec.style.display = 'block';
  resSec.style.display = 'none';
  clipsGrid.innerHTML = '';
  progSec.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ── Preview clip in a simple modal ────────────────── */
function previewClip(url) {
  const existing = document.getElementById('preview-modal');
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = 'preview-modal';
  modal.style.cssText = `
    position:fixed;inset:0;background:#000000cc;z-index:9000;
    display:flex;align-items:center;justify-content:center;
  `;
  modal.innerHTML = `
    <div style="position:relative;max-width:400px;width:90%">
      <button onclick="this.closest('#preview-modal').remove()"
        style="position:absolute;top:-36px;right:0;background:none;border:none;
               color:#fff;font-size:22px;cursor:pointer;">✕</button>
      <video src="${url}" controls autoplay
        style="width:100%;border-radius:12px;"></video>
    </div>
  `;
  modal.addEventListener('click', e => { if (e.target === modal) modal.remove(); });
  document.body.appendChild(modal);
}

/* ── History ────────────────────────────────────────── */
async function loadHistory() {
  try {
    const res = await fetch('/api/jobs');
    const jobs = await res.json();
    histList.innerHTML = '';
    [...jobs].reverse().forEach(job => {
      const item = document.createElement('div');
      item.className = 'history-item';
      item.innerHTML = `
        <div class="h-status ${job.status}"></div>
        <div class="h-title">${job.video_title || job.url.slice(0, 50) + '...'}</div>
        <div class="h-meta">${job.clips.length} clip · ${job.status}</div>
      `;
      item.addEventListener('click', () => {
        if (job.clips.length > 0) {
          currentJobId = job.job_id;
          renderClips(job.clips);
          resSec.style.display = 'block';
          resSec.scrollIntoView({ behavior: 'smooth' });
        }
      });
      histList.appendChild(item);
    });
  } catch (_) {}
}

/* ── Utilities ──────────────────────────────────────── */
function isValidYtUrl(url) {
  return /^https?:\/\/(www\.)?(youtube\.com|youtu\.be)\/.+/.test(url);
}

function fmtSeconds(s) {
  if (!s) return '0:00';
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${sec.toString().padStart(2, '0')}`;
}

function shake(el) {
  el.style.animation = 'none';
  el.offsetHeight;
  el.style.animation = 'shake .4s';
  el.addEventListener('animationend', () => { el.style.animation = ''; }, { once: true });
}

/* ── Init ───────────────────────────────────────────── */
loadHistory();
setInterval(loadHistory, 5000);

// Shake CSS
const s = document.createElement('style');
s.textContent = `
  @keyframes shake {
    0%,100%{transform:translateX(0)}
    20%{transform:translateX(-8px)}
    40%{transform:translateX(8px)}
    60%{transform:translateX(-5px)}
    80%{transform:translateX(5px)}
  }
  @keyframes fade-in { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:none} }
  .fade-in { animation: fade-in .3s ease forwards; }
`;
document.head.appendChild(s);
