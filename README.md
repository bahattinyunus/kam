<p align="center">
  <img src="assets/kam_readme_hero.jpg" alt="KAM — Sovereign Autonomous Cognitive Engine" width="100%" />
</p>

<h1 align="center">K A M</h1>

<p align="center">
  <strong>%100 Yerel Bilişsel Zihin, Otonom Bilgisayar Ajanı ve Kendi Kendini Onaran Uç Sistem Motoru</strong>
</p>

<p align="center">
  <a href="https://huggingface.co/bahattinyunus"><img src="https://img.shields.io/badge/Hugging_Face-8_Sovereign_Models-FFD21E?style=flat-square&logo=huggingface&logoColor=black" alt="Hugging Face Fleet" /></a>
  <img src="https://img.shields.io/badge/Runtime-Air--Gapped_%7C_100%25_Local-0B0F19?style=flat-square" alt="Air-Gapped" />
  <img src="https://img.shields.io/badge/Core-C%2B%2B20_JIT_%C2%B7_eBPF_%3C12%CE%BCs-0EA5E9?style=flat-square" alt="C++20 JIT and eBPF" />
  <img src="https://img.shields.io/badge/Tests-87%2F87_Passing-10B981?style=flat-square" alt="Tests Passing" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-334155?style=flat-square" alt="Apache 2.0" /></a>
</p>

<p align="center">
  <em>"Dirlik nizamdadır; nizam ise aklın ve dirayetin bekçiliğindedir."</em> — <strong>Dede Korkut</strong><br/>
  <em>"To survive is to bound surprise, and to bound surprise is to minimize free energy."</em> — <strong>Karl Friston</strong>
</p>

---

## 1. KAM Nedir?

**KAM (v4.0 Sovereign OS)**; harici bulut API'lerine bağımlı olmadan çalışan, **yerel çok-modelli bilişsel zihni**, **tam yetkili otonom bilgisayar ajanını**, **Karl Friston Aktif Çıkarım ($F \to 0$) matematiğini** ve **bellek-içi C++20 JIT öz-onarımını** tek bir mimaride birleştiren egemen yapay zekâ işletim motorudur.

- **%100 Yerel & Gizli:** Tüm çıkarım, hafıza, oturumlar ve dosya analizleri kendi bilgisayarında (örn. RTX 5060 8 GB VRAM + 64 GB RAM) çalışır.
- **Sadece Sohbet Etmez, İcra Eder:** 6 adımlı kendini onaran **ReAct + CodeAct** döngüsüyle PowerShell, Python, Win32 pencere/fare/klavye, dosya sistemi, web araştırması, ekran görüntüsü ve sıcak-yüklemeli eklentileri (`plugins/*.py`) doğrudan çalıştırır.
- **Kendi Kendini Onarır:** Linux eBPF çekirdek kancaları (`< 12 μs`) anomalileri yakalar; iki aşamalı AST güvenlik kalkanından geçen C++20 kurtarma kodu `41.2 ms` içinde bellek-içi JIT derlenerek sisteme yamalanır.

---

## 2. Hangi Modelleri Nasıl Geliştirdik?

KAM tek bir modele bağımlı değildir; **3 farklı geliştirme hattından** oluşan **8-modelli hibrit bir filo** kullanır:

### A. Özelleştirilmiş Yerel LLM Filosu (7 GGUF Modeli — `20.83 GB`)
Açık ağırlıklı temel modeller (**Qwen3-8B**, **Qwen2.5-7B**, **DeepSeek-R1-7B**, **Qwen2.5-Coder-7B** ve **1.5B** mikro-uç sürümleri); doğrudan ham hâlde kullanılmak yerine şu yöntemle **KAM bilişsel kimliğine ve görev uzmanlığına** göre derlenmiştir:
1. **Sistem Anayasası & Türkçe Belâgat Derlemesi (`models/Modelfile.*`):** `scripts/train_kam_persona.py` ve `scripts/compile_advanced_turkish_brain.py` ile her modele özel sistem anayasası, Türkçe few-shot örnekleri, `<codeact>` / `<tool_call>` protokolü ve donanım parametreleri (`num_ctx=16384`, `num_gpu=99`) gömülür.
2. **BM25/TF-IDF Bilgi Tabanı & Epizodik Bellek Destekli RAG:** Modeller; `data/kam_lore_dataset.json`, `data/kam_master_dataset.json` ve `data/kam_turkish_intelligence_corpus.json` üzerinden BM25/TF-IDF ile doğrulanmış bilgi çeker; `"hatırla: ..."` gibi ifadeleri `data/kam_episodic_memory.json` içine kalıcı olarak mühürler.
3. **5-Modelli Bilişsel Kurul (`kam:council`):** `python/kam/cognitive_council.py` gelen istemi analiz ederek kod görevini `kam:coder`'a, derin matematik/ispatı `kam:r1`'e, görsel analizi `qwen2.5vl:7b`/`kam:apex`'e, genel Türkçe komutasını `kam:7b`/`kam:apex`'e, termal stres/düşük RAM durumunu `1.5B` modellere yönlendirir.

### B. Sıfırdan Eğitilen Özel Nöral Çekirdek (`KAM-Edge-MoE-v2` — BitNet b1.58)
Büyük dil modellerinin sığmadığı mikro-uç donanımlar ve milisaniyelik refleks kararları için **sıfırdan tasarlanıp eğitilen** özel mimaridir (`python/kam/models/liquid_moe.py` & `scripts/train_edge_apex_bitnet.py`):
- **Mimari:** **Tri-Hybrid Omurga** (`Conv1D` + Kayan Pencere Dikkat `SWA` + 4. Derece Runge-Kutta `RK4` Sıvı Sinir Ağı `LTC`) + **8 Seyrek Uzmanlı MoE (Top-2)** + **3 Görev Başlığı** (Kriz Politikası, Bilişsel EW Radar Sınıflandırma, CBF Güvenlik Marjı).
- **Niceleme (Quantization):** **BitNet b1.58** üçlü ağırlıklarına (`{-1, 0, +1}`) sıkıştırılarak `models/kam_edge_apex_b158.bin` (848 parametre, `10.13x` sıkıştırma) olarak dışa aktarılır.

### C. Egemen Model Filosu Tablosu (Hugging Face)

| Model | Temel / Mimari | Boyut | Geliştirme & Rol | Çalıştır |
| :--- | :--- | :---: | :--- | :--- |
| [**`kam:apex`**](https://huggingface.co/bahattinyunus/kam-apex-8b-gguf) | Qwen3-8B | `5.20 GB` | **Başbuğ:** Hibrit `<think>` düşünen ana komuta & ajan zihni (`%100 GPU`) | `ollama run hf.co/bahattinyunus/kam-apex-8b-gguf` |
| [**`kam:7b`**](https://huggingface.co/bahattinyunus/kam-7b-gguf) | Qwen2.5-7B | `4.68 GB` | **Ulu Kam:** 16K bağlamlı duru Türkçe & Aktif Çıkarım komuta zihni | `ollama run hf.co/bahattinyunus/kam-7b-gguf` |
| [**`kam:r1`**](https://huggingface.co/bahattinyunus/kam-r1-gguf) | DeepSeek-R1-7B | `4.68 GB` | **Baş Bilge:** Zincirleme akıl yürütme (`<think>` CoT), matematik & CLF/CBF ispat | `ollama run hf.co/bahattinyunus/kam-r1-gguf` |
| [**`kam:coder`**](https://huggingface.co/bahattinyunus/kam-coder-7b-gguf) | Qwen2.5-Coder-7B | `4.68 GB` | **Ulu Demirci:** C++20 JIT, Linux eBPF, CUDA & sistem mühendisliği | `ollama run hf.co/bahattinyunus/kam-coder-7b-gguf` |
| [**`kam:r1-nano`**](https://huggingface.co/bahattinyunus/kam-r1-nano-1.5b-gguf) | DeepSeek-R1-1.5B | `1.10 GB` | **Taktik Bilge:** Kısıtlı donanım (`>85°C`, 1.5 GB RAM) CoT muhakeme | `ollama run hf.co/bahattinyunus/kam-r1-nano-1.5b-gguf` |
| [**`kam:coder-nano`**](https://huggingface.co/bahattinyunus/kam-coder-nano-1.5b-gguf) | Qwen2.5-Coder-1.5B | `986 MB` | **Taktik Demirci:** Mikro-uç AST-güvenli C++20 JIT sentezi | `ollama run hf.co/bahattinyunus/kam-coder-nano-1.5b-gguf` |
| [**`kam:1.5b`**](https://huggingface.co/bahattinyunus/kam-1.5b-edge-gguf) | Qwen2.5-1.5B | `986 MB` | **Uç Gözcü:** Ultra-hafif uç zihin & öz-spekülatif taslak motoru | `ollama run hf.co/bahattinyunus/kam-1.5b-edge-gguf` |
| [**`KAM-Edge-MoE`**](https://huggingface.co/bahattinyunus/kam-edge-moe-b158) | RK4 Liquid-SSM MoE | `848 Param` | **Refleks Çekirdek:** Sıfırdan eğitilmiş BitNet b1.58 `{-1,0,+1}` çekirdek | `python scripts/train_edge_apex_bitnet.py` |

---

## 3. Sistem Mimarisi Nasıl Çalışıyor?

<p align="center">
  <img src="assets/kam_readme_architecture.jpg" alt="KAM Cognitive Core Architecture" width="100%" />
</p>

KAM birbirinden temiz sınırlarla ayrılmış **5 ana katmandan** oluşur:

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│  1. ARAYÜZ & KOMUTA KATMANI                                                 │
│  Web UI (Quiet Power) · PyQt6 Masaüstü · CLI · JSON-RPC 2.0 MCP Sunucusu   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  2. BİLİŞSEL ZİHİN, PERSONA & BELLEK KATMANI (python/kam/real_llm.py)      │
│  • 6-Adımlı ReAct + CodeAct Öz-Onarım Döngüsü  • 4 Dinamik Persona Profili │
│  • Multimodal Görsel (Ollama Vision / Gemini)  • BM25 RAG & Epizodik Hafıza│
│  • 5-Modelli Bilişsel Kurul (cognitive_council.py)                          │
└──────────────────┬───────────────────────────────────────┬──────────────────┘
                   ▼                                       ▼
┌────────────────────────────────────┐   ┌────────────────────────────────────┐
│  3. OTONOM BİLGİSAYAR HÂKİMİYETİ   │   │  4. ÇEKİRDEK ÖZ-ONARIM & SAVUNMA   │
│  • autonomous_agent.py (40+ Araç)  │   │  • ebpf_hooks/ (<12 μs Telemetri)  │
│    Win32 UIA · Shell · Python · Web│   │  • active_inference.py (F → 0, G)  │
│  • plugin_manager.py (plugins/*.py)│   │  • lyapunov_controller.py (CLF)    │
│  • scheduler_engine.py (Zamanlayıcı│   │  • code_mutator.py (AST + C++20 JIT│
│  • workflow_engine.py & audit_eng. │   │    41.2 ms Hot-Patch)              │
│  • HostSafetyShield (Yıkım Kalkanı)│   │  • EW Radar · C2 DAG · CBF · BFT   │
└────────────────────────────────────┘   └────────────────────────────────────┘
```

### Katmanların Kod Karşılıkları (Repo Haritası)

| Dizin / Modül | Sorumluluk |
| :--- | :--- |
| `python/kam/real_llm.py` | `UniversalLLMClient`: 6 adımlı ReAct/CodeAct döngüsü, Multimodal Base64 görsel aktarımı, 4 Persona (`sovereign`, `engineer`, `secops`, `minimal`), otomatik epizodik bellek yakalama, 16K bağlam bütçesi ve iptal (`abort_event`) |
| `python/kam/autonomous_agent.py` | `KamAutonomousAgent`: Gerçek OneDrive/Shell32 masaüstü çözümleme, 40+ Win32/PowerShell/Python `host.*` aracı, `HostSafetyShield` güvenlik kalkanı, akıllı çalışma alanı araması, UTF-8 pano & Windows bildirimleri |
| `python/kam/plugin_manager.py` + `plugins/` | `KamPluginManager`: `plugins/*.py` eklentilerini hata izolasyonuyla sıcak-yükleme (`Ctrl+R` veya `/api/plugins/reload`) |
| `python/kam/scheduler_engine.py` | `KamSchedulerEngine`: Kalıcı (`data/kam_schedules.json`) tek seferlik ve periyodik görev/hatırlatıcı zamanlayıcısı |
| `python/kam/cognitive_council.py` & `knowledge_engine.py` | 5-modelli uzman yönlendirici (Vision & 14B donanım katmanları dahil) ve BM25/TF-IDF yerel bilgi motoru |
| `python/kam/web_server.py` + `web/` | Thread-safe HTTP/SSE sunucusu (`/api/chat/stream`, `/api/sessions`, `/api/upload`, `/api/memories`, `/api/schedules`, `/api/plugins`, `/api/personas`, `/api/workflows`, `/api/doctor`) ve Quiet Power Web Arayüzü |
| `python/kam/desktop_app.py` | PyQt6 yerel masaüstü komuta merkezi (60 FPS osiloskop, 15 kriz simülatörü, sürükle-bırak dosya/görsel, SAPI TTS, canlı CPU/RAM/GPU) |
| `core/` · `ebpf_hooks/` · `active_inference/` | C++20 deterministik `MemoryArena`, kilitlenmesiz SPSC `RingBuffer`, Linux eBPF C kancaları ve Aktif Çıkarım çekirdeği |
| `python/kam/*` (Savunma Modülleri) | `ew_cognitive_radar.py`, `intent_c2_orchestrator.py`, `neuro_symbolic_shield.py`, `byzantine_pqc_swarm.py`, `terrain_matching_trn.py`, `actuator_reconfigurator.py`, `covert_fso_comm.py`, `radiation_ecc_scrubber.py`, `differential_game_evasion.py` |

---

## 4. Quiet Power Komuta Arayüzü & Multimodal Yetenekler

<p align="center">
  <img src="assets/kam_readme_cockpit.jpg" alt="KAM Quiet Power Command Center" width="100%" />
</p>

<p align="center">
  <img src="assets/kam_v4_multimodal_os.jpg" alt="KAM v4.0 Multimodal Vision & Sovereign OS" width="49%" />
  <img src="assets/kam_v4_plugin_ecosystem.jpg" alt="KAM v4.0 Hot-Loadable Plugin & Fleet Ecosystem" width="49%" />
</p>

- **Multimodal Görsel Analiz:** `.png/.jpg/.webp` görselleri sürükleyip bırak; magic-byte doğrulamasıyla güvenle yüklenir ve doğrudan Vision modeline aktarılır.
- **Sıcak-Yüklemeli Eklentiler (`plugins/*.py`):** Kendi Python aracını `plugins/` klasörüne bırak, yeniden başlatmadan canlı yükle.
- **Kalıcı Çoklu Oturum & Canlı Önizleme:** Sol çekmecede oturum arama/geçiş, HTML/SVG kod bloklarında `sandbox="allow-scripts"` canlı yan önizleme, Türkçe sesli komut (mikrofon) + TTS ve `Ctrl+K` komut paleti.

---

## 5. Hızlı Başlangıç & Doğrulama

```bash
git clone https://github.com/bahattinyunus/kam.git
cd kam
```

- **Web Komuta Merkezi:**
  ```bash
  python web_ui.py        # -> http://127.0.0.1:8080
  ```
- **Yerel Masaüstü Uygulaması (PyQt6):**
  ```bash
  python desktop_ui.py
  ```
- **CLI, Sağlık Denetimi & Test Paketi:**
  ```bash
  python cli.py --help
  python -m unittest discover -s tests -v   # 87/87 OK
  ```

---

## 6. Derin Dokümantasyon

- [Mimari Spesifikasyon](docs/ARCHITECTURE.md)
- [Felsefe: Kut, Dirlik, Basiret ve Serbest Enerji](docs/PHILOSOPHY.md)
- [JSON-RPC 2.0 MCP Sunucu Protokolü](docs/MCP_SPEC.md)
- [Yol Haritası](docs/ROADMAP.md)

---

<p align="center">
  <img src="assets/kam_logo.png" alt="KAM" width="44" style="border-radius: 10px;" /><br/>
  <strong>Baş Mimar:</strong> <a href="https://github.com/bahattinyunus">Bahattin Yunus ÇETİN (@bahattinyunus)</a> &middot; <a href="LICENSE">Apache 2.0</a>
</p>

<p align="center">
  <sub>Design by <strong>Arat Dynamics</strong></sub>
</p>
