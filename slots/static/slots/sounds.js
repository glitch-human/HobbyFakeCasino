// sounds.js - Synthesized Audio Engine
const AudioContext = window.AudioContext || window.webkitAudioContext;
const audioCtx = new AudioContext();

function playTone(freq, type, duration, vol = 0.1) {
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const osc = audioCtx.createOscillator();
    const gainNode = audioCtx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, audioCtx.currentTime);
    gainNode.gain.setValueAtTime(vol, audioCtx.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + duration);
    osc.connect(gainNode);
    gainNode.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + duration);
}

const SoundFX = {
    win: () => {
        playTone(523.25, 'sine', 0.1);
        setTimeout(() => playTone(659.25, 'sine', 0.1), 100);
        setTimeout(() => playTone(783.99, 'sine', 0.3), 200);
    },
    lose: () => {
        playTone(150, 'sawtooth', 0.3, 0.05);
        setTimeout(() => playTone(100, 'sawtooth', 0.4, 0.05), 150);
    },
    click: () => {
        playTone(800, 'square', 0.05, 0.02);
    },
    spin: () => {
        playTone(400, 'triangle', 0.05, 0.05);
    },
    cashout: () => {
        playTone(1200, 'square', 0.1, 0.05);
        setTimeout(() => playTone(1500, 'square', 0.2, 0.05), 100);
    }
};