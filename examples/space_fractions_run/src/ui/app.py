"""Polished Tkinter desktop GUI for Space Fractions.

Scene flow (matching the Use Case Diagram and Activity Diagram):

    Intro / Splash Screen -> Main Menu -> Gameplay -> Ending Scene
    Main Menu also offers View Score/History, Help, and Admin: Manage Questions.
"""

from __future__ import annotations

import random
import tkinter as tk
from tkinter import messagebox
from typing import List, Optional

from components.admin_component import AdminComponent
from components.game_component import GameComponent
from components.question_component import QuestionComponent
from components.user_component import (
    AuthenticationError,
    UserComponent,
    UsernameTakenError,
)
from domain.models import Game, InvalidTransitionError, User
from storage.repository import Repository, SQLiteRepository, default_questions
from ui.feedback import build_feedback, ending_feedback, parse_options

# Space-themed palette
BG = "#0b1026"
PANEL = "#131a38"
FG = "#e6e8ff"
MUTED = "#8b93c9"
ACCENT = "#7c5cff"
ACCENT_DARK = "#5b3fd4"
GOLD = "#ffd166"
GREEN = "#4ade80"
RED = "#f87171"

FONT_TITLE = ("Helvetica", 34, "bold")
FONT_HEADING = ("Helvetica", 20, "bold")
FONT_BODY = ("Helvetica", 13)
FONT_SMALL = ("Helvetica", 11)


class SpaceFractionsApp:
    """Main Tkinter application controller and view."""

    def __init__(self, root: tk.Tk, repository: Optional[Repository] = None) -> None:
        self.root = root
        self.root.title("Space Fractions — 6th Grade Fraction Mission")
        self.root.geometry("920x660")
        self.root.configure(bg=BG)
        self.root.minsize(720, 560)

        self.repository: Repository = repository or SQLiteRepository("spacefractions.db")
        self.question_component = QuestionComponent(self.repository)
        self.user_component = UserComponent(self.repository)
        self.admin_component = AdminComponent(
            self.repository, self.question_component, self.user_component
        )
        self.game_component = GameComponent(
            self.repository, self.question_component
        )

        self.current_user: Optional[User] = None
        self.current_game: Optional[Game] = None

        self._intro_active = False
        self._stars: List = []
        self._admin_question_ids: List[str] = []

        self._seed_defaults()
        self._show_intro()

    # ------------------------------------------------------------------ setup
    def _seed_defaults(self) -> None:
        if not self.question_component.list_questions():
            for question in default_questions():
                self.question_component.add_question(
                    question.prompt, question.get_options(), question.correct_index
                )
        if self.user_component.get_by_username("admin") is None:
            self.user_component.register("admin", "admin123", role="admin")

    def _clear(self) -> None:
        self._intro_active = False
        for child in self.root.winfo_children():
            child.destroy()

    # ------------------------------------------------------------ ui helpers
    def _label(
        self,
        parent,
        text: str,
        font=FONT_BODY,
        fg=FG,
        bg=None,
        pady: int = 2,
        **kwargs,
    ) -> tk.Label:
        return tk.Label(
            parent, text=text, font=font, fg=fg, bg=bg or parent["bg"], pady=pady, **kwargs
        )

    def _button(
        self,
        parent,
        text: str,
        command,
        width: int = 26,
        bg=ACCENT,
        fg="white",
        font=FONT_BODY,
        pady: int = 8,
    ) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            width=width,
            bg=bg,
            fg=fg,
            activebackground=ACCENT_DARK,
            activeforeground="white",
            font=font,
            relief="flat",
            cursor="hand2",
            pady=pady,
        )

    def _entry(self, parent, show: str = "", width: int = 30) -> tk.Entry:
        return tk.Entry(
            parent,
            show=show,
            width=width,
            bg="#1d2650",
            fg=FG,
            insertbackground=FG,
            font=FONT_BODY,
            relief="flat",
        )

    # ------------------------------------------------------------ intro scene
    def _show_intro(self) -> None:
        self._clear()
        self._intro_active = True
        canvas = tk.Canvas(self.root, bg=BG, highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        self._stars = []
        for _ in range(90):
            x = random.randint(0, 920)
            y = random.randint(0, 660)
            size = random.randint(1, 3)
            star = canvas.create_oval(x, y, x + size, y + size, fill="white", outline="")
            self._stars.append((star, random.uniform(0.4, 1.6)))

        canvas.create_text(
            460, 210, text="SPACE FRACTIONS", fill=GOLD, font=("Helvetica", 46, "bold")
        )
        canvas.create_text(
            460, 275, text="6th Grade Fraction Mission", fill=FG, font=("Helvetica", 22)
        )
        canvas.create_text(
            460, 320,
            text="Answer fraction questions. Earn points. Reach the stars.",
            fill=MUTED, font=FONT_BODY,
        )
        start_btn = tk.Button(
            self.root,
            text="🚀  Start / Main Menu",
            command=self._show_main_menu,
            bg=ACCENT,
            fg="white",
            activebackground=ACCENT_DARK,
            activeforeground="white",
            font=("Helvetica", 15, "bold"),
            relief="flat",
            cursor="hand2",
            padx=28,
            pady=12,
        )
        start_btn_window = canvas.create_window(460, 430, window=start_btn)
        self._animate_stars(canvas)

    def _animate_stars(self, canvas: tk.Canvas) -> None:
        if not self._intro_active:
            return
        for item, speed in self._stars:
            canvas.move(item, 0, speed)
            _x1, y1, _x2, y2 = canvas.coords(item)
            if y1 > 660:
                canvas.move(item, 0, -(y2 + 30))
        self.root.after(40, lambda: self._animate_stars(canvas))

    # ------------------------------------------------------------ main menu
    def _show_main_menu(self) -> None:
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="both", expand=True, padx=60, pady=30)

        self._label(frame, "Main Menu", font=FONT_TITLE, fg=GOLD, pady=14).pack()
        self._label(
            frame,
            "Enter a username to play, or log in / register to keep your history.",
            fg=MUTED,
            font=FONT_SMALL,
        ).pack(pady=(0, 12))

        form = tk.Frame(frame, bg=BG)
        form.pack(pady=6)

        tk.Label(form, text="Username", bg=BG, fg=FG, font=FONT_SMALL).grid(
            row=0, column=0, sticky="e", padx=8, pady=4
        )
        self.username_entry = self._entry(form)
        self.username_entry.grid(row=0, column=1, pady=4)

        tk.Label(form, text="Password", bg=BG, fg=FG, font=FONT_SMALL).grid(
            row=1, column=0, sticky="e", padx=8, pady=4
        )
        self.password_entry = self._entry(form, show="*")
        self.password_entry.grid(row=1, column=1, pady=4)

        actions = tk.Frame(frame, bg=BG)
        actions.pack(pady=6)
        self._button(actions, "Login", self._login, width=12).grid(row=0, column=0, padx=6)
        self._button(actions, "Register", self._register, width=12).grid(row=0, column=1, padx=6)

        self.menu_status = self._label(frame, "", fg=GREEN, font=FONT_SMALL)
        self.menu_status.pack(pady=4)

        menu_buttons = tk.Frame(frame, bg=BG)
        menu_buttons.pack(pady=16)
        self._button(menu_buttons, "▶  Play Game", self._play_game).grid(row=0, column=0, pady=6)
        self._button(menu_buttons, "📊  View Score / History", self._show_history, bg="#2b7a78").grid(
            row=1, column=0, pady=6
        )
        self._button(menu_buttons, "❓  Help", self._show_help, bg="#3a4f9e").grid(row=2, column=0, pady=6)
        self._button(menu_buttons, "🛠  Admin: Manage Questions", self._show_admin, bg="#7a3a6b").grid(
            row=3, column=0, pady=6
        )

    def _set_menu_status(self, text: str, color: str = GREEN) -> None:
        if hasattr(self, "menu_status"):
            self.menu_status.config(text=text, fg=color)

    def _login(self) -> None:
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        try:
            self.current_user = self.user_component.authenticate(username, password)
            self._set_menu_status(f"Logged in as {self.current_user.username} ✦", GREEN)
        except AuthenticationError as exc:
            self._set_menu_status(str(exc), RED)
            messagebox.showerror("Login failed", str(exc))

    def _register(self) -> None:
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        try:
            self.current_user = self.user_component.register(username, password)
            self._set_menu_status(f"Welcome aboard, {self.current_user.username}!", GREEN)
        except (ValueError, UsernameTakenError) as exc:
            self._set_menu_status(str(exc), RED)
            messagebox.showerror("Registration failed", str(exc))

    def _play_game(self) -> None:
        username = self.username_entry.get().strip() or "Player"
        if self.current_user is None or self.current_user.username != username:
            self.current_user = self.user_component.get_or_create(username)
        questions = self.question_component.list_questions()
        if not questions:
            messagebox.showwarning("No questions", "There are no questions to play yet.")
            return
        self.current_game = self.game_component.start_game(self.current_user, questions)
        self._show_gameplay()

    # ------------------------------------------------------------ gameplay
    def _show_gameplay(self) -> None:
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="both", expand=True, padx=50, pady=28)

        top = tk.Frame(frame, bg=BG)
        top.pack(fill="x", pady=(0, 14))
        self.score_label = self._label(top, "", font=("Helvetica", 16, "bold"), fg=GOLD)
        self.score_label.pack(side="left")
        self.progress_label = self._label(top, "", font=("Helvetica", 14), fg=MUTED)
        self.progress_label.pack(side="right")

        self.question_label = self._label(
            frame, "", font=("Helvetica", 22, "bold"), wraplength=760, pady=20
        )
        self.question_label.pack(pady=(10, 18))

        options = tk.Frame(frame, bg=BG)
        options.pack(pady=6)
        self.answer_buttons: List[tk.Button] = []
        for idx in range(4):
            btn = self._button(
                options, "", lambda i=idx: self._submit_answer(i), width=44, bg="#22305e"
            )
            btn.grid(row=idx, column=0, pady=7)
            self.answer_buttons.append(btn)

        self.feedback_label = self._label(frame, "", font=("Helvetica", 15, "bold"))
        self.feedback_label.pack(pady=14)

        controls = tk.Frame(frame, bg=BG)
        controls.pack(pady=8)
        self._button(controls, "⏸  Pause", self._pause_game, width=12, bg="#b07d2b").grid(
            row=0, column=0, padx=6
        )
        self._button(controls, "▶  Resume", self._resume_game, width=12, bg="#2b7a78").grid(
            row=0, column=1, padx=6
        )
        self._button(controls, "⏹  End Game", self._end_game, width=12, bg="#b23a3a").grid(
            row=0, column=2, padx=6
        )
        self._button(frame, "Main Menu", self._show_main_menu, width=16, bg="#3a4f9e").pack(pady=14)

        self._render_question()

    def _render_question(self) -> None:
        if self.current_game is None:
            return
        question = self.current_game.current_question()
        if question is None:
            self._show_ending()
            return

        self.question_label.config(text=question.get_prompt())
        self.score_label.config(text=f"Score: {self.current_game.view_score()}")
        self.progress_label.config(
            text=(
                f"Question {self.current_game.current_index + 1} of "
                f"{self.current_game.total_questions()}"
            )
        )
        options = question.get_options()
        for idx, btn in enumerate(self.answer_buttons):
            if idx < len(options):
                btn.config(
                    text=f"{chr(65 + idx)}.  {options[idx]}",
                    state=tk.NORMAL,
                    command=lambda i=idx: self._submit_answer(i),
                )
            else:
                btn.config(text="", state=tk.DISABLED, command=lambda: None)
        self.feedback_label.config(text="")

    def _submit_answer(self, answer_index: int) -> None:
        if self.current_game is None:
            return
        if not self.current_game.state_machine.is_playing():
            return
        question = self.current_game.current_question()
        if question is None:
            return

        result = self.game_component.submit_answer(answer_index, self.current_game)
        self.feedback_label.config(
            text=build_feedback(result["correct"], question),
            fg=GREEN if result["correct"] else RED,
        )
        for btn in self.answer_buttons:
            btn.config(state=tk.DISABLED)

        if result["finished"]:
            self.root.after(1000, self._show_ending)
        else:
            self.root.after(1000, self._render_question)

    def _pause_game(self) -> None:
        if self.current_game is None:
            return
        try:
            self.game_component.pause(self.current_game)
        except InvalidTransitionError:
            return
        self.feedback_label.config(
            text="Paused — take a breather, Space Cadet.", fg=GOLD
        )
        for btn in self.answer_buttons:
            btn.config(state=tk.DISABLED)

    def _resume_game(self) -> None:
        if self.current_game is None:
            return
        try:
            self.game_component.resume(self.current_game)
        except InvalidTransitionError:
            return
        self.feedback_label.config(text="Resumed. Good luck!", fg=GREEN)
        self._render_question()

    def _end_game(self) -> None:
        if self.current_game is None:
            return
        if not self.current_game.is_finished():
            self.game_component.end_game(self.current_game)
        self._show_ending()

    # ------------------------------------------------------------ ending scene
    def _show_ending(self) -> None:
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="both", expand=True, padx=60, pady=40)

        summary = (
            self.game_component.summary(self.current_game)
            if self.current_game is not None
            else {"score": 0, "accuracy": 0.0, "correct_answers": 0, "total_questions": 0}
        )
        accuracy = summary["accuracy"]

        self._label(frame, "🎉 Mission Complete!", font=FONT_TITLE, fg=GOLD, pady=12).pack()
        self._label(
            frame, f"Final Score: {summary['score']}", font=FONT_HEADING, fg=FG, pady=8
        ).pack()
        self._label(
            frame,
            (
                f"Accuracy: {accuracy * 100:.1f}%  "
                f"({summary['correct_answers']} / {summary['total_questions']} correct)"
            ),
            font=FONT_BODY,
            fg=MUTED,
        ).pack(pady=4)
        self._label(
            frame, ending_feedback(accuracy), font=("Helvetica", 15, "bold"), fg=GREEN, pady=16
        ).pack()

        buttons = tk.Frame(frame, bg=BG)
        buttons.pack(pady=22)
        self._button(buttons, "↻  Play Again", self._play_again).grid(row=0, column=0, padx=8)
        self._button(buttons, "🏠  Main Menu", self._show_main_menu, bg="#3a4f9e").grid(
            row=0, column=1, padx=8
        )

    def _play_again(self) -> None:
        if self.current_user is None:
            self.current_user = self.user_component.get_or_create("Player")
        questions = self.question_component.list_questions()
        if not questions:
            self._show_main_menu()
            return
        self.current_game = self.game_component.start_game(self.current_user, questions)
        self._show_gameplay()

    # ------------------------------------------------------------ history
    def _show_history(self) -> None:
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="both", expand=True, padx=60, pady=30)

        self._label(frame, "Score History", font=FONT_TITLE, fg=GOLD, pady=12).pack()

        if self.current_user is None:
            self._label(
                frame,
                "Play a game first (or log in) to see your score history.",
                fg=MUTED,
            ).pack(pady=20)
        else:
            games = self.game_component.history(self.current_user.id)
            if not games:
                self._label(frame, "No completed games yet.", fg=MUTED).pack(pady=20)
            else:
                listbox = tk.Listbox(
                    frame,
                    bg=PANEL,
                    fg=FG,
                    selectbackground=ACCENT,
                    font=FONT_BODY,
                    height=12,
                    width=70,
                    relief="flat",
                )
                listbox.pack(pady=10)
                for game in games:
                    listbox.insert(
                        "end",
                        (
                            f"Score {game.view_score():>3}   |   "
                            f"{game.accuracy() * 100:5.1f}%   |   "
                            f"{game.correct_answers}/{game.total_questions()} correct   |   "
                            f"{game.created_at[:16].replace('T', ' ')}"
                        ),
                    )

        self._button(frame, "🏠  Main Menu", self._show_main_menu, bg="#3a4f9e").pack(pady=16)

    # ------------------------------------------------------------ help
    def _show_help(self) -> None:
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="both", expand=True, padx=60, pady=30)

        self._label(frame, "Help", font=FONT_TITLE, fg=GOLD, pady=12).pack()
        help_text = (
            "1. From the Main Menu, choose Play Game.\n"
            "2. Read each fraction question and pick the best answer.\n"
            "3. Each correct answer earns 10 points.\n"
            "4. Use Pause to take a break and Resume to continue.\n"
            "5. At the end you'll see your score and accuracy.\n"
            "6. The Admin menu lets authorized users add, edit, and delete questions."
        )
        self._label(
            frame, help_text, font=("Helvetica", 14), fg=FG, justify="left", pady=10
        ).pack()
        self._button(frame, "🏠  Main Menu", self._show_main_menu, bg="#3a4f9e").pack(pady=16)

    # ------------------------------------------------------------ admin panel
    def _show_admin(self) -> None:
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="both", expand=True, padx=60, pady=30)

        self._label(frame, "Admin: Manage Questions", font=FONT_TITLE, fg=GOLD, pady=12).pack()
        self._label(
            frame,
            "Log in with administrator credentials (default: admin / admin123).",
            fg=MUTED,
            font=FONT_SMALL,
        ).pack(pady=(0, 12))

        form = tk.Frame(frame, bg=BG)
        form.pack(pady=8)
        tk.Label(form, text="Admin username", bg=BG, fg=FG, font=FONT_SMALL).grid(
            row=0, column=0, sticky="e", padx=8, pady=4
        )
        self.admin_username_entry = self._entry(form)
        self.admin_username_entry.grid(row=0, column=1, pady=4)
        tk.Label(form, text="Admin password", bg=BG, fg=FG, font=FONT_SMALL).grid(
            row=1, column=0, sticky="e", padx=8, pady=4
        )
        self.admin_password_entry = self._entry(form, show="*")
        self.admin_password_entry.grid(row=1, column=1, pady=4)

        self.admin_status = self._label(frame, "", fg=RED, font=FONT_SMALL)
        self.admin_status.pack(pady=4)

        buttons = tk.Frame(frame, bg=BG)
        buttons.pack(pady=10)
        self._button(buttons, "🔐  Admin Login", self._admin_login, width=16).grid(
            row=0, column=0, padx=6
        )
        self._button(buttons, "🏠  Main Menu", self._show_main_menu, bg="#3a4f9e", width=16).grid(
            row=0, column=1, padx=6
        )

    def _admin_login(self) -> None:
        username = self.admin_username_entry.get().strip()
        password = self.admin_password_entry.get()
        try:
            self.current_user = self.admin_component.authenticate(username, password)
            self._show_admin_panel()
        except AuthenticationError as exc:
            self.admin_status.config(text=str(exc), fg=RED)
            messagebox.showerror("Admin login failed", str(exc))

    def _show_admin_panel(self) -> None:
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="both", expand=True, padx=40, pady=24)

        self._label(
            frame, "Question Management", font=FONT_HEADING, fg=GOLD, pady=8
        ).pack(anchor="w")

        body = tk.Frame(frame, bg=BG)
        body.pack(fill="both", expand=True, pady=8)

        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.admin_listbox = tk.Listbox(
            left,
            bg=PANEL,
            fg=FG,
            selectbackground=ACCENT,
            font=FONT_BODY,
            height=18,
            width=46,
            relief="flat",
        )
        self.admin_listbox.pack(fill="both", expand=True)
        self.admin_listbox.bind("<<ListboxSelect>>", lambda _e: self._admin_fill_form())

        right = tk.Frame(body, bg=BG)
        right.pack(side="right", fill="both", expand=True, padx=(12, 0))

        tk.Label(right, text="Prompt", bg=BG, fg=FG, font=FONT_SMALL).pack(anchor="w")
        self.admin_prompt_entry = self._entry(right, width=42)
        self.admin_prompt_entry.pack(fill="x", pady=4)

        tk.Label(
            right, text="Options (comma-separated)", bg=BG, fg=FG, font=FONT_SMALL
        ).pack(anchor="w", pady=(6, 0))
        self.admin_options_entry = self._entry(right, width=42)
        self.admin_options_entry.pack(fill="x", pady=4)

        tk.Label(
            right, text="Correct answer index (0-based)", bg=BG, fg=FG, font=FONT_SMALL
        ).pack(anchor="w", pady=(6, 0))
        self.admin_correct_entry = self._entry(right, width=42)
        self.admin_correct_entry.pack(fill="x", pady=4)

        admin_buttons = tk.Frame(right, bg=BG)
        admin_buttons.pack(pady=14)
        self._button(admin_buttons, "➕  Add", self._admin_add, width=10, bg="#2b7a78").grid(
            row=0, column=0, padx=4
        )
        self._button(admin_buttons, "💾  Update", self._admin_update, width=10).grid(
            row=0, column=1, padx=4
        )
        self._button(admin_buttons, "🗑  Delete", self._admin_delete, width=10, bg="#b23a3a").grid(
            row=0, column=2, padx=4
        )

        self._button(
            frame, "🏠  Main Menu", self._show_main_menu, bg="#3a4f9e", width=16
        ).pack(pady=10)

        self._refresh_admin_list()

    def _refresh_admin_list(self) -> None:
        self.admin_listbox.delete(0, "end")
        self._admin_question_ids = []
        for question in self.question_component.list_questions():
            self.admin_listbox.insert("end", question.get_prompt())
            self._admin_question_ids.append(question.id)

    def _selected_question_id(self) -> Optional[str]:
        selection = self.admin_listbox.curselection()
        if not selection:
            return None
        return self._admin_question_ids[selection[0]]

    def _admin_fill_form(self) -> None:
        question_id = self._selected_question_id()
        if question_id is None:
            return
        question = self.question_component.get_question(question_id)
        if question is None:
            return
        self.admin_prompt_entry.delete(0, "end")
        self.admin_prompt_entry.insert(0, question.get_prompt())
        self.admin_options_entry.delete(0, "end")
        self.admin_options_entry.insert(0, ", ".join(question.get_options()))
        self.admin_correct_entry.delete(0, "end")
        self.admin_correct_entry.insert(0, str(question.correct_index))

    def _admin_form_values(self):
        prompt = self.admin_prompt_entry.get().strip()
        options = parse_options(self.admin_options_entry.get())
        try:
            correct_index = int(self.admin_correct_entry.get().strip())
        except ValueError:
            raise ValueError("Correct answer index must be an integer")
        if not prompt:
            raise ValueError("Prompt cannot be empty")
        if len(options) < 2:
            raise ValueError("Provide at least two comma-separated options")
        if correct_index < 0 or correct_index >= len(options):
            raise ValueError("Correct answer index is out of range")
        return prompt, options, correct_index

    def _admin_add(self) -> None:
        try:
            prompt, options, correct_index = self._admin_form_values()
            self.admin_component.add_question(prompt, options, correct_index)
            self._refresh_admin_list()
            self.admin_status.config(text="Question added.", fg=GREEN)
        except ValueError as exc:
            messagebox.showerror("Invalid question", str(exc))

    def _admin_update(self) -> None:
        question_id = self._selected_question_id()
        if question_id is None:
            messagebox.showwarning("No selection", "Select a question to update.")
            return
        try:
            prompt, options, correct_index = self._admin_form_values()
            self.admin_component.update_question(question_id, prompt, options, correct_index)
            self._refresh_admin_list()
            self.admin_status.config(text="Question updated.", fg=GREEN)
        except (ValueError, KeyError) as exc:
            messagebox.showerror("Invalid question", str(exc))

    def _admin_delete(self) -> None:
        question_id = self._selected_question_id()
        if question_id is None:
            messagebox.showwarning("No selection", "Select a question to delete.")
            return
        self.admin_component.delete_question(question_id)
        self._refresh_admin_list()
        self.admin_status.config(text="Question deleted.", fg=GREEN)
