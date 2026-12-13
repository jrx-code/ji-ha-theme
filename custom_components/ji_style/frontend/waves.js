/* Baltic Ops wave geometry from JI Design: 16 px spacing, 5 px amplitude,
 * 150 px wavelength and an eight-second cycle. */
const GAP = 16;
const AMPLITUDE = 5;
const PERIOD = 8000;
const RAMP = 600;
const WAVE_NUMBER = 2 * Math.PI / 150;

export class BalticWaves {
  constructor(canvas, onSettled) {
    this.canvas = canvas;
    this.context = canvas.getContext("2d");
    this.onSettled = onSettled;
    this.resize = new ResizeObserver(() => this.fit());
    this.frame = 0;
    this.time = 0;
    this.amplitude = 0;
  }

  to(color) {
    if (!this.context) return false;
    this.color = color;
    this.enabled = true;
    if (this.canvas.hidden) {
      this.canvas.hidden = false;
      this.resize.observe(this.canvas);
      this.fit();
    }
    this.resume();
    return true;
  }

  settle() {
    this.enabled = false;
    if (!this.canvas.hidden) this.resume();
  }

  resume() {
    if (!this.frame && !this.canvas.hidden && !document.hidden) {
      this.frame = requestAnimationFrame(this.tick);
    }
  }

  pause() {
    cancelAnimationFrame(this.frame);
    this.frame = 0;
    this.previous = null;
  }

  clear() {
    this.pause();
    this.resize.disconnect();
    this.canvas.hidden = true;
    this.enabled = false;
    this.amplitude = 0;
  }

  fit() {
    const { width, height } = this.canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.width = width;
    this.height = height;
    this.canvas.width = Math.max(1, Math.round(width * dpr));
    this.canvas.height = Math.max(1, Math.round(height * dpr));
    this.context.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.draw();
  }

  draw() {
    const { context: ctx, width, height } = this;
    const radius = Math.hypot(width, height) / 2 + GAP;
    const phase = this.time / PERIOD * 2 * Math.PI;
    ctx.clearRect(0, 0, width, height);
    ctx.strokeStyle = this.color;
    ctx.beginPath();
    for (let stripe = -Math.ceil(radius / GAP) * GAP; stripe <= radius; stripe += GAP) {
      for (let along = -radius; along <= radius; along += 6) {
        const offset = stripe + AMPLITUDE * this.amplitude *
          Math.sin(along * WAVE_NUMBER - phase + stripe * 0.045);
        const x = width / 2 + 0.866 * offset - 0.5 * along;
        const y = height / 2 + 0.5 * offset + 0.866 * along;
        if (along === -radius) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
    }
    ctx.lineWidth = 1;
    ctx.stroke();
  }

  tick = (now) => {
    this.frame = 0;
    const elapsed = this.previous == null ? 0 : Math.min(now - this.previous, 50);
    this.previous = now;
    this.amplitude = this.enabled
      ? Math.min(1, this.amplitude + elapsed / RAMP)
      : Math.max(0, this.amplitude - elapsed / RAMP);
    if (!this.enabled && !this.amplitude) {
      this.clear();
      this.onSettled();
      return;
    }
    this.time = (this.time + elapsed) % PERIOD;
    this.draw();
    this.resume();
  };
}
