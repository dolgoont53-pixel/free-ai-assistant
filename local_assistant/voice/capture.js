/* Mono PCM recording. No microphone signal is played through the speakers. */
class VoiceCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Float32Array(2048);
    this.used = 0;
    this.live = true;
    this.port.onmessage = () => {
      this.live = false;
      if (this.used) this.port.postMessage(this.block.slice(0, this.used));
      this.port.postMessage('flushed');
    };
  }
  process(inputs) {
    if (!this.live) return false;
    const channel = inputs[0][0];
    if (!channel) return true;
    let offset = 0;
    while (offset < channel.length) {
      const n = Math.min(channel.length - offset, this.block.length - this.used);
      this.block.set(channel.subarray(offset, offset+n),this.used);
      this.used += n;
      offset += n;
      if (this.used === this.block.length) {
        this.port.postMessage(this.block,[this.block.buffer]);
        this.block = new Float32Array(2048);
        this.used = 0;
      }
    }
    return true;
  }
}
registerProcessor('voice-capture', VoiceCapture);
