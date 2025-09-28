import requests
import pyaudio
import wave
import tempfile
import os

def record_audio(duration=5, sample_rate=16000):
    """Record audio from microphone"""
    print(f"🎤 Recording audio for {duration} seconds...")
    print("Speak now!")

    chunk = 1024
    format = pyaudio.paInt16
    channels = 1

    audio = pyaudio.PyAudio()

    stream = audio.open(
        format=format,
        channels=channels,
        rate=sample_rate,
        input=True,
        frames_per_buffer=chunk
    )

    frames = []

    for _ in range(0, int(sample_rate / chunk * duration)):
        data = stream.read(chunk)
        frames.append(data)

    stream.stop_stream()
    stream.close()
    audio.terminate()

    print("✅ Recording finished!")

    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
    with wave.open(temp_file.name, 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(audio.get_sample_size(format))
        wf.setframerate(sample_rate)
        wf.writeframes(b''.join(frames))

    return temp_file.name

def test_whisper_api_with_recording():
    """Test the Whisper API endpoint with microphone recording"""
    url = "http://localhost:8000/api/v1/whisper/transcribe"

    # Record audio
    audio_file_path = record_audio()

    try:
        with open(audio_file_path, 'rb') as audio_file:
            files = {
                'file': ('recording.wav', audio_file, 'audio/wav')
            }

            data = {
                'model': 'whisper-1',
                'response_format': 'json'
            }

            print("🚀 Sending to Whisper API...")
            response = requests.post(url, files=files, data=data)

            print(f"Status Code: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print("✅ Whisper API is working!")
                print(f"Transcription: {result.get('text', 'No text returned')}")
                return True
            else:
                print("❌ Whisper API test failed")
                print(f"Response: {response.text}")
                return False

    except Exception as e:
        print(f"❌ Error testing Whisper API: {e}")
        return False
    finally:
        # Clean up temp file
        try:
            os.unlink(audio_file_path)
        except:
            pass

if __name__ == "__main__":
    test_whisper_api_with_recording()