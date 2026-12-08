"""Play Yacht against an offline computer opponent."""
from collections import Counter
import random
import tkinter as tk
from tkinter import messagebox

NAMES = ("1の目", "2の目", "3の目", "4の目", "5の目", "6の目",
         "チョイス", "フォーダイス", "フルハウス", "Sストレート", "Lストレート", "ヨット")
PIPS = ((), (4,), (0, 8), (0, 4, 8), (0, 2, 6, 8), (0, 2, 4, 6, 8), (0, 2, 3, 5, 6, 8))


def scores(dice):
    counts = Counter(dice)
    total = sum(dice)
    longest = max(counts.values())
    small = any(all(face in counts for face in range(start, start + 4)) for start in (1, 2, 3))
    large = any(all(face in counts for face in range(start, start + 5)) for start in (1, 2))
    return [face * counts[face] for face in range(1, 7)] + [
        total, total if longest >= 4 else 0, total if sorted(counts.values()) == [2, 3] else 0,
        15 if small else 0, 30 if large else 0, 50 if longest == 5 else 0,
    ]


def total(sheet):
    upper = sum(value or 0 for value in sheet[:6])
    return sum(value or 0 for value in sheet) + (35 if upper >= 63 else 0)


def choose_score(dice, sheet):
    points = scores(dice)
    return max((i for i, value in enumerate(sheet) if value is None),
               key=lambda i: (points[i] - (12 if i == 6 else 0), -i))


def cpu_keep(dice, sheet):
    points = scores(dice)
    if any(sheet[i] is None and points[i] >= threshold
           for i, threshold in ((7, 25), (8, 24), (10, 30), (11, 50))):
        return set(range(5))
    counts = Counter(dice)
    face = max(counts, key=lambda value: (counts[value], sheet[value - 1] is None, value))
    if counts[face] < 3 and (sheet[9] is None or sheet[10] is None):
        windows = [set(range(start, start + size))
                   for size, role in ((4, 9), (5, 10)) if sheet[role] is None
                   for start in range(1, 8 - size)]
        window = max(windows, key=lambda run: len(run & counts.keys()))
        targets = window & counts.keys()
        if len(targets) >= 3:
            return {dice.index(value) for value in targets}
    return {index for index, value in enumerate(dice) if value == face}


class Yacht:
    def __init__(self, root):
        self.root = root
        root.title("ヨット — CPU対戦")
        root.geometry("700x665")
        root.minsize(520, 630)
        root.configure(bg="#142b25")
        header = tk.Frame(root, bg="#142b25")
        header.pack(fill="x", padx=20, pady=(16, 4))
        tk.Label(header, text="YACHT", font=("Georgia", 26, "bold"),
                 bg="#142b25", fg="#f6ce78").pack(side="left")
        tk.Button(header, text="最初から", command=self.restart).pack(side="right")
        self.status = tk.Label(root, bg="#142b25", fg="white", font=("", 11))
        self.status.pack(pady=4)
        self.tray = tk.Frame(root, bg="#1f5946")
        self.tray.pack(pady=6)
        self.dice_buttons = []
        for index in range(5):
            tile = tk.Canvas(self.tray, width=73, height=77, bg="#1f5946", highlightthickness=0)
            tile.grid(row=0, column=index, padx=2, pady=5)
            tile.bind("<Button-1>", lambda event, i=index: self.toggle(i))
            self.dice_buttons.append(tile)
        self.roll_button = tk.Button(root, command=self.roll, width=22, bg="#f6ce78", fg="#142b25")
        self.roll_button.pack(pady=6)
        table = tk.Frame(root, bg="#142b25")
        table.pack(fill="x", padx=24)
        table.columnconfigure(0, weight=3)
        for column, title in enumerate(("役", "自分・候補をクリック", "CPU")):
            tk.Label(table, text=title, width=19, bg="#142b25", fg="white").grid(row=0, column=column, sticky="ew")
        self.rows = []
        for i, name in enumerate(NAMES, 1):
            tk.Label(table, text=name, anchor="w", bg="#142b25", fg="white").grid(row=i, column=0, sticky="ew")
            button = tk.Button(table, width=16, command=lambda index=i-1: self.record(index))
            button.grid(row=i, column=1, sticky="ew")
            label = tk.Label(table, bg="#142b25", fg="white")
            label.grid(row=i, column=2, sticky="ew")
            self.rows.append((button, label))
        self.summary = tk.Label(root, bg="#142b25", fg="#f6ce78", font=("", 12, "bold"))
        self.summary.pack(pady=6)
        self.pending = None
        self.reset()

    def reset(self):
        if self.pending is not None:
            self.root.after_cancel(self.pending)
        self.pending = None
        self.player = [None] * len(NAMES)
        self.cpu = self.player.copy()
        self.dice = [1, 2, 3, 4, 5]
        self.held = set()
        self.rolls = 0
        self.notice = "サイコロを振って対戦を始めよう。"
        self.render()

    def restart(self):
        if not any(value is not None for value in self.player) or messagebox.askyesno("最初から", "対戦をリセットしますか？"):
            self.reset()

    def toggle(self, index):
        if self.pending is None and 0 < self.rolls < 3:
            self.held.symmetric_difference_update({index})
            self.render()

    def roll(self):
        self.dice = [value if i in self.held else random.randint(1, 6) for i, value in enumerate(self.dice)]
        self.rolls += 1
        self.notice = "得点を記録する役を選ぼう。" if self.rolls == 3 else "キープして振り直すか、役を選ぼう。"
        self.render()

    def record(self, role):
        self.player[role] = scores(self.dice)[role]
        self.notice = "CPUが考えています…"
        self.pending = self.root.after(450, self.cpu_turn)
        self.render()

    def cpu_turn(self):
        self.pending = None
        dice = [random.randint(1, 6) for _ in range(5)]
        for _ in range(2):
            keep = cpu_keep(dice, self.cpu)
            dice = [value if i in keep else random.randint(1, 6) for i, value in enumerate(dice)]
        role = choose_score(dice, self.cpu)
        self.cpu[role] = scores(dice)[role]
        self.rolls = 0
        self.held.clear()
        faces = " ".join(map(str, dice))
        self.notice = f"CPUの出目 {faces} → {NAMES[role]}に {self.cpu[role]} 点"
        self.render()

    def draw_die(self, tile, face, held):
        tile.delete("all")
        if held:
            tile.create_rectangle(2, 2, 70, 74, fill="#316c50", outline="#f6ce78", width=2)
        tile.create_polygon(13, 21, 25, 10, 63, 10, 51, 21, fill="#fff9ea")
        tile.create_polygon(51, 21, 63, 10, 63, 49, 51, 60, fill="#b6a78d")
        tile.create_rectangle(13, 21, 51, 60, fill="#eddfc4", outline="")
        for pip in PIPS[face]:
            x, y = 22 + (pip % 3) * 10, 30 + (pip // 3) * 10
            tile.create_oval(x - 2.5, y - 2.5, x + 2.5, y + 2.5, fill="#1b322a", outline="")
        if held:
            tile.create_text(36, 66, text="キープ", fill="#fff4c9", font=("", 8))

    def render(self):
        finished = all(value is not None for value in self.cpu)
        playing = not finished and self.pending is None
        options = scores(self.dice)
        for index, tile in enumerate(self.dice_buttons):
            self.draw_die(tile, self.dice[index], index in self.held)
        self.roll_button.configure(text="振り直す" if self.rolls else "サイコロを振る",
                                   state="normal" if playing and self.rolls < 3 and len(self.held) < 5 else "disabled")
        for i, (button, label) in enumerate(self.rows):
            saved = self.player[i]
            eligible = playing and self.rolls > 0 and saved is None
            button.configure(text=saved if saved is not None else options[i] if eligible else "—",
                             state="normal" if eligible else "disabled")
            label.configure(text=self.cpu[i] if self.cpu[i] is not None else "—")
        player_score, cpu_score = total(self.player), total(self.cpu)
        notice = self.notice
        if finished:
            result = "あなたの勝ち！" if player_score > cpu_score else "CPUの勝ち" if player_score < cpu_score else "引き分け"
            notice = f"対戦終了　{result}"
        else:
            turn = sum(value is not None for value in self.cpu) + 1
            notice = f"{turn}/12 ターン・残り {3 - self.rolls} 回　{notice}"
        self.status.configure(text=notice)
        self.summary.configure(text=f"自分 {player_score} 点　／　CPU {cpu_score} 点")


if __name__ == "__main__":
    app = tk.Tk()
    Yacht(app)
    app.mainloop()
