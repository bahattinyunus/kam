import os
import re
import json
import time
import uuid
import threading
from collections import deque
from typing import Any, Callable, Dict, List, Optional, Tuple


_WORKFLOW_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_\-]{1,63}$")
_TEMPLATE_VAR_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_.\-]+)\s*\}\}")


def _default_builtin_workflows() -> List[Dict[str, Any]]:
    """KAM v3.1 yerleşik (built-in) çok adımlı otonom iş akışları."""
    return [
        {
            "id": "system_health_sweep",
            "name": "Tam Sistem & Güvenlik Taraması",
            "description": "Donanım (CPU/RAM/Disk/GPU), batarya, açık portlar ve çalışan süreçleri tek akışta denetler.",
            "category": "system",
            "builtin": True,
            "steps": [
                {"id": "telemetry", "title": "Donanım & GPU Telemetrisi", "tool": "get_real_system_telemetry", "arguments": {}},
                {"id": "battery", "title": "Güç & Batarya Durumu", "tool": "os_hardware_control", "arguments": {"action": "battery"}, "depends_on": ["telemetry"]},
                {"id": "processes", "title": "Aktif Süreç Denetimi", "tool": "manage_processes", "arguments": {"action": "list"}, "depends_on": ["telemetry"]},
                {"id": "network", "title": "Ağ & Dinlenen Portlar", "tool": "network_probe", "arguments": {"action": "status"}, "depends_on": ["processes"]},
            ],
        },
        {
            "id": "codebase_audit_pipeline",
            "name": "Kod Külliyatı & Mimari Denetim",
            "description": "Proje kod tabanını, büyük dosyaları ve izin matrisini analiz ederek tam mimari özet çıkarır.",
            "category": "engineering",
            "builtin": True,
            "steps": [
                {"id": "codebase", "title": "Kaynak Kod Analizi", "tool": "analyze_codebase", "arguments": {}},
                {"id": "large_files", "title": "En Büyük Dosyalar", "tool": "os_hardware_control", "arguments": {"action": "large_files"}, "depends_on": ["codebase"]},
                {"id": "permissions", "title": "Yetki Matrisi Kontrolü", "tool": "os_hardware_control", "arguments": {"action": "permissions"}, "depends_on": ["codebase"]},
            ],
        },
        {
            "id": "cyber_defense_readiness",
            "name": "Siber-Fiziksel Bekâ Hazırlığı",
            "description": "Aktif Çıkarım (EFE), Lyapunov CLF, BFT/PQC Sürü ve SECDED/TMR bellek kalkanını birlikte sınar.",
            "category": "defense",
            "builtin": True,
            "steps": [
                {"id": "efe", "title": "Aktif Çıkarım EFE Politikası", "tool": "kam_defense_tool", "arguments": {"tool_name": "evaluate_efe_policies", "arguments": {"crisis_hint": "SDR"}}},
                {"id": "council", "title": "Lyapunov CLF & Kurul Kararı", "tool": "kam_defense_tool", "arguments": {"tool_name": "evaluate_lyapunov_council", "arguments": {"crisis_hint": "THERMAL"}}, "depends_on": ["efe"]},
                {"id": "bft_swarm", "title": "BFT & ML-KEM-768 Sürü Koruması", "tool": "kam_defense_tool", "arguments": {"tool_name": "verify_byzantine_pqc_swarm", "arguments": {"inject_byzantine_traitor": True}}, "depends_on": ["efe"]},
                {"id": "ecc_scrub", "title": "SECDED & TMR Radyasyon Onarımı", "tool": "kam_defense_tool", "arguments": {"tool_name": "scrub_radiation_bitflips", "arguments": {"injected_seu_bit": 19}}, "depends_on": ["council", "bft_swarm"]},
            ],
        },
        {
            "id": "desktop_workspace_snapshot",
            "name": "Masaüstü & Oturum Anlık Görüntüsü",
            "description": "Açık pencereleri, fare/ekran geometrisini ve disk sürücülerini anlık olarak haritalar.",
            "category": "desktop",
            "builtin": True,
            "steps": [
                {"id": "windows", "title": "Açık Pencere Haritası", "tool": "desktop_window_manager", "arguments": {"action": "list_windows"}},
                {"id": "cursor", "title": "Fare & Ekran Çözünürlüğü", "tool": "mouse_control", "arguments": {"action": "position"}, "depends_on": ["windows"]},
                {"id": "drives", "title": "Disk Sürücüleri & Boş Alan", "tool": "os_hardware_control", "arguments": {"action": "drives"}, "depends_on": ["windows"]},
            ],
        },
    ]


class KamWorkflowEngine:
    """
    KAM v3.1 Kalıcı, DAG Tabanlı Çok Adımlı Otonom İş Akışı (Workflow) Motoru.
    - Topolojik sıralama (Kahn algoritması) ve döngü (cycle) tespiti
    - Şablon değişkeni çözümleme: {{vars.x}} ve {{step_id.field}}
    - Adım bazlı yeniden deneme (max_retries) ve continue_on_error desteği
    - İş parçacığı güvenli (RLock) ve atomik JSON kayıt (data/kam_workflows.json)
    - Kalıcı çalıştırma geçmişi (run_history)
    """

    def __init__(
        self,
        storage_path: Optional[str] = None,
        tool_executor: Optional[Callable[[str, Dict[str, Any]], Dict[str, Any]]] = None,
        audit_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        default_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        self.storage_path = os.path.abspath(
            storage_path or os.path.join(default_root, "data", "kam_workflows.json")
        )
        self._tool_executor = tool_executor
        self._audit_callback = audit_callback
        self._lock = threading.RLock()
        self._builtins: Dict[str, Dict[str, Any]] = {
            wf["id"]: wf for wf in _default_builtin_workflows()
        }
        self._custom_workflows: Dict[str, Dict[str, Any]] = {}
        self._run_history: List[Dict[str, Any]] = []
        self._load()

    def set_tool_executor(self, executor: Callable[[str, Dict[str, Any]], Dict[str, Any]]) -> None:
        self._tool_executor = executor

    def set_audit_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        self._audit_callback = callback

    def _load(self) -> None:
        with self._lock:
            self._custom_workflows = {}
            self._run_history = []
            if not os.path.isfile(self.storage_path):
                return
            try:
                with open(self.storage_path, "r", encoding="utf-8") as fh:
                    raw = fh.read().strip()
                if not raw:
                    return
                data = json.loads(raw)
                if isinstance(data, dict):
                    for wf in data.get("custom_workflows", []):
                        if isinstance(wf, dict) and wf.get("id"):
                            wf["builtin"] = False
                            self._custom_workflows[wf["id"]] = wf
                    hist = data.get("run_history", [])
                    if isinstance(hist, list):
                        self._run_history = hist[-100:]
            except Exception:
                self._custom_workflows = {}
                self._run_history = []

    def _save(self) -> None:
        with self._lock:
            parent = os.path.dirname(self.storage_path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            tmp = f"{self.storage_path}.tmp.{os.getpid()}.{threading.get_ident()}"
            payload = {
                "version": "3.1",
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "custom_workflows": list(self._custom_workflows.values()),
                "run_history": self._run_history[-100:],
            }
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.storage_path)

    # ------------------------------------------------------------------
    # DAG Doğrulama ve Topolojik Sıralama
    # ------------------------------------------------------------------
    @staticmethod
    def validate_and_order_steps(steps: List[Dict[str, Any]]) -> Tuple[bool, List[Dict[str, Any]], str]:
        if not isinstance(steps, list) or not steps:
            return False, [], "İş akışı en az 1 adım içermelidir."
        if len(steps) > 30:
            return False, [], "Bir iş akışı en fazla 30 adım içerebilir."

        step_map: Dict[str, Dict[str, Any]] = {}
        order_ids: List[str] = []
        for idx, raw_step in enumerate(steps, start=1):
            if not isinstance(raw_step, dict):
                return False, [], f"Adım #{idx} geçerli bir nesne değil."
            sid = str(raw_step.get("id") or f"step_{idx}").strip()
            if not _WORKFLOW_ID_RE.match(sid):
                return False, [], f"Geçersiz adım kimliği: '{sid}'"
            if sid in step_map:
                return False, [], f"Tekrarlanan adım kimliği: '{sid}'"
            tool_name = str(raw_step.get("tool") or "").strip()
            if not tool_name:
                return False, [], f"Adım '{sid}' için 'tool' alanı zorunludur."
            deps = raw_step.get("depends_on") or []
            if not isinstance(deps, list):
                return False, [], f"Adım '{sid}' için 'depends_on' liste olmalıdır."
            normalized = {
                "id": sid,
                "title": str(raw_step.get("title") or sid).strip(),
                "tool": tool_name,
                "arguments": raw_step.get("arguments") if isinstance(raw_step.get("arguments"), dict) else {},
                "depends_on": [str(d).strip() for d in deps if str(d).strip()],
                "max_retries": max(0, min(3, int(raw_step.get("max_retries", 0)))),
                "continue_on_error": bool(raw_step.get("continue_on_error", False)),
            }
            step_map[sid] = normalized
            order_ids.append(sid)

        # Bağımlılık referanslarını doğrula
        in_degree: Dict[str, int] = {sid: 0 for sid in order_ids}
        adjacency: Dict[str, List[str]] = {sid: [] for sid in order_ids}
        for sid in order_ids:
            for dep in step_map[sid]["depends_on"]:
                if dep not in step_map:
                    return False, [], f"Adım '{sid}' bilinmeyen bağımlılığa referans veriyor: '{dep}'"
                if dep == sid:
                    return False, [], f"Adım '{sid}' kendisine bağımlı olamaz."
                adjacency[dep].append(sid)
                in_degree[sid] += 1

        # Kahn topolojik sıralama (döngü tespiti)
        queue = deque([sid for sid in order_ids if in_degree[sid] == 0])
        ordered: List[Dict[str, Any]] = []
        while queue:
            cur = queue.popleft()
            ordered.append(step_map[cur])
            for nxt in adjacency[cur]:
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    queue.append(nxt)

        if len(ordered) != len(order_ids):
            return False, [], "İş akışı grafiğinde döngüsel bağımlılık (cycle) tespit edildi."

        return True, ordered, "OK"

    # ------------------------------------------------------------------
    # Şablon Değişkeni Çözümleyici: {{vars.x}}, {{step_id.field}}
    # ------------------------------------------------------------------
    @classmethod
    def _resolve_value(cls, value: Any, context: Dict[str, Any]) -> Any:
        if isinstance(value, str):
            def _sub(match: re.Match) -> str:
                expr = match.group(1)
                parts = expr.split(".")
                cur: Any = context
                for p in parts:
                    if isinstance(cur, dict) and p in cur:
                        cur = cur[p]
                    else:
                        return match.group(0)
                return str(cur) if not isinstance(cur, (dict, list)) else json.dumps(cur, ensure_ascii=False)
            return _TEMPLATE_VAR_RE.sub(_sub, value)
        if isinstance(value, dict):
            return {k: cls._resolve_value(v, context) for k, v in value.items()}
        if isinstance(value, list):
            return [cls._resolve_value(item, context) for item in value]
        return value

    # ------------------------------------------------------------------
    # CRUD & İcra API'si
    # ------------------------------------------------------------------
    def list_workflows(self) -> List[Dict[str, Any]]:
        with self._lock:
            combined = list(self._builtins.values()) + list(self._custom_workflows.values())
            last_run_by_wf: Dict[str, Dict[str, Any]] = {}
            for rec in self._run_history:
                last_run_by_wf[rec["workflow_id"]] = rec
            enriched = []
            for wf in combined:
                item = dict(wf)
                last = last_run_by_wf.get(wf["id"])
                if last:
                    item["last_run"] = {
                        "run_id": last["run_id"],
                        "status": last["status"],
                        "duration_ms": last["duration_ms"],
                        "timestamp": last["timestamp"],
                    }
                enriched.append(item)
            return enriched

    def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            if workflow_id in self._custom_workflows:
                return dict(self._custom_workflows[workflow_id])
            if workflow_id in self._builtins:
                return dict(self._builtins[workflow_id])
            return None

    def create_workflow(
        self,
        name: str,
        steps: List[Dict[str, Any]],
        description: str = "",
        category: str = "custom",
        workflow_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("İş akışı adı boş olamaz.")

        ok, ordered_steps, err = self.validate_and_order_steps(steps)
        if not ok:
            raise ValueError(err)

        wf_id = str(workflow_id or "").strip()
        if not wf_id:
            slug = re.sub(r"[^a-zA-Z0-9]+", "_", clean_name.lower()).strip("_")[:28] or "wf"
            wf_id = f"{slug}_{uuid.uuid4().hex[:6]}"
        if not _WORKFLOW_ID_RE.match(wf_id):
            raise ValueError(f"Geçersiz iş akışı kimliği: '{wf_id}'")

        with self._lock:
            if wf_id in self._builtins:
                raise ValueError(f"'{wf_id}' yerleşik bir iş akışıdır, üzerine yazılamaz.")
            wf_obj = {
                "id": wf_id,
                "name": clean_name[:120],
                "description": str(description or "").strip()[:400],
                "category": str(category or "custom").strip()[:40],
                "builtin": False,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "steps": ordered_steps,
            }
            self._custom_workflows[wf_id] = wf_obj
            self._save()
            return dict(wf_obj)

    def delete_workflow(self, workflow_id: str) -> bool:
        with self._lock:
            if workflow_id in self._builtins:
                raise ValueError("Yerleşik (built-in) iş akışları silinemez.")
            if workflow_id not in self._custom_workflows:
                return False
            del self._custom_workflows[workflow_id]
            self._save()
            return True

    def get_run_history(self, limit: int = 25, workflow_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            items = self._run_history
            if workflow_id:
                items = [r for r in items if r.get("workflow_id") == workflow_id]
            return list(reversed(items[-max(1, min(100, int(limit))):]))

    def run_workflow(
        self,
        workflow_id: str,
        variables: Optional[Dict[str, Any]] = None,
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        wf = self.get_workflow(workflow_id)
        if wf is None:
            raise KeyError(f"İş akışı bulunamadı: '{workflow_id}'")

        ok, ordered_steps, err = self.validate_and_order_steps(wf.get("steps", []))
        if not ok:
            raise ValueError(err)

        if not dry_run and self._tool_executor is None:
            raise RuntimeError("İş akışı yürütücüsü (tool_executor) bağlı değil.")

        run_id = f"run_{uuid.uuid4().hex[:10]}"
        t_start = time.perf_counter()
        context: Dict[str, Any] = {"vars": dict(variables or {})}
        step_reports: List[Dict[str, Any]] = []
        failed_steps = 0
        aborted = False

        for step in ordered_steps:
            sid = step["id"]
            if aborted:
                step_reports.append({
                    "step_id": sid,
                    "title": step["title"],
                    "tool": step["tool"],
                    "status": "skipped",
                    "attempts": 0,
                    "duration_ms": 0.0,
                })
                continue

            resolved_args = self._resolve_value(step["arguments"], context)
            if dry_run:
                step_reports.append({
                    "step_id": sid,
                    "title": step["title"],
                    "tool": step["tool"],
                    "resolved_arguments": resolved_args,
                    "status": "dry_run_ok",
                    "attempts": 0,
                    "duration_ms": 0.0,
                })
                context[sid] = {"status": "dry_run_ok"}
                continue

            max_attempts = 1 + int(step.get("max_retries", 0))
            last_res: Dict[str, Any] = {}
            step_t0 = time.perf_counter()
            attempts = 0
            succeeded = False

            for attempt in range(1, max_attempts + 1):
                attempts = attempt
                try:
                    raw_res = self._tool_executor(step["tool"], resolved_args)
                    last_res = raw_res if isinstance(raw_res, dict) else {"status": "success", "output": raw_res}
                    st_val = str(last_res.get("status", "success")).lower()
                    if st_val not in ("error", "blocked_by_safety_shield", "failed"):
                        succeeded = True
                        break
                except Exception as exc:
                    last_res = {"status": "error", "error": str(exc)}

            step_ms = round((time.perf_counter() - step_t0) * 1000.0, 2)
            context[sid] = last_res
            step_reports.append({
                "step_id": sid,
                "title": step["title"],
                "tool": step["tool"],
                "status": "success" if succeeded else str(last_res.get("status", "error")),
                "attempts": attempts,
                "duration_ms": step_ms,
                "result": last_res,
            })

            if not succeeded:
                failed_steps += 1
                if not step.get("continue_on_error", False):
                    aborted = True

        total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
        if dry_run:
            final_status = "dry_run"
        elif failed_steps == 0:
            final_status = "completed"
        elif failed_steps < len(ordered_steps):
            final_status = "partial"
        else:
            final_status = "failed"

        run_summary = {
            "run_id": run_id,
            "workflow_id": wf["id"],
            "workflow_name": wf["name"],
            "status": final_status,
            "dry_run": dry_run,
            "total_steps": len(ordered_steps),
            "succeeded_steps": sum(1 for r in step_reports if r["status"] in ("success", "dry_run_ok")),
            "failed_steps": failed_steps,
            "duration_ms": total_ms,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "steps": step_reports,
        }

        if not dry_run:
            with self._lock:
                self._run_history.append({
                    "run_id": run_id,
                    "workflow_id": wf["id"],
                    "workflow_name": wf["name"],
                    "status": final_status,
                    "total_steps": len(ordered_steps),
                    "succeeded_steps": run_summary["succeeded_steps"],
                    "failed_steps": failed_steps,
                    "duration_ms": total_ms,
                    "timestamp": run_summary["timestamp"],
                })
                self._save()

        if self._audit_callback is not None:
            try:
                self._audit_callback({
                    "category": "workflow",
                    "action": f"workflow:{wf['id']}",
                    "status": final_status,
                    "duration_ms": total_ms,
                    "details": {
                        "run_id": run_id,
                        "total_steps": len(ordered_steps),
                        "failed_steps": failed_steps,
                        "dry_run": dry_run,
                    },
                })
            except Exception:
                pass

        return run_summary
