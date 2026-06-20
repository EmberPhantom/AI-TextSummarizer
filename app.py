import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import ttkbootstrap as tb
from ttkbootstrap.widgets.scrolled import ScrolledText
from ttkbootstrap.constants import *

# Import helper modules
import utils
from summarizer import TextSummarizer

class TextSummarizerApp:
    def __init__(self, master):
        self.master = master
        self.master.title("🤖 AI Text Summarizer")
        self.master.geometry("1000x700")
        self.master.minsize(800, 600)
        
        # Initialize summarizer with default model
        self.summarizer = TextSummarizer("t5-small")
        
        # Theme configuration
        self.style = tb.Style()
        self.current_theme = "superhero"
        self.style.theme_use(self.current_theme)
        
        # UI state variables
        self.status_var = tk.StringVar(value="Initializing application...")
        self.model_var = tk.StringVar(value="t5-small")
        
        # Stats variables
        self.orig_words_var = tk.StringVar(value="0")
        self.orig_chars_var = tk.StringVar(value="0")
        self.sum_words_var = tk.StringVar(value="0")
        self.sum_chars_var = tk.StringVar(value="0")
        self.reduction_var = tk.StringVar(value="0.0%")
        
        # Build UI layout
        self.create_widgets()
        
        # Warm-up the default model in a background thread on startup
        self.warmup_model()

    def create_widgets(self):
        # --- Top Header Panel ---
        header_frame = tb.Frame(self.master, padding=15, bootstyle="secondary")
        header_frame.pack(fill=X, side=TOP)
        
        title_label = tb.Label(
            header_frame, 
            text="🤖 AI Text Summarizer", 
            font=("Helvetica", 18, "bold"), 
            bootstyle="inverse-secondary"
        )
        title_label.pack(side=LEFT, padx=10)
        
        # Controls Group (Model & Theme selection)
        controls_frame = tb.Frame(header_frame, bootstyle="secondary")
        controls_frame.pack(side=RIGHT, padx=10)
        
        # Model selector
        tb.Label(controls_frame, text="Model:", bootstyle="inverse-secondary").pack(side=LEFT, padx=5)
        model_combo = tb.Combobox(
            controls_frame, 
            textvariable=self.model_var, 
            values=["t5-small", "facebook/bart-large-cnn"], 
            width=22, 
            state="readonly"
        )
        model_combo.pack(side=LEFT, padx=5)
        model_combo.bind("<<ComboboxSelected>>", self.on_model_changed)
        
        # Theme selector
        tb.Label(controls_frame, text="Theme:", bootstyle="inverse-secondary").pack(side=LEFT, padx=5)
        theme_combo = tb.Combobox(
            controls_frame, 
            values=["superhero", "darkly", "cyborg", "flatly", "cosmo", "yeti"], 
            width=12, 
            state="readonly"
        )
        theme_combo.pack(side=LEFT, padx=5)
        theme_combo.set(self.current_theme)
        theme_combo.bind("<<ComboboxSelected>>", self.on_theme_changed)
        
        # --- Main Workspace Panel (Split into Left Input / Right Output) ---
        workspace = tb.Frame(self.master, padding=15)
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_columnconfigure(1, weight=1)
        workspace.grid_rowconfigure(0, weight=1)
        
        # Left Pane: Input Text Card
        left_pane = tb.Labelframe(workspace, text=" Input Document ", padding=10, bootstyle="primary")
        left_pane.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        
        self.input_text = ScrolledText(left_pane, wrap=WORD, font=("Segoe UI", 11))
        self.input_text.pack(fill=BOTH, expand=True, pady=(0, 5))
        self.input_text.bind("<KeyRelease>", self.on_input_changed)
        
        # Left Pane Bottom Bar (Counts & Clear)
        left_bottom = tb.Frame(left_pane)
        left_bottom.pack(fill=X)
        
        self.lbl_input_counts = tb.Label(
            left_bottom, 
            text="Words: 0 | Chars: 0", 
            font=("Segoe UI", 9), 
            bootstyle="muted"
        )
        self.lbl_input_counts.pack(side=LEFT, pady=5)
        
        self.btn_clear = tb.Button(
            left_bottom, 
            text="Clear Input", 
            bootstyle="outline-danger", 
            command=self.clear_fields
        )
        self.btn_clear.pack(side=RIGHT, pady=2)
        
        # Right Pane: Output Summary Card
        right_pane = tb.Labelframe(workspace, text=" AI Summary ", padding=10, bootstyle="success")
        right_pane.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        
        self.output_text = ScrolledText(right_pane, wrap=WORD, font=("Segoe UI", 11))
        self.output_text.pack(fill=BOTH, expand=True, pady=(0, 5))
        self.output_text.text.config(state=DISABLED) # Initially read-only
        
        # Right Pane Bottom Bar (Counts, Copy & Save)
        right_bottom = tb.Frame(right_pane)
        right_bottom.pack(fill=X)
        
        self.lbl_output_counts = tb.Label(
            right_bottom, 
            text="Words: 0 | Chars: 0", 
            font=("Segoe UI", 9), 
            bootstyle="muted"
        )
        self.lbl_output_counts.pack(side=LEFT, pady=5)
        
        self.btn_save = tb.Button(
            right_bottom, 
            text="Save File", 
            bootstyle="outline-success", 
            command=self.save_summary_to_file
        )
        self.btn_save.pack(side=RIGHT, padx=5, pady=2)
        
        self.btn_copy = tb.Button(
            right_bottom, 
            text="Copy Summary", 
            bootstyle="outline-success", 
            command=self.copy_to_clipboard
        )
        self.btn_copy.pack(side=RIGHT, pady=2)
        
        # --- Bottom Statistics & Status Panel ---
        bottom_panel = tb.Frame(self.master, padding=10, bootstyle="light")
        bottom_panel.pack(fill=X, side=BOTTOM)
        
        # Progress Bar & Status Text
        status_frame = tb.Frame(bottom_panel, bootstyle="light")
        status_frame.pack(fill=X, side=TOP, pady=(0, 5))
        
        self.lbl_status = tb.Label(
            status_frame, 
            textvariable=self.status_var, 
            font=("Segoe UI", 10, "italic"),
            bootstyle="primary"
        )
        self.lbl_status.pack(side=LEFT, padx=5)
        
        self.progress_bar = tb.Progressbar(
            status_frame, 
            orient=HORIZONTAL, 
            mode="indeterminate", 
            length=200, 
            bootstyle="primary"
        )
        self.progress_bar.pack(side=RIGHT, padx=5)
        
        # Horizontal line
        tb.Separator(bottom_panel, orient=HORIZONTAL).pack(fill=X, pady=5)
        
        # Statistics Dashboard
        stats_frame = tb.Frame(bottom_panel, bootstyle="light")
        stats_frame.pack(fill=X, side=TOP, pady=5)
        
        # Center the stats grid columns
        for i in range(3):
            stats_frame.grid_columnconfigure(i, weight=1)
            
        # Metric Card 1: Original Words
        card1 = tb.Frame(stats_frame, padding=10, bootstyle="secondary")
        card1.grid(row=0, column=0, padx=5, sticky="ew")
        tb.Label(card1, text="ORIGINAL WORDS", font=("Segoe UI", 8, "bold"), bootstyle="secondary-inverse").pack()
        tb.Label(card1, textvariable=self.orig_words_var, font=("Segoe UI", 16, "bold"), bootstyle="secondary-inverse").pack()
        
        # Metric Card 2: Summary Words
        card2 = tb.Frame(stats_frame, padding=10, bootstyle="secondary")
        card2.grid(row=0, column=1, padx=5, sticky="ew")
        tb.Label(card2, text="SUMMARY WORDS", font=("Segoe UI", 8, "bold"), bootstyle="secondary-inverse").pack()
        tb.Label(card2, textvariable=self.sum_words_var, font=("Segoe UI", 16, "bold"), bootstyle="secondary-inverse").pack()
        
        # Metric Card 3: Reduction
        card3 = tb.Frame(stats_frame, padding=10, bootstyle="primary")
        card3.grid(row=0, column=2, padx=5, sticky="ew")
        tb.Label(card3, text="WORD REDUCTION", font=("Segoe UI", 8, "bold"), bootstyle="primary-inverse").pack()
        tb.Label(card3, textvariable=self.reduction_var, font=("Segoe UI", 16, "bold"), bootstyle="primary-inverse").pack()
        
        # --- Center Generate Button Floating above ---
        # Add action frame between inputs and output/stats
        action_frame = tb.Frame(self.master, padding=5)
        action_frame.pack(fill=X, side=BOTTOM, pady=5)
        
        self.btn_generate = tb.Button(
            action_frame, 
            text="⚡ Generate AI Summary", 
            bootstyle="primary", 
            command=self.start_summarization
        )
        self.btn_generate.pack(pady=5, ipady=5)
        
        # Now pack workspace which fills the remaining middle area
        workspace.pack(fill=BOTH, expand=True)

    def warmup_model(self):
        """Warm up model inside a thread to prevent app freezing at startup."""
        self.set_ui_state(DISABLED)
        self.progress_bar.start(10)
        self.status_var.set("Initializing AI Model (t5-small)...")
        
        threading.Thread(
            target=self._async_warmup, 
            daemon=True
        ).start()

    def _async_warmup(self):
        try:
            self.summarizer.load_model(progress_callback=self._thread_safe_status)
            self.master.after(0, self._warmup_complete)
        except Exception as e:
            self.master.after(0, self._warmup_failed, str(e))

    def _warmup_complete(self):
        self.status_var.set("Ready")
        self.progress_bar.stop()
        self.set_ui_state(NORMAL)

    def _warmup_failed(self, error_msg):
        self.status_var.set("Failed to load model on startup.")
        self.progress_bar.stop()
        self.set_ui_state(NORMAL)
        messagebox.showerror(
            "Initialization Error", 
            f"Could not load the summarization model. Details:\n{error_msg}\n\n"
            "Please check internet connection or permissions."
        )

    def _thread_safe_status(self, msg):
        self.master.after(0, self.status_var.set, msg)

    def on_model_changed(self, event):
        selected_model = self.model_var.get()
        self.status_var.set(f"Changing model to {selected_model}...")
        self.set_ui_state(DISABLED)
        self.progress_bar.start(10)
        
        threading.Thread(
            target=self._async_change_model, 
            args=(selected_model,), 
            daemon=True
        ).start()

    def _async_change_model(self, model_name):
        try:
            self.summarizer.change_model(model_name, progress_callback=self._thread_safe_status)
            self.master.after(0, self._warmup_complete)
        except Exception as e:
            self.master.after(0, self._warmup_failed, str(e))

    def on_theme_changed(self, event):
        theme = event.widget.get()
        self.style.theme_use(theme)
        self.current_theme = theme

    def on_input_changed(self, event=None):
        input_text = self.input_text.get("1.0", tk.END).strip()
        words = utils.count_words(input_text)
        chars = utils.count_characters(input_text)
        self.lbl_input_counts.config(text=f"Words: {words} | Chars: {chars}")
        self.orig_words_var.set(str(words))
        self.orig_chars_var.set(str(chars))

    def clear_fields(self):
        self.input_text.delete("1.0", tk.END)
        
        self.output_text.text.config(state=NORMAL)
        self.output_text.delete("1.0", tk.END)
        self.output_text.text.config(state=DISABLED)
        
        # Reset counters
        self.lbl_input_counts.config(text="Words: 0 | Chars: 0")
        self.lbl_output_counts.config(text="Words: 0 | Chars: 0")
        self.orig_words_var.set("0")
        self.orig_chars_var.set("0")
        self.sum_words_var.set("0")
        self.sum_chars_var.set("0")
        self.reduction_var.set("0.0%")
        self.status_var.set("Ready")

    def start_summarization(self):
        text = self.input_text.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Warning", "Input text field is empty. Please add some text to summarize.")
            return

        self.set_ui_state(DISABLED)
        self.progress_bar.start(10)
        self.status_var.set("Summarizing...")
        
        threading.Thread(
            target=self._async_summarize, 
            args=(text,), 
            daemon=True
        ).start()

    def _async_summarize(self, text):
        try:
            summary = self.summarizer.summarize(text, progress_callback=self._thread_safe_status)
            self.master.after(0, self._summarize_complete, summary)
        except Exception as e:
            self.master.after(0, self._summarize_failed, str(e))

    def _summarize_complete(self, summary):
        # Enable output text temporarily to update content
        self.output_text.text.config(state=NORMAL)
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", summary)
        self.output_text.text.config(state=DISABLED)
        
        self.status_var.set("Done")
        self.progress_bar.stop()
        self.set_ui_state(NORMAL)
        
        # Update output counts and reduction statistics
        sum_words = utils.count_words(summary)
        sum_chars = utils.count_characters(summary)
        self.lbl_output_counts.config(text=f"Words: {sum_words} | Chars: {sum_chars}")
        
        self.sum_words_var.set(str(sum_words))
        self.sum_chars_var.set(str(sum_chars))
        
        orig_words = int(self.orig_words_var.get())
        reduction = utils.calculate_reduction(orig_words, sum_words)
        self.reduction_var.set(f"{reduction}%")

    def _summarize_failed(self, error_msg):
        self.status_var.set("Error during summarization.")
        self.progress_bar.stop()
        self.set_ui_state(NORMAL)
        messagebox.showerror(
            "Summarization Failed", 
            f"An error occurred during summarization:\n{error_msg}"
        )

    def set_ui_state(self, state):
        """Enable or disable interactive widgets during model operations."""
        self.btn_generate.config(state=state)
        self.btn_clear.config(state=state)
        self.btn_copy.config(state=state)
        self.btn_save.config(state=state)

    def copy_to_clipboard(self):
        summary = self.output_text.get("1.0", tk.END).strip()
        if not summary:
            messagebox.showinfo("Information", "Nothing to copy. Please generate a summary first.")
            return
        
        try:
            self.master.clipboard_clear()
            self.master.clipboard_append(summary)
            self.master.update()  # keeps clipboard after app is closed
            self.status_var.set("Summary copied to clipboard!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy to clipboard: {e}")

    def save_summary_to_file(self):
        summary = self.output_text.get("1.0", tk.END).strip()
        if not summary:
            messagebox.showwarning("Warning", "There is no summary content to save.")
            return
            
        # Open file save dialog
        initial_dir = os.path.join(os.getcwd(), "summaries")
        if not os.path.exists(initial_dir):
            os.makedirs(initial_dir, exist_ok=True)
            
        filepath = filedialog.asksaveasfilename(
            initialdir=initial_dir,
            title="Save Summary",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        
        if filepath:
            success = utils.save_file(filepath, summary)
            if success:
                self.status_var.set(f"File saved to {os.path.basename(filepath)}")
                messagebox.showinfo("Success", f"Summary saved successfully to:\n{filepath}")
            else:
                messagebox.showerror("Error", "Could not save file. Check permissions or filepath.")

if __name__ == "__main__":
    # Create the main window using ttkbootstrap window class
    root = tb.Window(title="AI Text Summarizer", themename="superhero")
    app = TextSummarizerApp(root)
    root.mainloop()
