"""EASTER EGGS FEATURE for Sadanservice Taxi - small hidden surprises everywhere.

  * Click the "Sadanservice Taxi" logo 5 times  -> a taxi drives across the header
  * Type the Konami code anywhere        -> confetti and a Namaste message
        (Up Up Down Down Left Right Left Right  b  a)
  * Type  momo / chiya / everest / namaste / dal bhat  (not in password boxes)
  * Double-click any vehicle icon        -> it honks (see sadanservicevehicleicons.py)
  * Click the black panel's greeting on the login page -> Nepali phrases
  * Click your avatar on the Profile tab -> another Nepali phrase
  * Every screen has a "Did you know?" fact at the bottom - click it for more
"""
import random
import time
import tkinter as tk

from sadanservicetheme import BLACK, WHITE, CRIMSON, BLUE, GREY_BG, MUTED, FONT

FACTS = [
    "Mount Everest, called Sagarmatha in Nepali, is 8,848.86 m tall.",
    "Nepal's flag is the only national flag in the world that is not a rectangle.",
    "Lumbini, in Nepal, is the birthplace of the Buddha.",
    "Kathmandu Valley has seven UNESCO World Heritage monument zones.",
    "Nepal has eight of the world's fourteen mountains above 8,000 metres.",
    "Namaste literally means 'I bow to you'.",
    "'Bistarai jaanus' means 'go slowly' - good advice on any road.",
    "'Chiya' is Nepali for tea. Every good journey needs a chiya stop.",
    "Dal bhat power, 24 hour!",
]

GREETINGS = [
    ("Namaste", "hello"),
    ("Subha yatra!", "have a good trip"),
    ("Dhanyabad", "thank you"),
    ("Ramro cha", "it is good"),
    ("Bistarai jaanus", "please go slowly"),
]

WORDS = {
    "momo": "Momo mode on! Steamed to perfection.",
    "chiya": "Chiya break! Drivers, take five.",
    "everest": "Sagarmatha: 8,848.86 m. No taxi route yet.",
    "namaste": "Namaste! Thank you for riding with Sadanservice.",
    "dal bhat": "Dal bhat power, 24 hour!",
}

KONAMI = ["Up", "Up", "Down", "Down", "Left", "Right", "Left", "Right", "b", "a"]

_state = {"fact": -1, "greet": -1}


def next_fact():
    """A random fact, never the same one twice in a row."""
    choices = [i for i in range(len(FACTS)) if i != _state["fact"]]
    _state["fact"] = random.choice(choices)
    return FACTS[_state["fact"]]


def next_greeting():
    _state["greet"] = (_state["greet"] + 1) % len(GREETINGS)
    return GREETINGS[_state["greet"]]


def fact_footer(parent, bg=GREY_BG):
    """A small 'Did you know?' line. Click it for another fact."""
    lbl = tk.Label(parent, text="Did you know?  " + next_fact(), bg=bg,
                   fg=MUTED, font=(FONT, 11, "italic"), anchor="w",
                   cursor="hand2")
    lbl.bind("<Button-1>",
             lambda e: lbl.config(text="Did you know?  " + next_fact()))
    return lbl


def toast(root, text, ms=2800):
    """A small black message that pops up at the bottom of the window."""
    lbl = tk.Label(root, text=text, bg=BLACK, fg=WHITE, font=(FONT, 14),
                   padx=22, pady=10)
    lbl.place(relx=.5, rely=.94, anchor="center")
    lbl.lift()

    def remove():
        try:
            lbl.destroy()
        except tk.TclError:
            pass

    root.after(ms, remove)


def logo_easter_egg(logo, bar):
    """Click the logo 5 times within 3 seconds: a taxi drives across the bar."""
    clicks = []

    def on_click(event=None):
        now = time.time()
        clicks.append(now)
        clicks[:] = [t for t in clicks if now - t < 3]
        if len(clicks) >= 5:
            clicks.clear()
            taxi_drive(bar)

    logo.bind("<Button-1>", on_click)


def taxi_drive(bar):
    from sadanservicevehicleicons import VehicleIcon
    bar.update_idletasks()
    width = max(bar.winfo_width(), 600)
    car = VehicleIcon(bar, "Sedan", scale=0.9, bg=BLACK, color=WHITE,
                      glass=BLACK, click_honk=False)
    note = tk.Label(bar, text="Taxi sadanservice!", bg=BLACK, fg=CRIMSON,
                    font=(FONT, 16, "bold"))
    y = max((bar.winfo_height() - 34) // 2, 4)
    pos = [-100]

    def step():
        try:
            pos[0] += 14
            car.place(x=pos[0], y=y)
            note.place(x=pos[0] - 100, y=y + 4)
            if pos[0] < width + 120:
                bar.after(16, step)
            else:
                car.destroy()
                note.destroy()
        except tk.TclError:
            pass

    step()


def confetti(root):
    """Konami code: a window of falling Nepal-coloured confetti."""
    win = tk.Toplevel(root)
    win.title("Namaste!")
    win.configure(bg=BLACK)
    w, h = 560, 380
    win.geometry(f"{w}x{h}+{root.winfo_rootx() + 120}+{root.winfo_rooty() + 120}")
    win.transient(root)
    canvas = tk.Canvas(win, bg=BLACK, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    colors = [CRIMSON, BLUE, WHITE, "#F2C94C"]
    pieces = []
    for _ in range(90):
        x, y = random.randint(0, w), random.randint(-h, 0)
        s = random.randint(5, 10)
        pid = canvas.create_rectangle(x, y, x + s, y + s,
                                      fill=random.choice(colors), outline="")
        pieces.append([pid, random.uniform(-1, 1), random.uniform(2, 6)])
    canvas.create_text(w / 2, 140, text="Namaste!", fill=WHITE,
                       font=(FONT, 44, "bold"), tags="msg")
    canvas.create_text(w / 2, 200, text="You found the secret code.",
                       fill="#DDDDDD", font=(FONT, 18), tags="msg")
    canvas.create_text(w / 2, 232, text="Subha yatra from the Sadanservice Taxi team",
                       fill=CRIMSON, font=(FONT, 16, "bold"), tags="msg")
    canvas.create_text(w / 2, h - 18, text="(click to close)", fill="#777777",
                       font=(FONT, 11), tags="msg")
    alive = [True]

    def close(event=None):
        alive[0] = False
        try:
            win.destroy()
        except tk.TclError:
            pass

    canvas.bind("<Button-1>", close)
    win.after(6500, close)

    def fall():
        if not alive[0]:
            return
        try:
            for p in pieces:
                canvas.move(p[0], p[1], p[2])
                if canvas.coords(p[0])[1] > h:
                    canvas.move(p[0], 0, -h - 20)
            canvas.tag_raise("msg")
            win.after(30, fall)
        except tk.TclError:
            pass

    fall()


def install_global(root):
    """Call once at start-up: enables the keyboard easter eggs everywhere."""
    typed = {"keys": [], "text": ""}

    def on_key(event):
        key = event.keysym.lower() if len(event.keysym) == 1 else event.keysym
        typed["keys"].append(key)
        del typed["keys"][:-len(KONAMI)]
        if typed["keys"] == KONAMI:
            typed["keys"].clear()
            confetti(root)
            return
        try:                                   # never listen inside password boxes
            if str(event.widget.cget("show")):
                return
        except Exception:
            pass
        if event.char and event.char.isprintable():
            typed["text"] = (typed["text"] + event.char.lower())[-12:]
            for word, message in WORDS.items():
                if typed["text"].endswith(word):
                    typed["text"] = ""
                    toast(root, message)
                    break

    root.bind_all("<Key>", on_key)
