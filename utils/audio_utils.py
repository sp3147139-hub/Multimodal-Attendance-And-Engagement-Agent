import wave
import struct
import math
import numpy as np
from pathlib import Path

def create_demo_lecture_audio(output_path, duration_seconds=20, sample_rate=16000):
    """
    Generates a realistic synthetic classroom WAV audio file.
    Includes alternating teacher speech acoustics, pause intervals, and student participation noise.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    num_samples = int(duration_seconds * sample_rate)
    samples = []

    for i in range(num_samples):
        t = float(i) / sample_rate

        # Simulate speech bursts: active from 0-6s, 8-14s, 16-20s (with silence pauses in between)
        is_speech_burst = (0 <= t < 6) or (8 <= t < 14) or (16 <= t < 20)
        
        if is_speech_burst:
            # Multi-harmonic vocal formant simulation (fundamental ~160 Hz + harmonics)
            f0 = 160.0 + 10.0 * math.sin(2 * math.pi * 1.5 * t)
            signal = (
                0.35 * math.sin(2 * math.pi * f0 * t) +
                0.20 * math.sin(2 * math.pi * 2 * f0 * t) +
                0.10 * math.sin(2 * math.pi * 3 * f0 * t) +
                0.02 * (np.random.rand() - 0.5)
            )
        else:
            # Classroom ambient silence / room acoustic floor
            signal = 0.005 * (np.random.rand() - 0.5)

        # Scale to 16-bit PCM integer
        pcm_val = int(np.clip(signal * 32767.0, -32768, 32767))
        samples.append(pcm_val)

    with wave.open(str(path), 'w') as wf:
        wf.setnchannels(1)  # Mono
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        raw_bytes = struct.pack(f'<{len(samples)}h', *samples)
        wf.writeframes(raw_bytes)

    return str(path)
