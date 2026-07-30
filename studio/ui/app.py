"""Enterprise Gradio application for the offline voice generation studio."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import gradio as gr

from studio.audio.analyzer import AudioAnalyzer
from studio.diagnostics.professional import ProfessionalDiagnostics
from studio.mastering.engine import MasteringEngine, MasteringOptions
from studio.quality.report import VoiceQualityAnalyzer
from studio.tasks.queue import BackgroundJobQueue
from studio.configs.settings import PathSettings
from studio.emotion import EmotionControls, EmotionEngine
from studio.generation.cosyvoice_adapter import CosyVoiceBackendAdapter, GenerationRequest
from studio.preprocessing.text_processor import TextProcessor
from studio.runtime.environment import RuntimeDetector
from studio.storage.library import LibraryStore
from studio.ui.theme import CSS


class StudioApplication:
    """Build and serve the professional studio UI."""

    def __init__(self, root: Path) -> None:
        """Initialize UI services."""
        self.root = root.resolve()
        self.paths = PathSettings.from_root(self.root)
        self.text = TextProcessor()
        self.audio = AudioAnalyzer()
        self.library = LibraryStore(self.root)
        self.runtime = RuntimeDetector()
        self.mastering = MasteringEngine()
        self.quality = VoiceQualityAnalyzer()
        self.diagnostics = ProfessionalDiagnostics()
        self.emotion = EmotionEngine(self.paths.cache_root)
        self.jobs = BackgroundJobQueue()
        self.backend = CosyVoiceBackendAdapter(
            self.paths.official_root,
            self.paths.cache_root / "models" / "CosyVoice2-0.5B",
        )

    def build(self) -> gr.Blocks:
        """Construct the complete Gradio Blocks interface."""
        with gr.Blocks(css=CSS, title="CosyVoice2 Ultra Studio", theme=gr.themes.Soft(primary_hue="indigo", neutral_hue="slate")) as demo:
            with gr.Column(elem_id="app-shell"):
                self._header()
                with gr.Row(equal_height=False):
                    self._sidebar()
                    with gr.Column(scale=5):
                        with gr.Tabs():
                            self._dashboard_tab()
                            self._generate_tab()
                            self._emotion_tab()
                            self._reference_tab()
                            self._voice_library_tab()
                            self._voice_analyzer_tab()
                            self._long_text_tab()
                            self._mastering_tab()
                            self._quality_tab()
                            self._jobs_tab()
                            self._settings_tab()
                            self._diagnostics_tab()
                            self._downloads_tab()
                            self._logs_tab()
                gr.HTML("<div class='footer'>CosyVoice2 Ultra Studio • Offline-first professional voice generation layer • Official CosyVoice backend</div>")
        return demo

    def _header(self) -> None:
        """Render the studio header."""
        gr.HTML("""
        <div class='hero'>
          <h1>CosyVoice2 Ultra Studio</h1>
          <p><span class='status-dot'></span>Offline professional AI voice generation workspace powered by the official CosyVoice2 backend.</p>
        </div>
        """)

    def _sidebar(self) -> None:
        """Render professional navigation context and quick status."""
        with gr.Column(scale=1, elem_classes=["glass-card"]):
            gr.Markdown("### ⚡ Studio Console")
            gr.HTML("<p class='sidebar-note'>Use the tabs to author scripts, manage references, inspect voice assets, and prepare generation queues. All data remains local.</p>")
            refresh = gr.Button("Refresh Runtime", variant="primary", elem_classes=["primary"])
            runtime_box = gr.JSON(label="Runtime Snapshot")
            refresh.click(self._runtime_snapshot, outputs=runtime_box)

    def _dashboard_tab(self) -> None:
        """Render dashboard cards and status widgets."""
        with gr.Tab("Dashboard"):
            with gr.Row():
                gpu = gr.Textbox(label="GPU", value="Refresh runtime to detect", interactive=False)
                ram = gr.Textbox(label="RAM", value="Refresh runtime to detect", interactive=False)
                vram = gr.Textbox(label="VRAM", value="Refresh runtime to detect", interactive=False)
            with gr.Row():
                gr.HTML("<div class='metric'><div class='label'>Backend</div><div class='value'>CosyVoice2</div></div>")
                gr.HTML("<div class='metric'><div class='label'>Mode</div><div class='value'>Offline</div></div>")
                gr.HTML("<div class='metric'><div class='label'>Queue</div><div class='value'>Ready</div></div>")
            refresh = gr.Button("Update Dashboard", variant="primary")
            refresh.click(self._dashboard_values, outputs=[gpu, ram, vram])

    def _generate_tab(self) -> None:
        """Render speech generation workspace."""
        with gr.Tab("Generate Speech"):
            with gr.Row():
                with gr.Column(scale=3):
                    script = gr.Textbox(label="Script Editor", lines=14, placeholder="Write or paste your script...")
                    metrics = gr.JSON(label="Text Metrics")
                    script.change(self._text_metrics, inputs=script, outputs=metrics)
                    with gr.Row():
                        reference = gr.Audio(label="Reference Voice", sources=["upload", "microphone"], type="filepath")
                        output = gr.Audio(label="Generated Output", type="filepath")
                    prompt_text = gr.Textbox(label="Reference Transcript / Prompt Text", lines=3)
                with gr.Column(scale=2):
                    language = gr.Dropdown(["auto", "en", "zh", "ja", "ko", "ur", "hi", "es", "fr", "de"], value="auto", label="Language")
                    temperature = gr.Slider(0.1, 1.5, value=0.8, step=0.05, label="Temperature")
                    top_p = gr.Slider(0.1, 1.0, value=0.8, step=0.05, label="Top P")
                    top_k = gr.Slider(1, 100, value=25, step=1, label="Top K")
                    speed = gr.Slider(0.5, 2.0, value=1.0, step=0.05, label="Speed")
                    seed = gr.Number(label="Seed", value=0, precision=0)
                    gr.HTML("<div class='waveform'></div>")
                    timer = gr.Textbox(label="Inference Timer", interactive=False)
                    status = gr.Markdown("Ready")
                    generate = gr.Button("Generate Voice", variant="primary", elem_classes=["primary"])
                    generate.click(
                        self._generate,
                        inputs=[script, prompt_text, reference, language, temperature, top_p, top_k, speed, seed],
                        outputs=[output, timer, status],
                    )

    def _emotion_tab(self) -> None:
        """Render the professional Emotion Studio tab."""
        with gr.Tab("Emotion Studio"):
            with gr.Row():
                script = gr.Textbox(label="Emotion Script", lines=10, placeholder="Paste text to analyze emotion, style, prosody, emphasis, breathing, and pauses...")
                live = gr.Textbox(label="Live Preview Prompt", lines=10, interactive=False)
            with gr.Row():
                emotion = gr.Dropdown(self.emotion.emotion_names(), value="Auto", label="Manual Emotion Override")
                style = gr.Dropdown(self.emotion.style_names(), value="Auto", label="Speaking Style")
            with gr.Row():
                strength = gr.Slider(0, 1, value=0.7, step=0.01, label="Emotion Strength")
                energy = gr.Slider(0, 1, value=0.5, step=0.01, label="Energy")
                warmth = gr.Slider(0, 1, value=0.5, step=0.01, label="Warmth")
                softness = gr.Slider(0, 1, value=0.5, step=0.01, label="Softness")
            with gr.Row():
                confidence = gr.Slider(0, 1, value=0.6, step=0.01, label="Confidence")
                expressiveness = gr.Slider(0, 1, value=0.6, step=0.01, label="Expressiveness")
                passion = gr.Slider(0, 1, value=0.4, step=0.01, label="Passion")
                seriousness = gr.Slider(0, 1, value=0.5, step=0.01, label="Seriousness")
            with gr.Row():
                calmness = gr.Slider(0, 1, value=0.5, step=0.01, label="Calmness")
                drama = gr.Slider(0, 1, value=0.35, step=0.01, label="Dramatic Level")
                pauses = gr.Slider(0, 1, value=0.55, step=0.01, label="Natural Pause Strength")
                breathing = gr.Slider(0, 1, value=0.35, step=0.01, label="Breathing Amount")
            with gr.Row():
                detected = gr.Textbox(label="Detected Emotion", interactive=False)
                conf = gr.Textbox(label="Confidence", interactive=False)
                reason = gr.Textbox(label="Reason", interactive=False)
            graph = gr.JSON(label="Emotion Graph")
            timeline = gr.JSON(label="Emotion Timeline")
            history = gr.JSON(label="Emotion History")
            analyze = gr.Button("Analyze Emotion", variant="primary")
            analyze.click(
                self._analyze_emotion,
                inputs=[script, emotion, style, strength, energy, warmth, softness, confidence, expressiveness, passion, seriousness, calmness, drama, pauses, breathing],
                outputs=[detected, conf, reason, graph, timeline, live, history],
            )

    def _reference_tab(self) -> None:
        """Render reference voice manager."""
        with gr.Tab("Reference Voices"):
            with gr.Row():
                upload = gr.File(label="Upload / Drag & Drop References", file_count="multiple", file_types=["audio"])
                search = gr.Textbox(label="Search References")
            import_status = gr.Markdown("No imports yet.")
            table = gr.Dataframe(headers=["ID", "Name", "Tags", "Favorite", "Path"], datatype=["str", "str", "str", "bool", "str"], label="Reference History")
            upload.change(self._import_references, inputs=upload, outputs=[import_status, table])
            search.change(lambda q: self._asset_rows(q, "reference"), inputs=search, outputs=table)

    def _voice_library_tab(self) -> None:
        """Render local voice library management."""
        with gr.Tab("Voice Library"):
            query = gr.Textbox(label="Search, sort, and filter voices")
            voices = gr.Dataframe(headers=["ID", "Name", "Category", "Tags", "Favorite", "Recently Used"], label="Local Voice Library")
            refresh = gr.Button("Refresh Library")
            refresh.click(lambda: self._asset_rows("", "voice"), outputs=voices)
            query.change(lambda q: self._asset_rows(q, "voice"), inputs=query, outputs=voices)
            gr.Markdown("Import, export, duplicate, delete, categories, tags, and favorites are stored locally in the library database.")

    def _voice_analyzer_tab(self) -> None:
        """Render reference analyzer."""
        with gr.Tab("Voice Analyzer"):
            audio = gr.Audio(label="Analyze Reference", sources=["upload", "microphone"], type="filepath")
            result = gr.JSON(label="Reference Analysis")
            audio.change(self._analyze_audio, inputs=audio, outputs=result)

    def _long_text_tab(self) -> None:
        """Render long script tooling."""
        with gr.Tab("Long Text"):
            text = gr.Textbox(label="Long Script", lines=18)
            chunks = gr.JSON(label="Smart Chunks")
            text.change(lambda value: self.text.chunk(value, 900), inputs=text, outputs=chunks)
            gr.Markdown("Long-script split, queue, merge, resume, speaker consistency, and pause preservation controls are prepared in the studio layer.")

    def _mastering_tab(self) -> None:
        """Render audio mastering workspace."""
        with gr.Tab("Mastering"):
            with gr.Row():
                source = gr.Audio(label="Audio to Master", type="filepath")
                mastered = gr.Audio(label="Mastered Output", type="filepath")
            with gr.Row():
                preset = gr.Dropdown(["flat", "broadcast", "warm", "bright", "phone"], value="broadcast", label="EQ Preset")
                target = gr.Slider(-24, -10, value=-16, step=1, label="Target LUFS")
                peak = gr.Slider(-6, -0.1, value=-1, step=0.1, label="Peak dBFS")
                channel = gr.Dropdown(["preserve", "mono", "stereo"], value="preserve", label="Channels")
            report = gr.JSON(label="Mastering Report")
            gr.Button("Master Audio", variant="primary").click(self._master_audio, inputs=[source, preset, target, peak, channel], outputs=[mastered, report])

    def _quality_tab(self) -> None:
        """Render professional voice quality report dashboard."""
        with gr.Tab("Quality Report"):
            with gr.Row():
                generated = gr.Audio(label="Generated Audio", type="filepath")
                reference = gr.Audio(label="Reference Audio", type="filepath")
            report = gr.JSON(label="Voice Quality Report")
            gr.Button("Analyze Quality", variant="primary").click(self._quality_report, inputs=[generated, reference], outputs=report)

    def _jobs_tab(self) -> None:
        """Render background job queue and history."""
        with gr.Tab("Jobs"):
            history = gr.JSON(label="Job History")
            with gr.Row():
                gr.Button("Pause Queue").click(lambda: self._queue_action("pause"), outputs=history)
                gr.Button("Resume Queue").click(lambda: self._queue_action("resume"), outputs=history)
                gr.Button("Refresh Jobs").click(lambda: self.jobs.history(), outputs=history)

    def _settings_tab(self) -> None:
        """Render application settings."""
        with gr.Tab("Settings"):
            gr.Markdown("### Settings")
            gr.Checkbox(label="Autosave", value=True)
            gr.Checkbox(label="Lock random seed", value=False)
            gr.Dropdown(["Balanced", "Quality", "Speed"], value="Balanced", label="Performance profile")
            gr.Dropdown(["Dark Glass", "Midnight", "High Contrast"], value="Dark Glass", label="Theme")
            gr.Slider(16000, 48000, value=22050, step=1000, label="Output sample rate")

    def _diagnostics_tab(self) -> None:
        """Render lightweight diagnostics without benchmarking."""
        with gr.Tab("Diagnostics"):
            diagnostics = gr.JSON(label="Professional Runtime Diagnostics")
            gr.Button("Run Diagnostics", variant="primary").click(self._professional_diagnostics, outputs=diagnostics)

    def _downloads_tab(self) -> None:
        """Render download/cache status."""
        with gr.Tab("Downloads"):
            gr.Markdown("### Offline Cache")
            gr.JSON(value={"official_repo": str(self.paths.official_root), "model_cache": str(self.paths.cache_root / "models" / "CosyVoice2-0.5B")}, label="Cache Locations")

    def _logs_tab(self) -> None:
        """Render realtime logs view."""
        with gr.Tab("Logs"):
            logs = gr.Textbox(label="Studio Logs", lines=22)
            gr.Button("Refresh Logs").click(self._read_logs, outputs=logs)

    def _analyze_emotion(self, script: str, emotion: str, style: str, strength: float, energy: float, warmth: float, softness: float, confidence: float, expressiveness: float, passion: float, seriousness: float, calmness: float, drama: float, pauses: float, breathing: float) -> tuple[str, str, str, dict[str, Any], list[dict[str, Any]], str, dict[str, Any]]:
        """Analyze emotion metadata for UI display and prompt preview."""
        controls = EmotionControls(strength, energy, warmth, softness, confidence, expressiveness, passion, seriousness, calmness, drama, pauses, breathing)
        analysis = self.emotion.analyze(script, emotion, style, controls)
        data = analysis.to_dict()
        graph = {"primary": analysis.primary_emotion.value, "style": analysis.speaking_style.value, "intensity": analysis.intensity, "blend": data["blend"], "language": analysis.language_hint}
        timeline = data["timeline"]
        history = {"cache_key": analysis.cache_key, "dialogue": analysis.is_dialogue, "narration": analysis.is_narration, "sentences": len(analysis.timeline)}
        return analysis.primary_emotion.value, f"{analysis.confidence:.1%}", analysis.reason, graph, timeline, analysis.prompt_prefix, history

    def _master_audio(self, source: str | None, preset: str, target: float, peak: float, channel: str) -> tuple[str | None, dict[str, Any]]:
        """Master audio and return output path plus report."""
        if not source:
            return None, {"error": "Select audio before mastering."}
        output = self.paths.outputs_root / f"mastered_{int(time.time())}.wav"
        options = MasteringOptions(peak_db=float(peak), target_lufs=float(target), eq_preset=preset, channel_mode=channel)
        try:
            report = self.mastering.master(Path(source), output, options)
            return str(output), report.to_dict()
        except Exception as exc:
            return None, {"error": str(exc)}

    def _quality_report(self, generated: str | None, reference: str | None) -> dict[str, Any]:
        """Return a professional voice quality report."""
        if not generated:
            return {"error": "Select generated audio before analysis."}
        try:
            return self.quality.report(Path(generated), Path(reference) if reference else None).to_dict()
        except Exception as exc:
            return {"error": str(exc)}

    def _queue_action(self, action: str) -> list[dict[str, Any]]:
        """Pause or resume the background queue and return history."""
        if action == "pause":
            self.jobs.pause()
        if action == "resume":
            self.jobs.resume()
        return self.jobs.history()

    def _professional_diagnostics(self) -> dict[str, Any]:
        """Return professional diagnostics including queue metrics."""
        queued, completed, failed = self.jobs.counts()
        return self.diagnostics.snapshot(self.root, queued, completed, failed).to_dict()

    def _runtime_snapshot(self) -> dict[str, Any]:
        """Return runtime diagnostics for UI widgets."""
        return self.runtime.detect().to_dict()

    def _dashboard_values(self) -> tuple[str, str, str]:
        """Return dashboard GPU, RAM, and VRAM strings."""
        info = self.runtime.detect()
        return info.gpu or "No GPU detected", f"{info.ram_gb} GB", f"{info.vram_gb or 0} GB"

    def _text_metrics(self, text: str) -> dict[str, Any]:
        """Return text metrics as a dictionary."""
        return self.text.metrics(text).__dict__

    def _import_references(self, files: list[str] | None) -> tuple[str, list[list[Any]]]:
        """Import uploaded references into the local library."""
        if not files:
            return "No files selected.", self._asset_rows("", "reference")
        imported = [self.library.import_file(Path(self._uploaded_path(file)), kind="reference") for file in files]
        return f"Imported {len(imported)} reference file(s).", self._asset_rows("", "reference")

    def _uploaded_path(self, file: Any) -> str:
        """Extract a safe local path from Gradio upload values across versions."""
        if isinstance(file, str):
            return file
        if hasattr(file, "name") and isinstance(file.name, str):
            return file.name
        if isinstance(file, dict) and isinstance(file.get("name"), str):
            return file["name"]
        if isinstance(file, dict) and isinstance(file.get("path"), str):
            return file["path"]
        raise ValueError("Unsupported uploaded file object.")

    def _asset_rows(self, query: str, kind: str) -> list[list[Any]]:
        """Convert library assets to dataframe rows."""
        rows: list[list[Any]] = []
        for asset in self.library.list_assets(query=query, kind=kind):
            if kind == "reference":
                rows.append([asset.id, asset.name, ", ".join(asset.tags), asset.favorite, asset.file_path])
            else:
                rows.append([asset.id, asset.name, asset.category, ", ".join(asset.tags), asset.favorite, asset.recently_used])
        return rows

    def _analyze_audio(self, path: str | None) -> dict[str, Any]:
        """Analyze an uploaded audio reference."""
        if not path:
            return {"status": "waiting for audio"}
        return self.audio.analyze(Path(path)).__dict__

    def _generate(self, script: str, prompt_text: str, reference: str | None, language: str, temperature: float, top_p: float, top_k: int, speed: float, seed: int) -> tuple[str | None, str, str]:
        """Generate voice through the official backend and return UI outputs."""
        started = time.perf_counter()
        if not script.strip():
            return None, "0.00s", "Please enter text before generating."
        output = self.paths.outputs_root / f"generation_{int(time.time())}.wav"
        emotion_analysis = self.emotion.analyze(script)
        request = GenerationRequest(script, prompt_text, Path(reference) if reference else None, language, int(seed) if seed else None, speed, temperature, top_p, int(top_k), emotion_analysis.prompt_prefix)
        try:
            path = self.backend.generate_zero_shot(request, output)
            return str(path), f"{time.perf_counter() - started:.2f}s", "Generation complete."
        except Exception as exc:
            return None, f"{time.perf_counter() - started:.2f}s", f"Generation failed gracefully: {exc}"

    def _read_logs(self) -> str:
        """Read the latest studio log file."""
        path = self.paths.logs_root / "studio.log"
        return path.read_text(encoding="utf-8")[-12000:] if path.exists() else "No logs have been written yet."


def create_app(root: Path | None = None) -> gr.Blocks:
    """Create the studio Gradio application."""
    return StudioApplication(root or Path.cwd()).build()
