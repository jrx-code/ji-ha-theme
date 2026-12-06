/* Optional dashboard card for JI Baltic. The wave geometry follows JI Design
 * System's Baltic Ops canvas: 16 px spacing, 5 px amplitude and an 8 s cycle. */

const STORAGE_KEY = "ji-baltic-waves";
const GAP = 16;
const AMPLITUDE = 5;
const WAVELENGTH = 150;
const PERIOD = 8000;
const RAMP = 600;

const schemes = [
  ["aurora", "Zorza"],
  ["glass", "Szkło"],
  ["channel", "Kanał"],
];
const samples = [
  ["primary", "Włącz"],
  ["secondary", "Szczegóły"],
  ["accent", "Wybierz"],
];

function findBackground(card) {
  let node = card;
  while (node && node.localName !== "hui-view-container") {
    node = node.parentElement ?? node.getRootNode()?.host;
  }
  return node?.querySelector(":scope > hui-view-background");
}

class BalticWaves {
  constructor(background) {
    this.background = background;
    this.canvas = document.createElement("canvas");
    this.canvas.setAttribute("aria-hidden", "true");
    this.canvas.dataset.jiBalticWaves = "";
    this.canvas.style.cssText =
      "position:sticky;top:0;display:block;width:100%;height:min(100%,100dvh);" +
      "pointer-events:none;mask-image:linear-gradient(90deg,transparent,#000 60%)";
    this.context = this.canvas.getContext("2d");
    this.frame = 0;
    this.previous = null;
    this.amplitude = 0;
    this.time = 0;
    this.resize = new ResizeObserver(() => this.fit());
  }

  mount() {
    this.previousBackground = this.background.style.getPropertyValue("--lovelace-background");
    this.previousPriority = this.background.style.getPropertyPriority("--lovelace-background");
    this.background.shadowRoot.prepend(this.canvas);
    this.background.style.setProperty("--lovelace-background", "var(--ji-st-page)");
    this.resize.observe(this.canvas);
    this.fit();
  }

  fit() {
    const { width, height } = this.canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.width = width;
    this.height = height;
    this.canvas.width = Math.max(1, Math.round(width * dpr));
    this.canvas.height = Math.max(1, Math.round(height * dpr));
    this.context.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.recolor();
  }

  recolor() {
    this.color = getComputedStyle(this.background).getPropertyValue("--ji-st-hair").trim();
    this.draw();
  }

  draw() {
    const { context: ctx, width, height } = this;
    const radius = Math.hypot(width, height) / 2 + GAP;
    const phase = this.time / PERIOD * 2 * Math.PI;
    const waveNumber = 2 * Math.PI / WAVELENGTH;

    ctx.clearRect(0, 0, width, height);
    ctx.strokeStyle = this.color;
    ctx.beginPath();
    for (let stripe = -Math.ceil(radius / GAP) * GAP; stripe <= radius; stripe += GAP) {
      for (let along = -radius; along <= radius; along += 6) {
        const offset = stripe + AMPLITUDE * this.amplitude *
          Math.sin(along * waveNumber - phase + stripe * 0.045);
        const x = width / 2 + 0.866 * offset - 0.5 * along;
        const y = height / 2 + 0.5 * offset + 0.866 * along;
        if (along === -radius) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
    }
    ctx.lineWidth = 1;
    ctx.stroke();
  }

  setEnabled(enabled, onSettled) {
    this.enabled = enabled;
    this.onSettled = onSettled;
    this.resume();
  }

  resume() {
    if (!this.frame && !document.hidden) {
      this.frame = requestAnimationFrame(this.tick);
    }
  }

  pause() {
    cancelAnimationFrame(this.frame);
    this.frame = 0;
    this.previous = null;
  }

  tick = (now) => {
    this.frame = 0;
    const elapsed = this.previous === null ? 0 : Math.min(now - this.previous, 50);
    this.previous = now;
    this.time = (this.time + elapsed) % PERIOD;
    this.amplitude = this.enabled
      ? Math.min(1, this.amplitude + elapsed / RAMP)
      : Math.max(0, this.amplitude - elapsed / RAMP);
    this.draw();
    if (this.enabled || this.amplitude) this.resume();
    else this.onSettled();
  };

  destroy() {
    this.pause();
    this.resize.disconnect();
    this.canvas.remove();
    if (this.previousBackground) {
      this.background.style.setProperty(
        "--lovelace-background", this.previousBackground, this.previousPriority
      );
    } else {
      this.background.style.removeProperty("--lovelace-background");
    }
  }
}

class JiBalticMotion extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
    try {
      this.requested = localStorage.getItem(STORAGE_KEY) === "on";
    } catch {
      this.requested = false;
    }
  }

  setConfig(config) {
    this.preview = config.preview === true;
    this.render();
    this.refresh();
  }

  getCardSize() {
    return this.preview ? 5 : 1;
  }

  set hass(hass) {
    if (this.lastThemes === hass.themes) return;
    this.lastThemes = hass.themes;
    this.refresh();
  }

  connectedCallback() {
    this.reducedMotion.addEventListener("change", this.refresh);
    document.addEventListener("visibilitychange", this.onVisibilityChange);
    this.refresh();
  }

  disconnectedCallback() {
    this.reducedMotion.removeEventListener("change", this.refresh);
    document.removeEventListener("visibilitychange", this.onVisibilityChange);
    cancelAnimationFrame(this.pending);
    this.stop();
  }

  refresh = () => {
    if (!this.isConnected || !this.toggle) return;
    cancelAnimationFrame(this.pending);
    this.pending = requestAnimationFrame(() => this.update());
  };

  onVisibilityChange = () => {
    if (document.hidden) this.waves?.pause();
    else this.waves?.resume();
  };

  update() {
    const background = findBackground(this);
    const color = background && getComputedStyle(background).getPropertyValue("--ji-st-hair").trim();
    const allowed = Boolean(background?.shadowRoot && !background.background && color);
    const reduced = this.reducedMotion.matches;
    const enabled = allowed && !reduced && this.requested;
    this.toggle.disabled = !allowed || reduced;
    this.toggle.checked = enabled;
    this.status.textContent = reduced
      ? "Ograniczenie ruchu włączone w systemie."
      : allowed ? "" : "Fale są dostępne w motywie JI Baltic przy tle z motywu.";

    if (!allowed || reduced || (this.waves && this.waves.background !== background)) {
      this.stop();
    }
    if (enabled && !this.waves) {
      this.waves = new BalticWaves(background);
      if (!this.waves.context) {
        this.waves = null;
        this.toggle.disabled = true;
        this.toggle.checked = false;
        this.status.textContent = "Animacja tła jest niedostępna w tej przeglądarce.";
        return;
      }
      this.waves.mount();
    }
    if (this.waves) {
      this.waves.recolor();
      this.waves.setEnabled(enabled, () => this.stop());
    }
  }

  stop() {
    this.waves?.destroy();
    this.waves = null;
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; color: var(--ji-on-surface); font-family: var(--ji-font-sans, sans-serif); }
        ha-card { padding: clamp(16px, 3vw, 32px); background: var(--ji-st-panel, var(--card-background-color)); }
        ha-card.preview { max-width: 760px; margin: clamp(14px, 4vw, 46px) auto; width: calc(100% - 28px); box-sizing: border-box; }
        h1, h2 { font-family: var(--ji-font-heading, serif); font-weight: 600; }
        h1 { margin: 0 0 16px; font-size: clamp(24px, 4vw, 34px); }
        h2 { margin: 0 0 10px; font-size: 19px; }
        section { margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--ji-outline-variant); }
        .controls, .samples { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
        .toggle { min-height: 48px; display: flex; align-items: center; gap: 10px; cursor: pointer; }
        .toggle input { accent-color: var(--ji-primary); width: 20px; height: 20px; }
        .status { color: var(--ji-on-surface-variant); }
        button { min-height: 48px; cursor: pointer; padding: 0 16px; border: 1px solid transparent;
          border-radius: 999px; font: inherit; font-weight: 700; position: relative; }
        button[data-role="primary"] { background: var(--ji-primary); color: var(--ji-on-primary); }
        button[data-role="secondary"] { background: var(--ji-surface); color: var(--ji-on-surface); border-color: var(--ji-outline); }
        button[data-role="accent"] { background: var(--ji-accent-container); color: var(--ji-on-accent-container); }
        button:is(:hover, [aria-pressed="true"]) { box-shadow: inset 0 0 0 2px currentColor; }
        button:focus-visible, input:focus-visible { outline: 2px solid var(--ji-on-surface); outline-offset: 3px; }
        .glass button[data-role="primary"] { background: var(--ji-primary-container); color: var(--ji-on-primary-container); }
        .glass button[data-role="secondary"] { background: transparent; }
        .channel button { border-radius: 8px; padding-left: 20px; }
        .channel button::before { content: ""; position: absolute; inset: 9px auto 9px 5px;
          width: 3px; background: currentColor; border-radius: 2px; pointer-events: none; }
      </style>
      <ha-card class="${this.preview ? "preview" : ""}">
        ${this.preview ? "<h1>JI Baltic</h1>" : ""}
        <div class="controls">
          <label class="toggle"><input type="checkbox" disabled> Fale w tle</label>
          <span class="status" role="status"></span>
        </div>
        ${this.preview ? schemes.map(([scheme, name]) => `
          <section class="${scheme}">
            <h2>${name}</h2>
            <div class="samples">${samples.map(([role, label]) => `
              <button type="button" data-role="${role}" aria-pressed="false">${label}</button>
            `).join("")}</div>
          </section>
        `).join("") : ""}
      </ha-card>`;
    this.toggle = this.shadowRoot.querySelector("input");
    this.status = this.shadowRoot.querySelector(".status");
    this.toggle.addEventListener("change", () => {
      this.requested = this.toggle.checked;
      try {
        localStorage.setItem(STORAGE_KEY, this.requested ? "on" : "off");
      } catch {
        // The current view still supports motion when storage is unavailable.
      }
      this.update();
    });
    this.shadowRoot.querySelectorAll("button").forEach((button) => {
      button.addEventListener("click", () => {
        button.setAttribute("aria-pressed", String(button.getAttribute("aria-pressed") !== "true"));
      });
    });
  }
}

if (!customElements.get("ji-baltic-motion")) {
  customElements.define("ji-baltic-motion", JiBalticMotion);
}
