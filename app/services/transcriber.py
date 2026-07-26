import os
import json
import subprocess
import httpx
from app.config import get_settings

settings = get_settings()


class Transcriber:
    def __init__(self):
        self.assemblyai_key = settings.assemblyai_api_key
        self.whisper_model = settings.whisper_model

    async def download_audio(self, url: str, output_path: str) -> str:
        if "youtube.com" in url or "youtu.be" in url:
            return await self._download_youtube(url, output_path)
        else:
            return await self._download_direct(url, output_path)

    async def _download_youtube(self, url: str, output_path: str) -> str:
        output_file = os.path.join(output_path, "audio.mp3")
        cmd = [
            "yt-dlp",
            "-x", "--audio-format", "mp3",
            "--audio-quality", "5",
            "-o", output_file,
            url,
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await proc.communicate()

        if os.path.exists(output_file):
            return output_file

        for f in os.listdir(output_path):
            if f.endswith(".mp3") or f.endswith(".m4a") or f.endswith(".webm"):
                return os.path.join(output_path, f)

        raise FileNotFoundError(f"Failed to download audio from {url}")

    async def _download_direct(self, url: str, output_path: str) -> str:
        output_file = os.path.join(output_path, "audio.mp3")
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, timeout=120, follow_redirects=True)
            with open(output_file, "wb") as f:
                f.write(resp.content)
        return output_file

    async def transcribe_with_whisper(self, audio_path: str) -> dict:
        import whisper
        model = whisper.load_model(self.whisper_model)
        result = model.transcribe(audio_path, verbose=False)

        segments = []
        for seg in result.get("segments", []):
            segments.append({
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"],
            })

        return {
            "full_text": result["text"],
            "language": result.get("language", "unknown"),
            "duration_seconds": segments[-1]["end"] if segments else 0,
            "segments": segments,
        }

    async def transcribe_with_assemblyai(self, audio_path: str) -> dict:
        headers = {"authorization": self.assemblyai_key}

        async with httpx.AsyncClient() as client:
            with open(audio_path, "rb") as f:
                upload_resp = await client.post(
                    "https://api.assemblyai.com/v2/upload",
                    headers=headers,
                    files={"file": f},
                    timeout=120,
                )
            audio_url = upload_resp.json()["upload_url"]

            transcript_resp = await client.post(
                "https://api.assemblyai.com/v2/transcript",
                headers=headers,
                json={"audio_url": audio_url, "speaker_labels": True},
                timeout=30,
            )
            transcript_id = transcript_resp.json()["id"]

            import asyncio
            for _ in range(60):
                await asyncio.sleep(5)
                status_resp = await client.get(
                    f"https://api.assemblyai.com/v2/transcript/{transcript_id}",
                    headers=headers,
                )
                status_data = status_resp.json()
                if status_data["status"] == "completed":
                    segments = []
                    for utt in status_data.get("utterances", []):
                        segments.append({
                            "start": utt["start"] / 1000,
                            "end": utt["end"] / 1000,
                            "text": utt["text"],
                            "speaker": utt.get("speaker", "A"),
                        })
                    return {
                        "full_text": status_data["text"],
                        "language": status_data.get("language_code", "unknown"),
                        "duration_seconds": max(s["end"] for s in segments) if segments else 0,
                        "segments": segments,
                    }
                elif status_data["status"] == "error":
                    raise Exception(f"AssemblyAI error: {status_data.get('error')}")

            raise TimeoutError("AssemblyAI transcription timed out")

    async def transcribe(self, audio_path: str) -> dict:
        if self.assemblyai_key:
            return await self.transcribe_with_assemblyai(audio_path)
        return await self.transcribe_with_whisper(audio_path)


import asyncio
