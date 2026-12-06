// AudioWorklet działa w osobnym wątku audio przeglądarki.
// process() dostaje kolejne porcje dźwięku (zwykle po 128 próbek)
// i odsyła je do strony głównej przez port.postMessage().
class RecorderProcessor extends AudioWorkletProcessor {
    process(inputs) {
        const channel = inputs[0][0]; // pierwsze wejście, pierwszy kanał (mono)
        if (channel) {
            this.port.postMessage(channel.slice(0)); // kopia, bo bufor jest używany ponownie
        }
        return true; // true = działaj dalej
    }
}

registerProcessor("recorder", RecorderProcessor);
