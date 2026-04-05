import asyncio
import websockets
import whisper
from TTS.api import TTS
import os
import numpy as np

# -----------------------------
# Load models (only once)
# -----------------------------
print("Loading Whisper model...")
stt_model = whisper.load_model("base")

print("Loading TTS model...")
tts_model = TTS(model_name="tts_models/en/ljspeech/tacotron2-DDC")

# -----------------------------
# Dummy LangGraph (replace later)
# -----------------------------
def call_langgraph(user_text):
    print("Sending to LangGraph:", user_text)
    
    # Replace this with your real LangGraph
    response = f"AI Question: Explain more about -> {user_text}"
    
    return response

# -----------------------------
# Convert audio buffer to text
# -----------------------------
def speech_to_text(audio_bytes):
    audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    result = stt_model.transcribe(audio_np)
    return result["text"]

# -----------------------------
# Convert text to audio
# -----------------------------
def text_to_speech(text, output_file):
    tts_model.tts_to_file(text=text, file_path=output_file)

# -----------------------------
# WebSocket handler
# -----------------------------
async def handler(websocket):
    print("Client connected ✅")

    audio_buffer = []

    try:
        while True:
            data = await websocket.recv()

            # -----------------------------
            # If frontend sends "END"
            # -----------------------------
            if isinstance(data, str) and data == "END":
                print("End of speech detected 🎤")

                # Get audio bytes
                audio_bytes = b''.join(audio_buffer)

                # Clear buffer
                audio_buffer = []

                # -----------------------------
                # STT
                # -----------------------------
                text = speech_to_text(audio_bytes)
                print("User said:", text)

                # Send transcript (optional)
                await websocket.send(f"TRANSCRIPT:{text}")

                # -----------------------------
                # LangGraph
                # -----------------------------
                response_text = call_langgraph(text)
                print("AI response:", response_text)

                # -----------------------------
                # TTS
                # -----------------------------
                output_file = "output.wav"
                text_to_speech(response_text, output_file)

                # -----------------------------
                # Send audio back in chunks
                # -----------------------------
                with open(output_file, "rb") as f:
                    while True:
                        chunk = f.read(1024)
                        if not chunk:
                            break
                        await websocket.send(chunk)

                # Signal end of audio
                await websocket.send("AUDIO_END")

            else:
                # -----------------------------
                # Receive audio chunk
                # -----------------------------
                audio_buffer.append(data)

    except websockets.exceptions.ConnectionClosed:
        print("Client disconnected ❌")


# -----------------------------
# Start server
# -----------------------------
async def main():
    print("Starting WebSocket server 🚀")
    async with websockets.serve(handler, "localhost", 8767):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())