/* Optional dashboard card for JI Baltic. The wave geometry follows JI Design
 * System's Baltic Ops canvas: 16 px spacing, 5 px amplitude and an 8 s cycle. */

const STORAGE_KEY = "ji-baltic-waves";
const GAP = 16;
const AMPLITUDE = 5;
const WAVELENGTH = 150;
const PERIOD = 8000;
const RAMP = 600;

const samples = [
  ["primary", "Włącz"],
  ["secondary", "Szczegóły"],
  ["accent", "Wybierz"],
];
const appearanceControls = [
  { field: "background", label: "Tło", options: ["Linie", "Morze"] },
  { field: "mode", label: "Tryb", options: ["Auto", "Jasny", "Ciemny"] },
];
const photoBackground = "var(--ji-baltic-photo) center / cover no-repeat";

function findView(card) {
  let node = card;
  while (node && node.localName !== "hui-view-container") {
    node = node.parentElement ?? node.getRootNode()?.host;
  }
  return node;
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
    this.showMotion = config.motion !== false;
    this.appearanceControls = appearanceControls.flatMap((control) => {
      const entity = config[`${control.field}_entity`];
      return entity ? [{ ...control, entity }] : [];
    });
    if (!this.showMotion) this.stop();
    this.render();
    this.syncAppearanceState();
    this.refresh();
  }

  getCardSize() {
    return this.preview || this.appearanceControls?.length ? 3 : 1;
  }

  set hass(hass) {
    const themesChanged = this.currentHass?.themes !== hass.themes;
    this.currentHass = hass;
    const appearanceChanged = this.syncAppearanceState();
    if (themesChanged || appearanceChanged) this.refresh();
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
    this.appearanceStyle?.remove();
  }

  refresh = () => {
    if (!this.isConnected || (!this.toggle && !this.appearanceControls?.length)) return;
    cancelAnimationFrame(this.pending);
    this.pending = requestAnimationFrame(() => this.update());
  };

  onVisibilityChange = () => {
    if (document.hidden) this.waves?.pause();
    else this.waves?.resume();
  };

  syncAppearanceState() {
    let changed = false;
    for (const control of this.appearanceControls ?? []) {
      const state = this.currentHass?.states?.[control.entity]?.state;
      const available = control.options.includes(state);
      const value = available ? state : control.options[0];
      if (value !== control.value) changed = true;
      control.value = value;
      if (!control.saving) control.select.value = value;
      control.select.disabled = !available || Boolean(control.saving);
    }
    return changed;
  }

  applyAppearance(view) {
    const background = this.appearanceControls.find(({ field }) => field === "background")?.value;
    const mode = this.appearanceControls.find(({ field }) => field === "mode")?.value;
    const photo = background === "Morze";
    const forcedMode = { Jasny: "light", Ciemny: "dark" }[mode];
    if ((!photo && !forcedMode) || !view?.shadowRoot) {
      this.appearanceStyle?.remove();
      return photo;
    }
    if (this.appearanceStyle?.parentNode !== view.shadowRoot) {
      this.appearanceStyle?.remove();
      this.appearanceStyle = document.createElement("style");
      this.appearanceStyle.dataset.jiBalticAppearance = "";
      view.shadowRoot.prepend(this.appearanceStyle);
      this.appearanceStyle.sheet.insertRule(":host {}");
    }
    const declarations = this.appearanceStyle.sheet.cssRules[0].style;
    declarations.cssText = "";
    if (forcedMode) {
      const themes = this.currentHass?.themes?.themes;
      const colors = themes?.["JI Baltic"]?.modes?.[forcedMode];
      for (const [name, value] of Object.entries(colors ?? {})) {
        declarations.setProperty(`--${name}`, value, "important");
      }
      declarations.setProperty("color-scheme", forcedMode, "important");
    }
    if (photo) declarations.setProperty("--lovelace-background", photoBackground, "important");
    return photo;
  }

  async saveAppearance(control) {
    const option = control.select.value;
    control.saving = true;
    control.select.disabled = true;
    this.appearanceError.textContent = "";
    try {
      await this.currentHass.callService("input_select", "select_option", {
        entity_id: control.entity,
        option,
      });
    } catch {
      this.appearanceError.textContent = "Nie udało się zapisać ustawienia.";
    } finally {
      control.saving = false;
      this.syncAppearanceState();
    }
  }

  update() {
    const view = findView(this);
    const photo = this.applyAppearance(view);
    if (!this.toggle) return;
    const background = view?.querySelector(":scope > hui-view-background");
    const color = background && getComputedStyle(background).getPropertyValue("--ji-st-hair").trim();
    const allowed = Boolean(!photo && background?.shadowRoot && !background.background && color);
    const reduced = this.reducedMotion.matches;
    const enabled = allowed && !reduced && this.requested;
    this.toggle.disabled = !allowed || reduced;
    this.toggle.checked = enabled;
    this.status.textContent = reduced
      ? "Ograniczenie ruchu włączone w systemie."
      : allowed ? "" : photo ? "Fale są dostępne dla tła Linie." :
        "Fale są dostępne w motywie JI Baltic przy tle z motywu.";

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
    const heading = this.preview || this.appearanceControls.length > 0;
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
        .appearance { display: grid; grid-template-columns: repeat(auto-fit, minmax(124px, 1fr)); gap: 12px; }
        .appearance label { display: grid; gap: 5px; font-weight: 700; }
        select { min-height: 48px; width: 100%; padding-inline: 12px;
          font: inherit; color: var(--ji-on-surface); background: var(--ji-surface);
          border: 1px solid var(--ji-outline); border-radius: var(--ha-button-border-radius, 8px); }
        .appearance + .controls { margin-top: 12px; }
        .toggle { min-height: 48px; display: flex; align-items: center; gap: 10px; cursor: pointer; }
        .toggle input { accent-color: var(--ji-primary); width: 20px; height: 20px; }
        .status { color: var(--ji-on-surface-variant); }
        button { min-height: 48px; cursor: pointer; padding: 0 16px 0 20px; border: 1px solid transparent;
          border-radius: var(--ha-button-border-radius, 8px); font: inherit; font-weight: 700; position: relative; }
        button[data-role="primary"] { background: var(--ji-primary); color: var(--ji-on-primary); }
        button[data-role="secondary"] { background: var(--ji-surface); color: var(--ji-on-surface); border-color: var(--ji-outline); }
        button[data-role="accent"] { background: var(--ji-accent-container); color: var(--ji-on-accent-container); }
        button:is(:hover, [aria-pressed="true"]) { box-shadow: inset 0 0 0 2px currentColor; }
        button:focus-visible, input:focus-visible, select:focus-visible { outline: 2px solid var(--ji-on-surface); outline-offset: 3px; }
        button::before { content: ""; position: absolute; inset: 9px auto 9px 5px;
          width: 3px; background: currentColor; border-radius: 2px; pointer-events: none; }
      </style>
      <ha-card class="${heading ? "preview" : ""}">
        ${heading ? "<h1>JI Baltic</h1>" : ""}
        ${this.appearanceControls.length ? `
          <div class="appearance">
            ${this.appearanceControls.map(({ field, label, options }) => `
              <label><span id="label-${field}">${label}</span>
                <select aria-labelledby="label-${field}" data-field="${field}" disabled>
                ${options.map((option) => `<option>${option}</option>`).join("")}
              </select></label>
            `).join("")}
          </div>` : ""}
        ${this.showMotion ? `<div class="controls">
          <label class="toggle"><input type="checkbox" disabled> Fale w tle</label>
          <span class="status" role="status"></span>
        </div>` : ""}
        ${this.preview ? `
          <section>
            <h2>Kanał</h2>
            <div class="samples">${samples.map(([role, label]) => `
              <button type="button" data-role="${role}" aria-pressed="false">${label}</button>
            `).join("")}</div>
          </section>
        ` : ""}
        ${this.appearanceControls.length ? '<span class="status appearance-error" role="status"></span>' : ""}
      </ha-card>`;
    this.appearanceError = this.shadowRoot.querySelector(".appearance-error");
    for (const control of this.appearanceControls) {
      control.select = this.shadowRoot.querySelector(`select[data-field="${control.field}"]`);
      control.select.addEventListener("change", () => this.saveAppearance(control));
    }
    this.toggle = this.shadowRoot.querySelector("input");
    this.status = this.shadowRoot.querySelector(".status");
    this.toggle?.addEventListener("change", () => {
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
