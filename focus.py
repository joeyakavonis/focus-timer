import time
import sys
import os
import json
import threading

TASKS_FILE = os.path.join(os.path.dirname(__file__), "tasks.json")
WORK_MINUTES = 25
BREAK_MINUTES = 5

# ── color helpers ────────────────────────────────────────────────────────────

def c(code, text):
    return f"\033[{code}m{text}\033[0m"

RED    = lambda t: c("91", t)
GREEN  = lambda t: c("92", t)
YELLOW = lambda t: c("93", t)
CYAN   = lambda t: c("96", t)
BOLD   = lambda t: c("1",  t)
DIM    = lambda t: c("2",  t)

# ── task persistence ─────────────────────────────────────────────────────────

def load_tasks():
    if os.path.exists(TASKS_FILE):
        with open(TASKS_FILE) as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(TASKS_FILE, "w") as f:
        json.dump(tasks, f, indent=2)

# ── progress bar ─────────────────────────────────────────────────────────────

def bar(elapsed, total, width=40):
    filled = int(width * elapsed / total)
    pct = int(100 * elapsed / total)
    b = "█" * filled + "░" * (width - filled)
    return f"[{CYAN(b)}] {pct:3d}%"

# ── beep (cross-platform best-effort) ────────────────────────────────────────

def beep(times=3):
    for _ in range(times):
        try:
            import winsound
            winsound.Beep(880, 300)
        except Exception:
            sys.stdout.write("\a")
            sys.stdout.flush()
        time.sleep(0.15)

# ── countdown ────────────────────────────────────────────────────────────────

def countdown(minutes, label, color_fn):
    total = minutes * 60
    start = time.time()
    try:
        while True:
            elapsed = time.time() - start
            if elapsed >= total:
                break
            remaining = total - elapsed
            m, s = divmod(int(remaining), 60)
            b = bar(elapsed, total)
            line = f"\r  {color_fn(label)}  {BOLD(f'{m:02d}:{s:02d}')}  {b}  "
            sys.stdout.write(line)
            sys.stdout.flush()
            time.sleep(0.5)
    except KeyboardInterrupt:
        print(f"\n  {YELLOW('Timer interrupted.')}")
        return False
    print(f"\r  {color_fn(label)}  {BOLD('00:00')}  {bar(total, total)}  ")
    return True

# ── screens ───────────────────────────────────────────────────────────────────

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def header():
    print(BOLD(CYAN("  ┌─────────────────────────────────┐")))
    print(BOLD(CYAN("  │       🍅  Focus Timer            │")))
    print(BOLD(CYAN("  └─────────────────────────────────┘")))
    print()

def show_tasks(tasks):
    if not tasks:
        print(DIM("  (no tasks yet)"))
        return
    for i, t in enumerate(tasks, 1):
        done = GREEN("✓") if t.get("done") else DIM("○")
        name = DIM(t["name"]) if t.get("done") else t["name"]
        pomos = t.get("pomos", 0)
        pip = (" " + YELLOW("🍅" * min(pomos, 8))) if pomos else ""
        print(f"  {done} {i}. {name}{pip}")

def main_menu(tasks):
    clear()
    header()
    show_tasks(tasks)
    print()
    print(f"  {BOLD('a')}  Add task")
    print(f"  {BOLD('d')}  Delete / mark done")
    print(f"  {BOLD('s')}  Start focus session  {DIM(f'({WORK_MINUTES} min work + {BREAK_MINUTES} min break)')}")
    print(f"  {BOLD('q')}  Quit")
    print()
    return input("  > ").strip().lower()

def pick_task(tasks):
    active = [t for t in tasks if not t.get("done")]
    if not active:
        return None
    clear()
    header()
    print(BOLD("  Pick a task to focus on:\n"))
    for i, t in enumerate(active, 1):
        print(f"  {i}. {t['name']}")
    print(f"  {DIM('0. (no specific task)')}")
    print()
    try:
        choice = int(input("  > ").strip())
    except (ValueError, EOFError):
        return None
    if choice == 0:
        return {"name": "Focus session", "_temp": True}
    if 1 <= choice <= len(active):
        return active[choice - 1]
    return None

def run_session(task, tasks):
    clear()
    header()
    name = task["name"]
    print(f"  Focusing on: {BOLD(name)}\n")
    print(DIM("  Press Ctrl+C to stop early.\n"))

    finished = countdown(WORK_MINUTES, "WORK", RED)

    if finished:
        if not task.get("_temp"):
            task["pomos"] = task.get("pomos", 0) + 1
            save_tasks(tasks)
        beep(2)
        print(f"\n  {GREEN('Work session complete!')} Take a break.\n")
        time.sleep(1)
        countdown(BREAK_MINUTES, "BREAK", GREEN)
        beep(3)
        print(f"\n  {BOLD('Break over!')} Ready for the next round.\n")
    time.sleep(1.5)

# ── main ─────────────────────────────────────────────────────────────────────

def main():
    tasks = load_tasks()
    while True:
        choice = main_menu(tasks)

        if choice == "q":
            clear()
            print(GREEN("  See you next session!"))
            break

        elif choice == "a":
            name = input("  Task name: ").strip()
            if name:
                tasks.append({"name": name, "pomos": 0, "done": False})
                save_tasks(tasks)

        elif choice == "d":
            show_tasks(tasks)
            print()
            try:
                idx = int(input("  Task number (0 to cancel): ").strip()) - 1
            except ValueError:
                continue
            if 0 <= idx < len(tasks):
                action = input(f"  Mark done (d) or delete (x)? ").strip().lower()
                if action == "d":
                    tasks[idx]["done"] = True
                    save_tasks(tasks)
                elif action == "x":
                    tasks.pop(idx)
                    save_tasks(tasks)

        elif choice == "s":
            task = pick_task(tasks)
            if task:
                run_session(task, tasks)

if __name__ == "__main__":
    main()
