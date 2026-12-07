import os
import re
import sys
import time
import threading
import traceback
import importlib.util
from typing import Any, Callable, Dict, List, Optional

_PLUGIN_NAME_RE = re.compile(r"^[a-zA-Z0-9_\-]{1,64}$")


class KamPluginManager:
    """
    KAM v4.0 İş Parçacığı Güvenli (RLock) ve Canlı Yüklenebilir (Hot-Reload) Eklenti Yöneticisi.
    `plugins/*.py` dosyalarını tarar (`_*.py` dosyalarını atlar), `PLUGIN_META` ve çağrılabilir
    `run(args: dict) -> dict` arayüzünü doğrular ve hatalı eklentileri KAM çekirdeğinden izole eder.
    """

    def __init__(self, plugins_dir: Optional[str] = None):
        default_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        self.plugins_dir = os.path.abspath(plugins_dir or os.path.join(default_root, "plugins"))
        self._lock = threading.RLock()
        self._plugins: Dict[str, Dict[str, Any]] = {}
        self._load_errors: List[Dict[str, str]] = []
        self._reload_seq: int = 0
        self.reload()

    @staticmethod
    def _normalize_name(plugin_name: str) -> str:
        name = str(plugin_name or "").strip()
        if name.lower().startswith("plugin:"):
            name = name[7:].strip()
        return name

    def reload(self) -> List[Dict[str, Any]]:
        """`plugins/` dizinindeki tüm geçerli eklentileri güvenle yeniden yükler."""
        with self._lock:
            self._reload_seq += 1
            seq = self._reload_seq
            new_plugins: Dict[str, Dict[str, Any]] = {}
            new_errors: List[Dict[str, str]] = []

            if not os.path.isdir(self.plugins_dir):
                self._plugins = new_plugins
                self._load_errors = new_errors
                return []

            real_root = os.path.realpath(self.plugins_dir)
            try:
                entries = sorted(os.listdir(self.plugins_dir))
            except OSError as exc:
                self._plugins = {}
                self._load_errors = [{"file": self.plugins_dir, "error": str(exc)}]
                return []

            for idx, fname in enumerate(entries):
                if not fname.endswith(".py") or fname.startswith("_"):
                    continue
                fpath = os.path.join(self.plugins_dir, fname)
                if not os.path.isfile(fpath):
                    continue

                # Sembolik bağ dizin kaçışı (path traversal) engeli
                real_fpath = os.path.realpath(fpath)
                if not (real_fpath == real_root or real_fpath.startswith(real_root + os.sep)):
                    new_errors.append({"file": fname, "error": "Eklenti yolu plugins/ dizini dışına taşıyor."})
                    continue

                stem = os.path.splitext(fname)[0]
                mod_name = f"kam_hot_plugin_{seq}_{idx}_{re.sub(r'[^a-zA-Z0-9_]', '_', stem)}"
                try:
                    spec = importlib.util.spec_from_file_location(mod_name, real_fpath)
                    if spec is None or spec.loader is None:
                        new_errors.append({"file": fname, "error": "importlib spec oluşturulamadı."})
                        continue
                    module = importlib.util.module_from_spec(spec)
                    sys.modules[mod_name] = module
                    try:
                        spec.loader.exec_module(module)
                    except BaseException:
                        sys.modules.pop(mod_name, None)
                        raise

                    meta = getattr(module, "PLUGIN_META", None)
                    run_fn = getattr(module, "run", None)

                    if not isinstance(meta, dict):
                        sys.modules.pop(mod_name, None)
                        new_errors.append({"file": fname, "error": "PLUGIN_META sözlüğü eksik veya geçersiz."})
                        continue

                    p_name = str(meta.get("name", "")).strip()
                    p_desc = str(meta.get("description", "")).strip()
                    p_ver = str(meta.get("version", "")).strip()
                    p_params = meta.get("parameters", {})
                    if not isinstance(p_params, dict):
                        p_params = {}

                    if not p_name or not _PLUGIN_NAME_RE.fullmatch(p_name):
                        sys.modules.pop(mod_name, None)
                        new_errors.append({"file": fname, "error": f"Geçersiz PLUGIN_META.name: '{p_name}'"})
                        continue
                    if not p_desc or not p_ver:
                        sys.modules.pop(mod_name, None)
                        new_errors.append({"file": fname, "error": "PLUGIN_META.description ve version zorunludur."})
                        continue
                    if not callable(run_fn):
                        sys.modules.pop(mod_name, None)
                        new_errors.append({"file": fname, "error": "Çağrılabilir run(args: dict) -> dict fonksiyonu eksik."})
                        continue

                    new_plugins[p_name] = {
                        "name": p_name,
                        "description": p_desc,
                        "version": p_ver,
                        "parameters": dict(p_params),
                        "file": fname,
                        "path": real_fpath,
                        "loaded_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "_run": run_fn,
                        "_mod_name": mod_name,
                    }
                except BaseException as exc:
                    new_errors.append({"file": fname, "error": f"{type(exc).__name__}: {exc}"})

            # Eski yüklenmiş dinamik eklenti modüllerini sys.modules'tan temizle
            for old_entry in self._plugins.values():
                old_mod = old_entry.get("_mod_name")
                if old_mod:
                    sys.modules.pop(old_mod, None)

            self._plugins = new_plugins
            self._load_errors = new_errors
            return self.list_plugins()

    def list_plugins(self) -> List[Dict[str, Any]]:
        """Yüklü eklentilerin JSON serileştirilebilir meta listesini döndürür."""
        with self._lock:
            result: List[Dict[str, Any]] = []
            for name in sorted(self._plugins.keys()):
                p = self._plugins[name]
                result.append({
                    "name": p["name"],
                    "description": p["description"],
                    "version": p["version"],
                    "parameters": dict(p.get("parameters", {})),
                    "file": p["file"],
                    "loaded_at": p["loaded_at"],
                })
            return result

    def get_load_errors(self) -> List[Dict[str, str]]:
        with self._lock:
            return [dict(e) for e in self._load_errors]

    def has_plugin(self, plugin_name: str) -> bool:
        clean_name = self._normalize_name(plugin_name)
        with self._lock:
            return clean_name in self._plugins

    def execute(self, plugin_name: str, args: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Belirtilen eklentiyi izole biçimde çalıştırır; çalışma zamanı hataları KAM'ı çökertmez."""
        clean_name = self._normalize_name(plugin_name)
        with self._lock:
            entry = self._plugins.get(clean_name)
            run_fn: Optional[Callable[[Dict[str, Any]], Any]] = entry["_run"] if entry else None

        if run_fn is None:
            return {
                "status": "error",
                "plugin": clean_name,
                "error": f"Eklenti bulunamadı: {clean_name}",
            }

        call_args = dict(args) if isinstance(args, dict) else {}
        t0 = time.perf_counter()
        try:
            raw_res = run_fn(call_args)
        except BaseException as exc:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "status": "error",
                "plugin": clean_name,
                "error": f"{type(exc).__name__}: {exc}",
                "trace": traceback.format_exc(limit=3),
                "execution_time_ms": elapsed_ms,
            }

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if isinstance(raw_res, dict):
            out = dict(raw_res)
            out.setdefault("status", "success")
            out.setdefault("plugin", clean_name)
            out["execution_time_ms"] = elapsed_ms
            return out

        return {
            "status": "success",
            "plugin": clean_name,
            "result": raw_res,
            "execution_time_ms": elapsed_ms,
        }
