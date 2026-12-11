"""B7 批次腳本：依序跑完所有「題目 × 組別 × seed」組合。

用法：
    python -m experiments.run_all --dry-run                 # 只列出組合與完成狀態
    python -m experiments.run_all                           # 全部題目、三組、seed 0
    python -m experiments.run_all --tasks srdd_a srdd_b --groups g2_human,g3_ai --workers 1

- 題目順序依 tasks/TASKS.md 的表格（沒列在表上的排在後面）；外層是題目、內層是組別，
  額度中途用完時，已完成的題目三組都齊全。
- 輸出 runs/{task_id}/{group}/{seed}；已**成功**跑完的組合直接跳過（可中斷續跑），加 --force 才重跑。
  status="failed" 的組合預設會重跑（加 --keep-failed 才沿用舊行為把它當成已完成）：
  供應商的額度或連線錯誤會留下 status="failed" 的 meta.json，若當成已完成就永遠不會補跑。
- g1 → baseline.no_sop.run_nosop；g2、g3 → executor.run.run_task。g1 尚未實作時自動略過 g1，之後再跑同一指令即可補上。
- 收到 QuotaExhausted：停止派新工作、等手上的工作結束後正常結束（exit 0），明天再執行同一指令即可續跑。
- 有些供應商的每日額度用盡不會被 common.llm 判定為 QuotaExhausted（實測 Cloudflare 只回
  「429: Error code: 429」，沒有可比對的細節文字），該 run 會變成 status="failed"。本腳本會
  從 meta 的 error 另外認出這種情況（_QUOTA_ERROR_RE），刪掉該 run 的資料夾並停止派工，
  行為與收到 QuotaExhausted 相同。
- --max-calls N：本次累計 API 呼叫數（不含快取命中）達到 N 就停止派工，保留額度給評分。
- 每個組合執行時持有 runs/.locks/ 下的檔案鎖：可以同時開兩個 run_all（例如不同供應商跑不同題目），
  另一個程式正在跑的組合會跳過，不會互相覆蓋；程式結束（含當機）鎖就自動釋放。
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import os
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from contextlib import contextmanager
from pathlib import Path
from typing import List, Optional

from common import config
from common.llm import QuotaExhausted

ROOT = Path(config.ROOT)
TASKS_DIR = ROOT / "tasks"
RUNS_DIR = ROOT / "runs"
ALL_GROUPS = ["g1_nosop", "g2_human", "g3_ai"]


# ---------------------------------------------------------------- 組合

def _task_id(task_dir: Path) -> str:
    try:
        return json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))["task_id"]
    except (OSError, ValueError, KeyError):
        return task_dir.name


def _tasks_md_order() -> List[str]:
    try:
        text = (TASKS_DIR / "TASKS.md").read_text(encoding="utf-8")
    except OSError:
        return []
    section = text.split("## 備用題目")[0]
    return re.findall(r"^\|\s*`([^`]+)`", section, flags=re.M)


def list_tasks(names: Optional[List[str]] = None) -> List[Path]:
    """正式題目資料夾（略過 `_` 開頭），依 TASKS.md 順序；names 可給 task_id 或資料夾名稱。"""
    dirs = [d for d in TASKS_DIR.iterdir() if d.is_dir() and not d.name.startswith("_")
            and (d / "requirement.md").exists()]
    order = {tid: i for i, tid in enumerate(_tasks_md_order())}
    dirs.sort(key=lambda d: (order.get(_task_id(d), len(order)), d.name))
    if names:
        wanted = set(names)
        unknown = wanted - {d.name for d in dirs} - {_task_id(d) for d in dirs}
        if unknown:
            raise SystemExit(f"找不到題目：{', '.join(sorted(unknown))}")
        dirs = [d for d in dirs if d.name in wanted or _task_id(d) in wanted]
    return dirs


def out_dir_for(task_dir: Path, group: str, seed: int) -> Path:
    return RUNS_DIR / _task_id(task_dir) / group / str(seed)


# 供應商每日額度用盡、但 common.llm 沒判定成 QuotaExhausted 時的訊息特徵。
# Cloudflare 額度用盡只回「429: Error code: 429」（沒有任何細節文字）；Groq 的每日上限會寫 TPD。
_QUOTA_ERROR_RE = re.compile(
    r"quotaexhausted|tokens per day|\bTPD\b|daily free allocation|neurons|\b4006\b"
    r"|429:\s*Error code:\s*429",
    re.IGNORECASE)

# 每分鐘限流不是每日額度用盡：等一下就能繼續，不該停止派工。
# Groq 的 OTPM／ITPM 錯誤也以「429: Error code: 429 - ...」開頭，必須先排除，
# 否則會被上面的 bare-429 規則誤判（實測 Groq OTPM 訊息：
# "429: Error code: 429 - Request too large ... on output tokens per minute (OTPM): Limit 1000"）。
_RATE_LIMIT_RE = re.compile(
    r"per minute|\bOTPM\b|\bITPM\b|\bRPM\b|requests per|retry[- ]after",
    re.IGNORECASE)


def run_status(out_dir) -> Optional[str]:
    """已存在的 meta.json 的 status；沒有 meta.json 回 None。"""
    try:
        return json.loads((Path(out_dir) / "meta.json").read_text(encoding="utf-8")).get("status")
    except (OSError, ValueError):
        return None


def is_done(out_dir, keep_failed: bool = False) -> bool:
    """這個組合算不算已完成。status="failed" 預設不算，下次會重跑。"""
    st = run_status(out_dir)
    if st is None:
        return False
    return True if keep_failed else st != "failed"


def is_quota_failure(meta: dict) -> bool:
    """run 失敗，而且錯誤訊息看起來是供應商的**每日**額度用盡。

    每分鐘限流（OTPM／ITPM／RPM）不算：那種錯誤等一下就能繼續，停止派工只會浪費時間。
    判斷順序很重要——先排除每分鐘限流，再比對每日額度的特徵。
    """
    if meta.get("status") != "failed":
        return False
    err = str(meta.get("error") or "")
    if _RATE_LIMIT_RE.search(err):
        return False
    return bool(_QUOTA_ERROR_RE.search(err))


def discard_run(out_dir) -> None:
    """刪掉半成品 run，讓下次執行從頭重跑（與 run_task 遇到 QuotaExhausted 的行為一致）。"""
    import shutil
    shutil.rmtree(Path(out_dir), ignore_errors=True)


def build_plan(tasks: List[Path], groups: List[str], seeds: List[int],
               keep_failed: bool = False) -> List[dict]:
    plan = []
    for t in tasks:
        for seed in seeds:
            for g in groups:
                out = out_dir_for(t, g, seed)
                plan.append({"task_dir": str(t), "task_id": _task_id(t), "group": g, "seed": seed,
                             "out_dir": str(out), "done": is_done(out, keep_failed),
                             "status": run_status(out)})
    return plan


def task_models(plan: List[dict]) -> dict:
    """每題已完成組合用的主模型：{task_id: {model, ...}}。"""
    used: dict = {}
    for j in plan:
        if j["done"]:
            try:
                m = json.loads((Path(j["out_dir"]) / "meta.json").read_text(encoding="utf-8")).get("model")
            except (OSError, ValueError):
                m = None
            if m:
                used.setdefault(j["task_id"], set()).add(m)
    return used


def g1_available() -> bool:
    try:
        from baseline.no_sop import run_nosop  # noqa: F401
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------- 執行

def _init_worker() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)


def run_one(task_dir: str, group: str, seed: int, out_dir: str, model: str) -> dict:
    if group == "g1_nosop":
        from baseline.no_sop import run_nosop
        return run_nosop(task_dir, out_dir, model, seed)
    from executor.run import run_task
    return run_task(task_dir, group, out_dir, model, seed)


LOCKED = "locked"   # 另一個程式正在跑這個組合
SKIPPED = "skipped"  # 等鎖期間已被別的程式跑完


@contextmanager
def _job_lock(out_dir: str):
    """非阻塞的檔案鎖：拿到回傳 True；別的程式正持有就回傳 False。行程結束時作業系統會自動釋放。"""
    out = Path(out_dir)
    lock_dir = RUNS_DIR / ".locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    name = "__".join(out.parts[-3:]) + ".lock"
    f = open(lock_dir / name, "a+b")
    got = False
    try:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            got = True
        except OSError:
            got = False
        yield got
    finally:
        if got:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        f.close()


def run_job(job: dict, model: str, force: bool = False, keep_failed: bool = False) -> dict:
    """取得這個組合的鎖再執行；別的程式正在跑就回傳 {"status": LOCKED}，已被跑完就回傳 {"status": SKIPPED}。"""
    with _job_lock(job["out_dir"]) as got:
        if not got:
            return {"status": LOCKED}
        if not force and is_done(job["out_dir"], keep_failed):
            return {"status": SKIPPED}
        return run_one(job["task_dir"], job["group"], job["seed"], job["out_dir"], model)


def api_calls(out_dir: str) -> int:
    """log.jsonl 中實際呼叫 API 的次數（快取命中的 latency_s 為 0，不算）。"""
    n = 0
    try:
        with open(Path(out_dir) / "log.jsonl", encoding="utf-8") as f:
            for line in f:
                try:
                    if float(json.loads(line).get("latency_s") or 0) > 0:
                        n += 1
                except ValueError:
                    continue
    except OSError:
        pass
    return n


class _Progress:
    def __init__(self, total: int):
        self.total, self.done, self.cost, self.calls = total, 0, 0.0, 0
        self.status = {}

    def record(self, job: dict, meta: dict) -> None:
        if meta.get("status") in (LOCKED, SKIPPED):
            why = "另一個程式正在跑" if meta["status"] == LOCKED else "已由另一個程式跑完"
            print(f"[略過] {job['task_id']} {job['group']} seed={job['seed']}：{why}", flush=True)
            return
        self.done += 1
        self.cost += float(meta.get("total_cost") or 0)
        self.calls += api_calls(job["out_dir"])
        st = meta.get("status", "?")
        self.status[st] = self.status.get(st, 0) + 1
        print(f"[{self.done}/{self.total}] {job['task_id']} {job['group']} seed={job['seed']} → {st}"
              f"（tokens {meta.get('total_tokens', 0)}，{float(meta.get('total_time') or 0):.0f}s）"
              f"｜累計 cost ${self.cost:.4f}、API 呼叫 {self.calls}", flush=True)


def execute(jobs: List[dict], model: str, workers: int, max_calls: Optional[int],
            force: bool = False, keep_failed: bool = False) -> int:
    prog = _Progress(len(jobs))
    quota_hit: Optional[str] = None
    stop_reason: Optional[str] = None

    def note_result(job: dict, meta: dict) -> None:
        """記錄結果；若這次失敗其實是額度用盡，刪掉半成品並標記停工。"""
        nonlocal quota_hit
        prog.record(job, meta)
        if is_quota_failure(meta):
            err = str(meta.get("error") or "")[:200]
            print(f"  ↳ 這次失敗判定為供應商每日額度用盡，已刪除半成品（下次會重跑）：{err}", flush=True)
            discard_run(job["out_dir"])
            prog.status["failed"] = max(0, prog.status.get("failed", 0) - 1)
            prog.status["quota"] = prog.status.get("quota", 0) + 1
            quota_hit = quota_hit or err

    def should_stop() -> bool:
        nonlocal stop_reason
        if quota_hit:
            stop_reason = "quota"
        elif max_calls is not None and prog.calls >= max_calls:
            stop_reason = "max_calls"
        return stop_reason is not None

    if workers <= 1:
        for job in jobs:
            if should_stop():
                break
            try:
                meta = run_job(job, model, force, keep_failed)
            except QuotaExhausted as e:
                quota_hit = str(e)
                continue
            note_result(job, meta)
        should_stop()
    else:
        pending = list(jobs)
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
            running = {}
            while pending or running:
                while pending and len(running) < workers and not should_stop():
                    job = pending.pop(0)
                    fut = pool.submit(run_job, job, model, force, keep_failed)
                    running[fut] = job
                if not running:
                    break
                finished, _ = wait(running, return_when=FIRST_COMPLETED)
                for fut in finished:
                    job = running.pop(fut)
                    try:
                        note_result(job, fut.result())
                    except QuotaExhausted as e:
                        quota_hit = str(e)
                    except Exception as e:  # noqa: BLE001  run_task 已自行處理錯誤；這裡只防萬一
                        print(f"[錯誤] {job['task_id']} {job['group']}：{e!r}", flush=True)
        should_stop()

    print(f"本次完成 {prog.done}／{len(jobs)} 個組合；狀態 {prog.status}；"
          f"累計 cost ${prog.cost:.4f}、API 呼叫 {prog.calls}", flush=True)
    if stop_reason == "quota":
        print(f"今日額度用盡（{quota_hit}），已完成 {prog.done}／{len(jobs)}，明天再執行同一指令即可續跑。"
              "（未完成的那一題已刪除半成品，會從頭重跑）", flush=True)
    elif stop_reason == "max_calls":
        print(f"已達 --max-calls {max_calls}，停止派工；再執行同一指令即可續跑。", flush=True)
    return 0


# ---------------------------------------------------------------- CLI

def _split(values: List[str]) -> List[str]:
    return [v for item in values for v in item.split(",") if v]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="跑完所有題目 × 組別 × seed 的組合")
    ap.add_argument("--tasks", nargs="*", help="task_id 或資料夾名稱（預設全部正式題目）")
    ap.add_argument("--groups", default=",".join(ALL_GROUPS), help="以逗號分隔，預設 g1_nosop,g2_human,g3_ai")
    ap.add_argument("--seeds", default="0", help="以逗號分隔，預設 0")
    ap.add_argument("--workers", type=int, default=2, help="同時執行的組合數（免費方案限速，可降到 1）")
    ap.add_argument("--model", default=config.MAIN_MODEL,
                    help="主模型；例如 cloudflare/@cf/qwen/qwen3.8-27b（同一個模型改由 Cloudflare 提供）。"
                         "同一題的三組要用同一個供應商")
    ap.add_argument("--force", action="store_true", help="已有 meta.json 也重跑")
    ap.add_argument("--keep-failed", action="store_true",
                    help="把 status=failed 的組合當成已完成而跳過（舊行為；預設會重跑）")
    ap.add_argument("--dry-run", action="store_true", help="只列出組合與完成狀態")
    ap.add_argument("--max-calls", type=int, default=None, help="本次 API 呼叫數達到 N 就停止派工")
    args = ap.parse_args(argv)

    groups = _split([args.groups])
    bad = [g for g in groups if g not in ALL_GROUPS]
    if bad:
        raise SystemExit(f"未知的組別：{bad}（應為 {ALL_GROUPS}）")
    seeds = [int(s) for s in _split([args.seeds])]
    tasks = list_tasks(_split(args.tasks) if args.tasks else None)

    skipped_g1 = "g1_nosop" in groups and not g1_available()
    if skipped_g1:
        groups = [g for g in groups if g != "g1_nosop"]

    plan = build_plan(tasks, groups, seeds, args.keep_failed)
    jobs = [j for j in plan if args.force or not j["done"]]
    # 同一題的三組必須用同一個主模型（同一個供應商）：已有組別用別的主模型跑完的題目，本次不跑
    other = {t: ms for t, ms in task_models(plan).items() if ms - {args.model}}
    if other and not args.force:
        for t, ms in sorted(other.items()):
            print(f"注意：{t} 已有組別用 {', '.join(sorted(ms))} 跑完，本次（{args.model}）略過這一題", flush=True)
        jobs = [j for j in jobs if j["task_id"] not in other]

    print(f"題目 {len(tasks)} 題 × 組別 {groups} × seed {seeds}：共 {len(plan)} 個組合，"
          f"已完成 {len(plan) - len(jobs) if not args.force else 0}，本次要跑 {len(jobs)}", flush=True)
    if skipped_g1:
        print("注意：baseline/no_sop.py（g1）尚未實作，本次略過 g1；實作後再執行同一指令即可補跑 g1。", flush=True)
    if args.dry_run:
        for j in plan:
            if j["done"] and not args.force:
                mark = "已完成"
            elif j["status"] == "failed":
                mark = "待跑（上次失敗，會重跑）"
            else:
                mark = "待跑"
            print(f"  [{mark}] {j['task_id']} {j['group']} seed={j['seed']} → {j['out_dir']}")
        return 0
    if not jobs:
        return 0
    if args.workers <= 1:
        _init_worker()
    return execute(jobs, args.model, args.workers, args.max_calls, args.force, args.keep_failed)


if __name__ == "__main__":
    sys.exit(main())
