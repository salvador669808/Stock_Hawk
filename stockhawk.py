"""StockHawk - a small stock trend predictor with a chatbot.

Run this file in Thonny (green Run button).
Not financial advice.
"""

import threading
import tkinter as tk
from tkinter import ttk, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import predictor
from chatbot import StockHawkBot


class StockHawkApp:
    def __init__(self, root):
        self.root = root
        self.root.title("StockHawk")
        self.root.geometry("1100x650")
        self.bot = StockHawkBot()
        self.result = None

        self._build_top_bar()
        self._build_main()
        self._chat_add("StockHawk", f"Hi! I'm in {self.bot.mode} mode. "
                                    "Analyze a ticker, then ask me about it.")

    # ---------- UI ----------
    def _build_top_bar(self):
        bar = ttk.Frame(self.root, padding=8)
        bar.pack(fill="x")

        ttk.Label(bar, text="StockHawk", font=("Helvetica", 16, "bold")).pack(side="left", padx=(0, 16))
        ttk.Label(bar, text="Ticker:").pack(side="left")
        self.ticker_var = tk.StringVar(value="AAPL")
        entry = ttk.Entry(bar, textvariable=self.ticker_var, width=10)
        entry.pack(side="left", padx=4)
        entry.bind("<Return>", lambda e: self.analyze())

        ttk.Label(bar, text="Period:").pack(side="left", padx=(12, 0))
        self.period_var = tk.StringVar(value="1y")
        ttk.Combobox(bar, textvariable=self.period_var, width=6, state="readonly",
                     values=["3mo", "6mo", "1y", "2y", "5y"]).pack(side="left", padx=4)

        ttk.Label(bar, text="Forecast days:").pack(side="left", padx=(12, 0))
        self.horizon_var = tk.IntVar(value=5)
        ttk.Spinbox(bar, from_=1, to=30, textvariable=self.horizon_var, width=4).pack(side="left", padx=4)

        self.btn = ttk.Button(bar, text="Analyze", command=self.analyze)
        self.btn.pack(side="left", padx=12)
        self.status = ttk.Label(bar, text="")
        self.status.pack(side="left")

    def _build_main(self):
        main = ttk.PanedWindow(self.root, orient="horizontal")
        main.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Left: chart
        left = ttk.Frame(main)
        self.fig = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_title("Enter a ticker and click Analyze")
        self.canvas = FigureCanvasTkAgg(self.fig, master=left)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        main.add(left, weight=3)

        # Right: summary + chat
        right = ttk.Frame(main)
        main.add(right, weight=2)

        ttk.Label(right, text="Analysis", font=("Helvetica", 11, "bold")).pack(anchor="w")
        self.summary = tk.Text(right, height=14, wrap="word", state="disabled")
        self.summary.pack(fill="x", pady=(0, 8))

        ttk.Label(right, text=f"Chat ({self.bot.mode} mode)", font=("Helvetica", 11, "bold")).pack(anchor="w")
        self.chat = tk.Text(right, wrap="word", state="disabled")
        self.chat.pack(fill="both", expand=True)

        row = ttk.Frame(right)
        row.pack(fill="x", pady=(6, 0))
        self.chat_var = tk.StringVar()
        chat_entry = ttk.Entry(row, textvariable=self.chat_var)
        chat_entry.pack(side="left", fill="x", expand=True)
        chat_entry.bind("<Return>", lambda e: self.send_chat())
        ttk.Button(row, text="Send", command=self.send_chat).pack(side="left", padx=(6, 0))

    # ---------- Analysis ----------
    def analyze(self):
        ticker = self.ticker_var.get()
        period = self.period_var.get()
        try:
            horizon = int(self.horizon_var.get())
        except (ValueError, tk.TclError):
            horizon = 5
        self.btn.config(state="disabled")
        self.status.config(text="Loading...")
        threading.Thread(target=self._analyze_worker, args=(ticker, period, horizon), daemon=True).start()

    def _analyze_worker(self, ticker, period, horizon):
        try:
            result = predictor.analyze(ticker, period, horizon)
            self.root.after(0, self._show_result, result)
        except Exception as e:
            self.root.after(0, self._show_error, str(e))

    def _show_error(self, msg):
        self.btn.config(state="normal")
        self.status.config(text="")
        messagebox.showerror("StockHawk", msg)

    def _show_result(self, r):
        self.result = r
        self.btn.config(state="normal")
        self.status.config(text=f"{r['ticker']}: {r['outlook']}")

        text = predictor.summary_text(r)
        self.bot.set_context(text)
        self.summary.config(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("end", text)
        self.summary.config(state="disabled")

        df = r["history"]
        self.ax.clear()
        self.ax.plot(df.index, df["Close"], label="Close")
        self.ax.plot(df.index, r["sma20"], label="SMA20", alpha=0.7)
        self.ax.plot(df.index, r["sma50"], label="SMA50", alpha=0.7)
        fx = [df.index[-1]] + r["forecast_dates"]
        fy = [r["last_price"]] + r["forecast_prices"]
        self.ax.plot(fx, fy, "--", marker="o", label="Forecast")
        self.ax.set_title(f"{r['ticker']} - {r['outlook']}")
        self.ax.legend()
        self.ax.grid(alpha=0.3)
        self.fig.autofmt_xdate()
        self.canvas.draw()

    # ---------- Chat ----------
    def _chat_add(self, who, text):
        self.chat.config(state="normal")
        self.chat.insert("end", f"{who}: {text}\n\n")
        self.chat.see("end")
        self.chat.config(state="disabled")

    def send_chat(self):
        msg = self.chat_var.get().strip()
        if not msg:
            return
        self.chat_var.set("")
        self._chat_add("You", msg)
        threading.Thread(target=self._chat_worker, args=(msg,), daemon=True).start()

    def _chat_worker(self, msg):
        reply = self.bot.ask(msg)
        self.root.after(0, self._chat_add, "StockHawk", reply)


if __name__ == "__main__":
    root = tk.Tk()
    StockHawkApp(root)
    root.mainloop()
