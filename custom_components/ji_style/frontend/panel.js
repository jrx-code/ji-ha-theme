import { BalticWaves } from "./waves.js";

const catalogUrl = new URL("./catalog.json", import.meta.url);
const cssUrl = new URL("./panel.css", import.meta.url);
const fontsUrl = new URL("./fonts.css", import.meta.url);
const query = new URL(import.meta.url).search;
catalogUrl.search = cssUrl.search = fontsUrl.search = query;

const labels = {
  en: {
    theme: "Theme", background: "Background", appearance: "Appearance",
    waves: "Background waves", motion: "Animate the background",
    unavailable: "The appearance controls are unavailable.",
    error: "Could not save your selection.", loadError: "Unable to load the appearance catalog.",
    auto: "Auto", light: "Light", dark: "Dark", lines: "Waves", sea: "Sea", default: "Theme default",
    examples: {
      title: "Element examples", buttons: "Buttons", chips: "Chips", list: "List",
      controls: "Controls", alerts: "Alerts", table: "Table",
      save: "Save", cancel: "Cancel", more: "More", remove: "Remove", disabled: "Disabled",
      rooms: ["Living room", "Kitchen", "Office", "Bedroom"],
      rows: [
        ["mdi:lightbulb", "Living room light", "On, 80%", true],
        ["mdi:gate", "Gate", "Closed", false],
        ["mdi:radiator", "Heating", "21.5 °C", true],
      ],
      brightness: "Brightness", name: "Name", namePlaceholder: "e.g. Living room",
      battery: "Battery charging", mode: "Mode", modes: ["Home", "Work", "Night", "Away"],
      info: "An update is available.", success: "Settings saved.",
      warning: "Battery is low.", error: "The gateway is not responding.",
      columns: ["Room", "Temperature", "Humidity"],
      cells: [["Living room", "21.4 °C", "45%"], ["Office", "20.1 °C", "48%"], ["Bedroom", "19.0 °C", "52%"]],
    },
  },
  pl: {
    theme: "Motyw", background: "Tło", appearance: "Tryb",
    waves: "Fale w tle", motion: "Animacja tła",
    unavailable: "Sterowanie wyglądem jest niedostępne.",
    error: "Nie udało się zapisać ustawienia.", loadError: "Nie udało się wczytać katalogu motywów.",
    auto: "Auto", light: "Jasny", dark: "Ciemny", lines: "Fale", sea: "Morze", default: "Tło motywu",
    examples: {
      title: "Przykłady elementów", buttons: "Przyciski", chips: "Etykiety", list: "Lista",
      controls: "Sterowanie", alerts: "Komunikaty", table: "Tabela",
      save: "Zapisz", cancel: "Anuluj", more: "Więcej", remove: "Usuń", disabled: "Niedostępny",
      rooms: ["Salon", "Kuchnia", "Gabinet", "Sypialnia"],
      rows: [
        ["mdi:lightbulb", "Światło salon", "Włączone, 80%", true],
        ["mdi:gate", "Brama", "Zamknięta", false],
        ["mdi:radiator", "Ogrzewanie", "21,5 °C", true],
      ],
      brightness: "Jasność", name: "Nazwa", namePlaceholder: "np. Salon",
      battery: "Ładowanie baterii", mode: "Tryb", modes: ["Dom", "Praca", "Noc", "Wyjazd"],
      info: "Dostępna jest aktualizacja.", success: "Zapisano ustawienia.",
      warning: "Niski poziom baterii.", error: "Brama nie odpowiada.",
      columns: ["Pomieszczenie", "Temperatura", "Wilgotność"],
      cells: [["Salon", "21,4 °C", "45%"], ["Gabinet", "20,1 °C", "48%"], ["Sypialnia", "19,0 °C", "52%"]],
    },
  },
};
const kinds = ["theme", "background", "appearance"];
const WAVE_KEY = "ji-style-waves";

const escape = (text) => String(text).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

// Static previews of common controls, coloured from the selected theme. They call no services.
const renderExamples = (t) => `
  <h2>${escape(t.title)}</h2>
  <div class="groups">
    <section>
      <h3>${escape(t.buttons)}</h3>
      <div class="row">
        <button type="button" class="btn filled">${escape(t.save)}</button>
        <button type="button" class="btn outlined">${escape(t.cancel)}</button>
        <button type="button" class="btn text">${escape(t.more)}</button>
        <button type="button" class="btn danger">${escape(t.remove)}</button>
        <button type="button" class="btn filled" disabled>${escape(t.disabled)}</button>
      </div>
      <h3>${escape(t.chips)}</h3>
      <div class="row">
        ${t.rooms.map((room, index) => `<button type="button" class="chip"
          aria-pressed="${index === 0}">${escape(room)}</button>`).join("")}
      </div>
    </section>
    <section>
      <h3>${escape(t.list)}</h3>
      <ul class="list">
        ${t.rows.map(([icon, name, detail, on]) => `<li>
          <ha-icon icon="${icon}"></ha-icon>
          <span><strong>${escape(name)}</strong><small>${escape(detail)}</small></span>
          <input type="checkbox" class="switch" role="switch" aria-label="${escape(name)}"
            ${on ? "checked" : ""}>
        </li>`).join("")}
      </ul>
    </section>
    <section>
      <h3>${escape(t.controls)}</h3>
      <label>${escape(t.brightness)}<input type="range" min="0" max="100" value="80"></label>
      <label>${escape(t.name)}<input type="text" placeholder="${escape(t.namePlaceholder)}"></label>
      <label>${escape(t.mode)}<select>${t.modes.map((mode) => `<option>${escape(mode)}</option>`).join("")}</select></label>
      <label>${escape(t.battery)}<progress max="100" value="64">64%</progress></label>
    </section>
    <section>
      <h3>${escape(t.alerts)}</h3>
      ${["info", "success", "warning", "error"].map((kind) =>
        `<p class="alert ${kind}">${escape(t[kind])}</p>`).join("")}
    </section>
    <section class="wide">
      <h3>${escape(t.table)}</h3>
      <table>
        <thead><tr>${t.columns.map((column) => `<th>${escape(column)}</th>`).join("")}</tr></thead>
        <tbody>${t.cells.map((cells) => `<tr>${cells.map((cell) =>
          `<td>${escape(cell)}</td>`).join("")}</tr>`).join("")}</tbody>
      </table>
    </section>
  </div>`;

class JiStylePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
    this.motionPreferences = {};
  }

  connectedCallback() {
    if (!document.querySelector("link[data-ji-style-fonts]")) {
      const fonts = document.createElement("link");
      fonts.rel = "stylesheet";
      fonts.href = fontsUrl.href;
      fonts.dataset.jiStyleFonts = "";
      document.head.append(fonts);
    }
    if (!this.layout) this.render();
    this.reducedMotion.addEventListener("change", this.apply);
    document.addEventListener("visibilitychange", this.onVisibilityChange);
    if (!this.catalog) this.loadCatalog();
    else this.update();
  }

  disconnectedCallback() {
    this.reducedMotion.removeEventListener("change", this.apply);
    document.removeEventListener("visibilitychange", this.onVisibilityChange);
    this.waves.clear();
    this.lastStyle = null;
  }

  set hass(value) {
    const previous = this.home;
    this.home = value;
    if (!this.isConnected || !this.catalog) return;
    if (
      previous?.locale?.language !== value.locale?.language ||
      previous?.themes?.darkMode !== value.themes?.darkMode ||
      Object.values(this.selectors ?? {}).some((id) => previous?.states[id] !== value.states[id])
    ) this.update();
  }

  set panel(value) {
    this.selectors = value.config?.selectors ?? {};
    if (this.isConnected && this.catalog) this.update();
  }

  async loadCatalog() {
    try {
      const response = await fetch(catalogUrl);
      if (!response.ok) throw new Error(`Catalog returned ${response.status}`);
      this.catalog = await response.json();
      if (this.isConnected) this.update();
    } catch {
      this.message.textContent = this.locale.loadError;
    }
  }

  get locale() {
    return this.home?.locale?.language?.startsWith("pl") ? labels.pl : labels.en;
  }

  render() {
    this.shadowRoot.innerHTML = `
      <link rel="stylesheet" href="${cssUrl.href}">
      <style class="theme-cards"></style>
      <ha-top-app-bar-fixed>
        <ha-menu-button slot="navigationIcon"></ha-menu-button>
        <div slot="title">JI Style</div>
        <main class="layout">
          <canvas aria-hidden="true" hidden></canvas>
          <ha-card>
            <h1>JI Style</h1>
            <div class="settings">
              ${kinds.map((kind) => `<label><span id="${kind}"></span>
                <select aria-labelledby="${kind}" disabled></select></label>`).join("")}
            </div>
            <label class="waves" hidden><input type="checkbox">
              <span></span></label>
            <div class="message" role="status"></div>
          </ha-card>
          <ha-card class="examples"></ha-card>
        </main>
      </ha-top-app-bar-fixed>`;
    this.layout = this.shadowRoot.querySelector(".layout");
    this.controls = [...this.shadowRoot.querySelectorAll(".settings select")];
    this.examples = this.shadowRoot.querySelector(".examples");
    this.examples.addEventListener("click", (event) => {
      const chip = event.target.closest(".chip");
      if (!chip) return;
      for (const other of this.examples.querySelectorAll(".chip")) {
        other.setAttribute("aria-pressed", String(other === chip));
      }
    });
    this.controls.forEach((select, index) => {
      select.addEventListener("change", () => this.choose(kinds[index], select));
    });
    this.waveControl = this.shadowRoot.querySelector(".waves");
    this.waveToggle = this.waveControl.querySelector("input");
    this.waveToggle.addEventListener("change", this.onWaveChange);
    this.message = this.shadowRoot.querySelector(".message");
    this.cardStyles = this.shadowRoot.querySelector(".theme-cards");
    this.waves = new BalticWaves(this.shadowRoot.querySelector("canvas"), this.setStillBackground);
  }

  update() {
    const locale = this.locale;
    const language = locale === labels.pl ? "pl" : "en";
    const { states } = this.home ?? {};
    const selectors = kinds.map((kind) => states?.[this.selectors?.[kind]]);
    const themeName = selectors[0]?.state;
    this.theme = this.catalog[themeName] ?? this.catalog["JI Baltic"];
    selectors.forEach((state, index) => {
      const kind = kinds[index];
      const control = this.controls[index];
      this.shadowRoot.getElementById(kind).textContent = locale[kind];
      const options = state?.attributes.options ?? [];
      const optionLabels = options.map((option) => (kind === "background"
        ? this.theme.backgrounds[option]?.label?.[language] : null) ?? locale[option] ?? option);
      const signature = JSON.stringify([options, optionLabels]);
      if (control.dataset.options !== signature) {
        control.replaceChildren(...options.map((opt, index) => new Option(optionLabels[index], opt)));
        control.dataset.options = signature;
      }
      if (!this.pending?.has(kind)) control.value = state?.state ?? "";
      control.disabled = !options.includes(state?.state) || Boolean(this.pending?.has(kind));
    });
    this.background =
      this.theme.backgrounds[selectors[1]?.state] ?? Object.values(this.theme.backgrounds)[0];
    const mode = selectors[2]?.state;
    this.colorMode = mode === "dark" || (mode !== "light" && this.home?.themes?.darkMode)
      ? "dark" : "light";
    if (this.examplesLanguage !== language) {
      this.examples.innerHTML = renderExamples(locale.examples);
      this.examplesLanguage = language;
    }
    this.shadowRoot.querySelector("h1").textContent = this.catalog[themeName] ? themeName : "JI Baltic";
    if (!this.actionError) this.message.textContent = selectors.every(Boolean) ? "" : locale.unavailable;
    this.apply();
  }

  async choose(kind, select) {
    const option = select.value;
    this.pending ??= new Set();
    this.pending.add(kind);
    select.disabled = true;
    this.actionError = false;
    try {
      await this.home.callService("select", "select_option", { option }, {
        entity_id: this.selectors[kind],
      });
    } catch {
      this.actionError = true;
      this.message.textContent = this.locale.error;
    } finally {
      this.pending.delete(kind);
      if (this.isConnected) this.update();
    }
  }

  setStillBackground = (animate = false) => {
    const mode = this.colorMode;
    const image = (animate && this.background.motionImages?.[mode]) || this.background.images?.[mode];
    const position = this.background.position ?? "center";
    let css = this.background.css?.[mode];
    if (image) {
      const url = new URL(image, import.meta.url);
      url.search = query;
      css = `url("${url.href}") ${position} / cover no-repeat`;
    }
    this.style.setProperty("--panel-background", css);
  };

  apply = () => {
    if (!this.theme) return;
    const mode = this.colorMode;
    const colors = this.theme.colors[mode];
    if (this.lastStyle !== colors) {
      for (const key of Object.keys(this.lastStyle ?? {})) {
        if (!(key in colors)) this.style.removeProperty(`--${key}`);
      }
      for (const [key, value] of Object.entries(colors)) {
        this.style.setProperty(`--${key}`, value);
      }
      this.style.colorScheme = mode;
      this.style.setProperty("--panel-font", this.theme.font);
      this.style.setProperty("--panel-heading", this.theme.heading);
      this.style.setProperty("--panel-card-radius", this.theme.cardRadius);
      this.style.setProperty("--panel-button-radius", this.theme.buttonRadius);
      this.cardStyles.textContent = this.theme.cardCss;
      this.lastStyle = colors;
    }
    const usesWaves = Boolean(this.background.waves);
    this.motionKey = usesWaves ? WAVE_KEY : this.background.motionKey;
    if (this.motionKey && !Object.hasOwn(this.motionPreferences, this.motionKey)) {
      try {
        this.motionPreferences[this.motionKey] = localStorage.getItem(this.motionKey) === "on";
      } catch {
        this.motionPreferences[this.motionKey] = false;
      }
    }
    this.waveControl.hidden = !this.motionKey;
    const language = this.locale === labels.pl ? "pl" : "en";
    this.waveControl.querySelector("span").textContent = usesWaves
      ? this.locale.waves : this.background.motionLabel?.[language] ?? this.locale.motion;
    const reduce = this.reducedMotion.matches;
    const motionEnabled = Boolean(this.motionPreferences[this.motionKey]) && !reduce;
    this.waveToggle.disabled = reduce;
    this.waveToggle.checked = motionEnabled;
    if (!usesWaves || reduce) {
      this.waves.clear();
      this.setStillBackground(motionEnabled && !document.hidden);
    } else if (motionEnabled && this.waves.to(colors["ji-st-hair"])) {
      this.style.setProperty("--panel-background", colors["ji-st-page"]);
    } else if (this.waves.canvas.hidden) {
      this.setStillBackground();
    } else {
      this.waves.settle();
    }
  };

  onWaveChange = () => {
    if (!this.motionKey) return;
    const enabled = this.waveToggle.checked;
    this.motionPreferences[this.motionKey] = enabled;
    try {
      localStorage.setItem(this.motionKey, enabled ? "on" : "off");
    } catch {
      // Keep the choice in this session if storage is unavailable.
    }
    this.apply();
  };

  onVisibilityChange = () => {
    if (document.hidden) this.waves.pause();
    else this.waves.resume();
    if (this.background?.motionImages) this.apply();
  };
}

customElements.define("ji-style-panel", JiStylePanel);
