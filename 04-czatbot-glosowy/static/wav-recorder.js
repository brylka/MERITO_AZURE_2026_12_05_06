// Nagrywanie dźwięku w przeglądarce i kodowanie go do WAV 16 kHz, mono, 16 bit.
//
// Dlaczego nie MediaRecorder? MediaRecorder zapisuje dźwięk skompresowany
// (np. audio/webm z kodekiem Opus), a usługa Speech przez SDK oczekuje WAV PCM.
// Zamiast konwertować na serwerze (np. ffmpeg, którego App Service nie ma),
// zbieramy surowe próbki przez Web Audio API i sami budujemy plik WAV.

const TARGET_SAMPLE_RATE = 16000;

class WavRecorder {
    async start(stream) {
        // Kontekst audio pracuje z częstotliwością karty dźwiękowej (zwykle 44,1 lub 48 kHz).
        this.context = new AudioContext();
        await this.context.audioWorklet.addModule("/static/recorder-worklet.js");

        this.source = this.context.createMediaStreamSource(stream);
        this.node = new AudioWorkletNode(this.context, "recorder");
        this.chunks = [];
        this.node.port.onmessage = (event) => this.chunks.push(event.data);

        // mikrofon -> worklet -> głośniki (worklet nic nie wypuszcza, więc słychać ciszę)
        this.source.connect(this.node);
        this.node.connect(this.context.destination);
    }

    async stop() {
        this.source.disconnect();
        this.node.disconnect();
        const sourceRate = this.context.sampleRate;
        await this.context.close();

        const samples = mergeChunks(this.chunks);
        const resampled = downsample(samples, sourceRate, TARGET_SAMPLE_RATE);
        return encodeWav(resampled, TARGET_SAMPLE_RATE);
    }
}

// Skleja porcje (Float32Array) w jedną tablicę.
function mergeChunks(chunks) {
    const length = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
    const result = new Float32Array(length);
    let offset = 0;
    for (const chunk of chunks) {
        result.set(chunk, offset);
        offset += chunk.length;
    }
    return result;
}

// Zmniejsza częstotliwość próbkowania, np. z 48 000 do 16 000 Hz.
// Każda nowa próbka to średnia z kilku starych (prosty filtr, który ogranicza zniekształcenia).
function downsample(input, fromRate, toRate) {
    if (fromRate === toRate) {
        return input;
    }
    const ratio = fromRate / toRate;
    const output = new Float32Array(Math.floor(input.length / ratio));
    for (let i = 0; i < output.length; i++) {
        const start = Math.floor(i * ratio);
        const end = Math.min(Math.floor((i + 1) * ratio), input.length);
        let sum = 0;
        for (let j = start; j < end; j++) {
            sum += input[j];
        }
        output[i] = sum / (end - start);
    }
    return output;
}

// Buduje plik WAV: 44-bajtowy nagłówek + próbki jako liczby 16-bitowe.
function encodeWav(samples, sampleRate) {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(buffer);
    const writeText = (offset, text) => {
        for (let i = 0; i < text.length; i++) {
            view.setUint8(offset + i, text.charCodeAt(i));
        }
    };

    writeText(0, "RIFF");
    view.setUint32(4, 36 + samples.length * 2, true); // rozmiar pliku - 8
    writeText(8, "WAVE");
    writeText(12, "fmt ");
    view.setUint32(16, 16, true);             // rozmiar sekcji fmt
    view.setUint16(20, 1, true);              // format 1 = PCM
    view.setUint16(22, 1, true);              // 1 kanał (mono)
    view.setUint32(24, sampleRate, true);     // próbki na sekundę
    view.setUint32(28, sampleRate * 2, true); // bajty na sekundę
    view.setUint16(32, 2, true);              // bajty na próbkę
    view.setUint16(34, 16, true);             // bity na próbkę
    writeText(36, "data");
    view.setUint32(40, samples.length * 2, true);

    // Próbki z zakresu -1..1 (float) zamieniamy na -32768..32767 (int16).
    for (let i = 0; i < samples.length; i++) {
        const s = Math.max(-1, Math.min(1, samples[i]));
        view.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }
    return new Blob([view], { type: "audio/wav" });
}
