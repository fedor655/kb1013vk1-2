/* sound.js : the piezo.  The chip hands over the state of its piezo key once per machine cycle; the player turns the edges into band-limited steps at the
   sample rate of the sound card, so nothing is resampled in pieces and nothing clicks.  Between two sounds the player lets the chip get ahead by `lag`; if the
   chip runs slower than the real one, a long note is held by repeating its last period: the pitch stays right, only the length follows the chip.
   soundLib(rate) -> player { push(samples, at), pull(out) } */
function soundLib(rate) {
  "use strict";
  const HZ = 16384, STEP = rate / HZ, END = 48, HALF = 12, PH = 128, hold = Math.round(.09 * rate);          // END: so many quiet cycles end a sound; HALF: a step is spread over 2 x HALF samples
  const S = new Float32Array(2 * HALF * PH + 2); { let a = 0; for (let i = 0; i <= 2 * HALF * PH; i++) { const x = i / PH - HALF, w = .42 + .5 * Math.cos(Math.PI * x / HALF) + .08 * Math.cos(2 * Math.PI * x / HALF), v = .86, h = x === 0 ? v : Math.sin(Math.PI * v * x) / (Math.PI * x); a += h * w / PH; S[i] = a; } for (let i = 0; i <= 2 * HALF * PH; i++) S[i] /= a; }
  const N = 8192, tail = new Float32Array(N); let now = 0, level = 0, last = 0, E = [], j = 0, head = 0, prev = -1e9, at = -1e9, seen = -1e9, G = [], base = 0, lag = .055 * rate, wait = 0, started = false, clock = null; const stat = { sounds: 0, held: 0, late: 0 };
  function edge(t) {                                            // the key flips at the output time t (a fraction of a sample): a smooth step
    const d = level ? -1 : 1; level ^= 1; const i0 = Math.ceil(t - HALF); for (let i = Math.max(i0, now); i < t + HALF; i++) { const p = (i - t + HALF) * PH, k = p | 0, v = S[k] + (S[k + 1] - S[k]) * (p - k); tail[i & N - 1] += d * v; } let i = Math.ceil(t + HALF); if (i < now) i = now; steps.push([i, d]);
  }
  let steps = [];
  return {
    stat,
    push(w, from) {                                             // w: one sample per machine cycle, the first one at cycle `from`
      if (!started || from !== head) { started = true; if (from !== head) { E.length = 0; j = 0; prev = from - 1e6; } head = from; }
      if (seen > 0) { wait = Math.max(wait * .997, Math.min(.12 * rate, now - seen)); lag = Math.max(.05 * rate, 1.25 * wait + .012 * rate); }          // the thread of the chip comes in time only now and then on a busy machine: keep more in hand
      for (let i = 0; i < w.length; i++) { const v = w[i]; if (v !== last) { last = v; E.push(head + i, now); } } head += w.length; seen = now;
      const o = now - head * STEP; clock = clock === null || Math.abs(o - clock) > .25 * rate ? o : clock + (o - clock) * .02; if (j > 4000) { E.splice(0, j); j = 0; }
    },
    pull(out) {
      const end = now + out.length;
      for (;;) {
        const lim = end + HALF + 1;
        if (j < E.length) {                                     // the next flip is known
          const gap = E[j] - prev; let t;
          if (gap > END) { t = Math.max(clock + E[j] * STEP + lag, E[j + 1] + lag * .75, at + 50 * STEP, now + HALF); t = Math.min(t, Math.max(E[j + 1] + 1.6 * lag, at + 50 * STEP, now + HALF)); if (t >= lim) break; stat.sounds++; G.length = 0; }
          else { t = at + gap * STEP; if (t >= lim) break; if (t < now + HALF - 1) { if (t < now - HALF) { stat.late++; t = now + HALF; } } G.push(gap); if (G.length > 4) G.shift(); }
          edge(t); at = t; prev = E[j]; j += 2;
        } else if (G.length > 1 && head - prev < END && now - seen < hold) {          // the chip has not got that far yet: the note goes on with its last periods
          const g = G.length === 4 ? G : G.slice(-2); if (at + g[0] * STEP >= lim) break; for (const q of g) { at += q * STEP; edge(at); } stat.held++;
        } else break;
      }
      for (let i = 0; i < out.length; i++) { const k = now + i; while (steps.length && steps[0][0] <= k) base += steps.shift()[1]; const p = k & N - 1; out[i] = base + tail[p]; tail[p] = 0; } now = end; return out;
    }
  };
}
/* the output stage: a small loudspeaker disc, thin below 700 Hz, loudest around 3 kHz.  opens an AudioWorklet (its own thread, fed directly by the thread of the
   chip) or, where that is missing, a processor in the page */
async function soundOpen(sendPort) {
  const ac = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "interactive" }), vol = ac.createGain(); let node;
  try {
    const src = `${soundLib.toString()}\nregisterProcessor("piezo", class extends AudioWorkletProcessor { constructor() { super(); this.p = soundLib(sampleRate); this.port.onmessage = e => { if (e.data.port) e.data.port.onmessage = q => this.p.push(q.data.w, q.data.at); else this.port.postMessage(this.p.stat); }; } process(i, o) { this.p.pull(o[0][0]); return true; } });`;
    await ac.audioWorklet.addModule("data:text/javascript;charset=utf-8," + encodeURIComponent(src)); node =          // a data address: a page opened from the disk may not load a worklet from a blob
      new AudioWorkletNode(ac, "piezo", { numberOfInputs: 0, outputChannelCount: [1] }); const c = new MessageChannel(); node.port.postMessage({ port: c.port2 }, [c.port2]); sendPort(c.port1); node.kind = "worklet";
  } catch (e) {
    const p = soundLib(ac.sampleRate), c = new MessageChannel(); c.port2.onmessage = q => p.push(q.data.w, q.data.at); node = ac.createScriptProcessor(1024, 0, 1); node.onaudioprocess = q => p.pull(q.outputBuffer.getChannelData(0)); node.keep = [p, c]; sendPort(c.port1); node.kind = "page";
  }
  const f = (type, freq, q, gain) => { const b = ac.createBiquadFilter(); b.type = type; b.frequency.value = freq; if (q) b.Q.value = q; if (gain) b.gain.value = gain; return b; };
  vol.gain.value = 0; [node, f("highpass", 650, .7), f("peaking", 3100, 1.1, 7), f("lowpass", 9000, .7), vol, ac.destination].reduce((a, b) => (a.connect(b), b)); return { ac, vol, node };
}
if (typeof module !== "undefined") module.exports = { soundLib };
