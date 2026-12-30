(() => {
  const STORAGE_KEY = "pandadoku_suite_v1";
  const QUOTES = [
    { text: '"Hayat karşıma ne çıkarırsa kabul ederim, üstelik bunun için minnettar olurum."', author: "- Tom Felton" },
    { text: '"Küçük adımlar, büyük tahtaları sessizce çözer."', author: "- Pandadoku" },
    { text: '"Acele etme; her doğru hamle bir sonrakini açar."', author: "- Bambu Günlüğü" }
  ];
  const AVATARS = ["🐱", "🐼", "🐶", "🐊", "🐔", "🦆", "🦁", " calico".trim()];
  const FRAMES = ["none", "gold", "bamboo", "berry"];

  const defaultState = () => ({
    code: "PD" + Math.random().toString(36).slice(2, 6).toUpperCase(),
    avatar: "🐼",
    frame: "none",
    region: "TR",
    lang: "tr",
    settings: { music: false, sfx: true, voice: true, haptics: true },
    boosters: { hint: 4, extraLife: 2 },
    streak: { current: 0, best: 0, lastDay: null, week: [false, false, false, false, false, false, false] }
  });

  function loadState() {
    try {
      const raw = JSON.parse(localStorage.getItem(STORAGE_KEY));
      return { ...defaultState(), ...(raw || {}), settings: { ...defaultState().settings, ...(raw?.settings || {}) }, streak: { ...defaultState().streak, ...(raw?.streak || {}) } };
    } catch {
      return defaultState();
    }
  }

  const state = loadState();
  const saveState = () => localStorage.setItem(STORAGE_KEY, JSON.stringify(state));

  function todayKey() {
    const d = new Date();
    return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`;
  }

  function recordDailyStreak() {
    const key = todayKey();
    if (state.streak.lastDay === key) return;
    const dayIdx = (new Date().getDay() + 6) % 7; // PZT=0 .. PAZ=6
    state.streak.week[dayIdx] = true;
    state.streak.lastDay = key;
    state.streak.current += 1;
    if (state.streak.current > state.streak.best) state.streak.best = state.streak.current;
    saveState();
  }

  function mountSplash() {
    const q = QUOTES[Math.floor(Math.random() * QUOTES.length)];
    const el = document.createElement("div");
    el.className = "pd-splash";
    el.innerHTML = `
      <div class="pd-quote-box">
        <div class="pd-quote-text">${q.text}</div>
        <div class="pd-quote-author">${q.author}</div>
      </div>
      <div class="pd-loader-wrap">
        <div class="pd-loader-track">
          <div class="pd-loader-fill" id="pdFill"></div>
          <div class="pd-loader-panda" id="pdPanda">🐼</div>
        </div>
        <div class="pd-brand-logo">PANDA<span>DOKU</span></div>
      </div>`;
    document.body.appendChild(el);

    let p = 0;
    const fill = el.querySelector("#pdFill");
    const panda = el.querySelector("#pdPanda");
    const timer = setInterval(() => {
      p = Math.min(100, p + Math.floor(Math.random() * 18) + 12);
      fill.style.width = `${p}%`;
      panda.style.left = `${p}%`;
      if (p >= 100) {
        clearInterval(timer);
        setTimeout(() => el.classList.add("is-done"), 220);
      }
    }, 110);
  }

  function mountModals() {
    const wrap = document.createElement("div");
    wrap.innerHTML = `
      <div class="pd-modal-backdrop" id="pdSettingsModal">
        <div class="pd-modal">
          <div class="pd-modal-head"><h3 class="pd-modal-title">Ayarlar</h3><button class="pd-close-btn" data-close="pdSettingsModal">✕</button></div>
          <div class="pd-toggle-grid" id="pdToggleGrid"></div>
          <div class="pd-list-card">
            <button class="pd-list-row" id="pdSaveProgress"><span>💾 İlerlemeni kaydet</span><span>›</span></button>
            <button class="pd-list-row" id="pdShareApp"><span>↗ Arkadaşlarınla paylaş</span><span>›</span></button>
          </div>
          <button class="pd-outline-btn" id="pdLangBtn">Dil: Türkçe</button>
          <button class="pd-outline-btn" id="pdFeedbackBtn">Geri Bildirim</button>
          <div style="text-align:center;font-size:12px;color:#8b7467;margin-top:8px;">Sürüm 2.1.0</div>
        </div>
      </div>

      <div class="pd-modal-backdrop" id="pdProfileModal">
        <div class="pd-modal">
          <div class="pd-modal-head"><h3 class="pd-modal-title">Profil</h3><button class="pd-close-btn" data-close="pdProfileModal">✕</button></div>
          <div style="display:flex;gap:8px;margin-bottom:14px;">
            <input id="pdCodeInput" readonly style="flex:1;padding:12px;border-radius:14px;border:1px solid #eadbc9;font-weight:800;text-align:center;" />
            <button class="pd-icon-btn" id="pdDiceBtn" title="Kod üret">🎲</button>
          </div>
          <div class="pd-tabs">
            <button class="pd-tab is-active" data-tab="avatar">Avatar</button>
            <button class="pd-tab" data-tab="frame">Çerçeve</button>
          </div>
          <div class="pd-avatar-grid" id="pdAvatarGrid"></div>
          <button class="pd-primary-btn" id="pdConfirmProfile">Onayla</button>
        </div>
      </div>

      <div class="pd-modal-backdrop" id="pdStreakModal">
        <div class="pd-modal">
          <div class="pd-modal-head"><h3 class="pd-modal-title">Günlük Streak</h3><button class="pd-close-btn" data-close="pdStreakModal">✕</button></div>
          <div style="text-align:center;">
            <div style="font-size:64px;">🎋</div>
            <div id="pdStreakCurrent" style="font-size:48px;font-weight:900;color:#f39a27;">0</div>
            <div style="font-weight:700;">Mevcut Streak</div>
            <div id="pdStreakBest" style="display:inline-block;margin-top:6px;padding:4px 12px;border-radius:999px;background:#efe5d8;font-size:13px;">En İyi Streak: 0</div>
          </div>
          <div class="pd-streak-days" id="pdStreakDays"></div>
        </div>
      </div>`;
    document.body.appendChild(wrap);

    const openModal = (id) => document.getElementById(id)?.classList.add("is-open");
    wrap.addEventListener("click", (e) => {
      const closeId = e.target.closest("[data-close]")?.dataset.close;
      if (closeId) document.getElementById(closeId)?.classList.remove("is-open");
      if (e.target.classList.contains("pd-modal-backdrop")) e.target.classList.remove("is-open");
    });

    const toggleMeta = [
      ["music", "🎵"],
      ["sfx", "🔊"],
      ["voice", "🗣️"],
      ["haptics", "📳"]
    ];
    const renderToggles = () => {
      const grid = document.getElementById("pdToggleGrid");
      grid.innerHTML = toggleMeta.map(([k, icon]) => {
        const on = state.settings[k];
        return `<button class="pd-toggle-card" data-toggle="${k}"><span style="font-size:22px;">${icon}</span><span class="pd-pill ${on ? "is-on" : ""}">${on ? "ON" : "OFF"}</span></button>`;
      }).join("");
      grid.querySelectorAll("[data-toggle]").forEach((btn) => {
        btn.onclick = () => {
          const k = btn.dataset.toggle;
          state.settings[k] = !state.settings[k];
          saveState();
          renderToggles();
        };
      });
    };

    let activeTab = "avatar";
    const renderProfile = () => {
      document.getElementById("pdCodeInput").value = state.code;
      const grid = document.getElementById("pdAvatarGrid");
      if (activeTab === "avatar") {
        grid.innerHTML = AVATARS.map((av) => `<button class="pd-avatar-item ${state.avatar === av ? "is-selected" : ""}" data-av="${av}">${av}</button>`).join("");
        grid.querySelectorAll("[data-av]").forEach((b) => (b.onclick = () => { state.avatar = b.dataset.av; renderProfile(); }));
      } else {
        grid.innerHTML = FRAMES.map((fr) => `<button class="pd-avatar-item ${state.frame === fr ? "is-selected" : ""}" data-fr="${fr}">${fr === "none" ? "∅" : "🖼️"}</button>`).join("");
        grid.querySelectorAll("[data-fr]").forEach((b) => (b.onclick = () => { state.frame = b.dataset.fr; renderProfile(); }));
      }
    };

    const renderStreak = () => {
      document.getElementById("pdStreakCurrent").textContent = state.streak.current;
      document.getElementById("pdStreakBest").textContent = `En İyi Streak: ${state.streak.best}`;
      const days = ["PZT", "SAL", "ÇAR", "PER", "CUM", "CMT", "PAZ"];
      document.getElementById("pdStreakDays").innerHTML = days.map((d, i) => {
        const icon = i === 6 ? "🎁" : (state.streak.week[i] ? "✓" : "");
        return `<div><div style="font-size:11px;font-weight:700;">${d}</div><div class="pd-day-bubble ${state.streak.week[i] ? "is-done" : ""}">${icon}</div></div>`;
      }).join("");
    };

    document.getElementById("pdDiceBtn").onclick = () => {
      state.code = "PD" + Math.random().toString(36).slice(2, 6).toUpperCase();
      renderProfile();
    };
    wrap.querySelectorAll(".pd-tab").forEach((t) => (t.onclick = () => {
      activeTab = t.dataset.tab;
      wrap.querySelectorAll(".pd-tab").forEach((x) => x.classList.toggle("is-active", x === t));
      renderProfile();
    }));
    document.getElementById("pdConfirmProfile").onclick = () => {
      saveState();
      document.getElementById("pdProfileModal").classList.remove("is-open");
      document.dispatchEvent(new CustomEvent("pandadoku:profile-updated", { detail: state }));
    };
    document.getElementById("pdSaveProgress").onclick = () => {
      saveState();
      alert("İlerleme cihazda kaydedildi.");
    };
    document.getElementById("pdShareApp").onclick = async () => {
      const shareData = { title: "Pandadoku", text: "Pandadoku bulmacasını dene!", url: location.href };
      if (navigator.share) await navigator.share(shareData).catch(() => {});
      else navigator.clipboard?.writeText(location.href);
    };
    document.getElementById("pdLangBtn").onclick = (e) => {
      state.lang = state.lang === "tr" ? "en" : "tr";
      e.target.textContent = state.lang === "tr" ? "Dil: Türkçe" : "Language: English";
      saveState();
    };
    document.getElementById("pdFeedbackBtn").onclick = () => alert("Geri bildirim için GitHub Issues üzerinden yazabilirsin.");

    window.PandadokuUI = {
      openSettings: () => { renderToggles(); openModal("pdSettingsModal"); },
      openProfile: () => { renderProfile(); openModal("pdProfileModal"); },
      openStreak: () => { recordDailyStreak(); renderStreak(); openModal("pdStreakModal"); },
      state
    };
  }

  document.addEventListener("DOMContentLoaded", () => {
    recordDailyStreak();
    mountSplash();
    mountModals();
  });
})();
