# 🎙 Voxtral TTS — Local Voice Clone Web UI
### Ultra-Premium Fast Local Voice Cloning · Free Forever · Ready for Production

Powered by Mistral's **Voxtral-4B-TTS** architecture, this project allows you to run state-of-the-art voice replication **entirely offline** on your Mac. It wraps the powerful F5-TTS foundation in a **gorgeous glassmorphic web UI** with real-time feedback, single/batch modes, and seamless MP3 exporting.

### Built For and Branded By
**Mr Kyaw Zin Tun | Founder**
*Specialties:* N8N • Make.com • Network • Cloud • Mail
*Contact:* [itsolutions.mm@gmail.com](mailto:itsolutions.mm@gmail.com) | [WhatsApp: +66949567820](https://wa.me/66949567820)

---

## 🔥 Key Features

- **Gorgeous Glassmorphism UI**: A hyper-animated, visually stunning web dashboard.
- **Works Offline**: All cloning logic executes on your machine. No APIs, no cloud.
- **Reference-Free Fallback**: You can generate voice purely from text without uploading an audio file—our engine binds a preloaded system voice for you.
- **Hardware Acceleration**: Automatically selects Mac M-Series MPS for lightning-fast inference, falling back to CPU for ultimate stability.
- **Direct ZIP Export**: Download your entire batch of synthesized dialogue lines at once cleanly into an archive.

---

## 🚀 Quick Start / Workflow

### 1. Easy One-Time Setup
Simply install the dependencies inside an isolated python environment (meaning your core Mac system stays clean).

```bash
cd "Voice Clone"
bash install.sh
```

*(First run will download the ~8 GB Voxtral model cache to `~/.cache/huggingface/hub`)*

### 2. Start the Local Server
Instead of managing raw python scripts, launch the server using our streamlined script:

```bash
bash start.sh
```

Wait until your terminal says `* Running on http://0.0.0.0:5050` and then simply open your browser to **[http://localhost:5050](http://localhost:5050)**.

### 3. Using the Web Interface
- **Drop & Clone**: Drop a 3-second reference MP3, type your script in the text box, and hit **Generate Voice Clone**.
- **Instant Download**: Completed generations pop up with playback cards and a glowing High-Quality "Download MP3" button.
- **Batch Processing**: Switch to "Batch Script", paste an entire article or script (one sentence per line), and download everything at once as a `.zip`.

---

## ⚙️ How It Works (Behind the Scenes)
- `index.html`: Contains the robust, hyper-optimized frontend complete with layout transitions, hover glow effects, SSE (server-sent events) progress bars, and custom audio players dynamically injected into the DOM.
- `app.py`: Triggers python workers asynchronously in the backend, serving a live websocket to map synthesis progress back to the UI seamlessly.
- `voice_clone.py`: The core ML logic relying strictly on `mistral-inference` taking advantage of `torch.mps` for lightning rendering.

---

## 🎯 Important Tips
1. Keep reference files under 15 seconds.
2. The UI is completely responsive; it works as well grouped next to your code editor as it does full screen.
3. Don't worry about accidentally dropping unsupported files—the frontend securely handles and validates audio drops automatically.

---

*Open Source under CC BY-NC · Enjoy limitless offline voice cloning!*
