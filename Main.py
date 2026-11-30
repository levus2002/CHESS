
import pygame as pg

from Model.Dataclasses import Action
from Model.GameModel import GameModel

from Persistence.Board import Board
from Persistence.Player import Player
from RL.AgentStorage import AgentStorage
from RL.DQNActionProvider import DQNActionProvider
from ui.boardpanel import BoardPanel
from ui.playerpanel import PlayerPanel
from ui.menubar import MenuBar
from ui.statusbar import StatusBar
from Controllers.ActionProvider import ActionProvider
from Controllers.RandomPlayer import RandomPlayer
import random
from tkinter import Tk, filedialog, messagebox
import pickle

class App:
    FPS = 60
    AUTO_MOVE_DELAY = 500
    MIN_WIDTH = 800
    MIN_HEIGHT = 800

    def __init__(self,):
        pg.init()
        self.board = Board()

        self.players: dict[int, Player] = {
            1: Player(1, "manual", "red", start_time_sec=900),
            2: Player(2, "manual", "blue", start_time_sec=900),
            3: Player(3, "manual", "green", start_time_sec=900),
            4: Player(4, "manual", "purple", start_time_sec=900),
        }
        self.game = GameModel(self.board, self.players)
        self.game.new_game()

        self.screen = pg.display.set_mode((1400, 900), pg.RESIZABLE)
        pg.display.set_caption("Four Player Chess")

        self.clock = pg.time.Clock()
        self.running = True
        self.game_over_shown = False
        
        # Autoplay
        self.action_providers: dict[int, ActionProvider] = {
            player_id: RandomPlayer()
            for player_id in self.players
        }
        self.auto_move_delay = self.AUTO_MOVE_DELAY
        self.next_auto_move = 0

        self._create_ui()



    # --------------------------------------------------
    # main loop
    # --------------------------------------------------

    def run(self):
        while self.running:
            dt = dt = self.clock.tick(self.FPS)
            self.handle_events()
            self.update(dt)
            self.render()
            
            if self.game.isgameover and not self.game_over_shown:
                self._show_game_over()

        pg.quit()
    
    def _update_clock(self, dt: int):
        if self.game.isgameover:
            return

        player = self.game.CurrentPlayer()

        player.time_ms = max(0, player.time_ms - dt)

        if player.time_ms == 0:
            player.IsDefeated = True
            self.status_bar.message = (
                f"PLAYER {self.game.current_player} is Defeated"
            )

            self.game._advance_turn()
            self._clear_board_selection()

    def handle_events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.running = False
                return

            if event.type == pg.VIDEORESIZE:
                width = max(event.w, self.MIN_WIDTH)
                height = max(event.h, self.MIN_HEIGHT)

                if width != event.w or height != event.h:
                    self.screen = pg.display.set_mode(
                        (width, height), pg.RESIZABLE
                    )

                self._resize_ui()
                continue

            for element in self.ui_elements:
                element.handle_event(event)

    def update(self, dt: int):
        self._update_clock(dt)
        now = pg.time.get_ticks()


        self._update_autoplay(now)

        for element in self.ui_elements:
            element.update(dt)

    def render(self):
        self.screen.fill((35, 35, 35))

        for element in self.ui_elements:
            element.render(self.screen)

        pg.display.flip()

    # --------------------------------------------------
    # Autoplay
    # --------------------------------------------------

    def _update_autoplay(self, now: int):
        if self.game.isgameover:
            return

        if now < self.next_auto_move:
            return

        player = self.game.CurrentPlayer()

        if player.Control == "manual":
            return

        provider = self.action_providers.get(
            self.game.current_player
        )

        if provider is None:
            return

        action = provider.get_action(self.game)

        self.game.step(action)
        self._clear_board_selection()

        self.next_auto_move = now + self.auto_move_delay

    # --------------------------------------------------
    # Game management
    # --------------------------------------------------

    def new_game(self):

        self.game.new_game()
        self._clear_board_selection()
        self.game_over_shown = False

        self.next_auto_move = (
            pg.time.get_ticks() + self.auto_move_delay
        )

        self.status_bar.message = ""

    def _clear_board_selection(self):
        self.board_panel._clear_selection()
        
        
    def _show_game_over(self):
        self.game_over_shown = True

        def player_label(player_id: int) -> str:
            player = self.game.players[player_id]
            if player.Color is None:
                return f"Player {player_id}"
            return f"Player {player_id} ({player.Color.capitalize()})"

        survivors = [
            player_label(player_id)
            for player_id, player in self.game.players.items()
            if not player.IsDefeated
        ]

        defeated = [
            player_label(player_id)
            for player_id, player in self.game.players.items()
            if player.IsDefeated
        ]

        if self.game.winner_id is not None:
            winner = player_label(self.game.winner_id)
            message = f"{winner} wins!"
            self.status_bar.message = message
        else:
            message = "Draw!\n\nRemaining players:\n"
            message += "\n".join(survivors)
            self.status_bar.message = "Draw"

        if defeated:
            message += "\n\nDefeated players:\n"
            message += "\n".join(defeated)

        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        
        try:
            messagebox.showinfo(
                title="Game Over",
                message=message,
                parent=root,
            )
        finally:
            root.destroy()
            pg.event.clear([
                pg.MOUSEBUTTONDOWN,
                pg.MOUSEBUTTONUP,
                pg.MOUSEMOTION,
                pg.MOUSEWHEEL,
            ])

    # --------------------------------------------------
    # Player controls
    # --------------------------------------------------

    def change_control(self, player_id: int):

        player = self.game.get_player(player_id)

        if player.Control == "manual":
            player.Control = "agent" if player.agent is not None else "random"
        else:
            player.Control = "manual"

        self.next_auto_move = (
            pg.time.get_ticks() + self.auto_move_delay
        )


    def load_agent(self, player_id: int):

        player = self.game.get_player(player_id)

        # Unload an existing agent.
        if player.agent is not None:
            player.agent = None
            player.agent_path = None
            player.Control = "manual"
            self.action_providers[player_id] = RandomPlayer()
            return

        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        
        try:
            path = filedialog.askopenfilename(
                parent=root,
                title=f"Load agent for Player {player_id}",
                filetypes=[("PyTorch models", "*.pt"), ("All files", "*.*")]
            )
        finally:
            root.destroy()
            pg.event.clear([
                pg.MOUSEBUTTONDOWN,
                pg.MOUSEBUTTONUP,
                pg.MOUSEMOTION,
                pg.MOUSEWHEEL,
            ])

        if not path:
            return

        try:
            agent = AgentStorage.load(path)
        except (OSError, RuntimeError, ValueError,
        EOFError, pickle.UnpicklingError) as error:
            self.status_bar.message = "Agent loading failed: Invalid model file."
            print(f"Agent loading failed: {error}")
            return

        player.agent = agent
        player.agent_path = path
        player.Control = "agent"

        self.action_providers[player_id] = DQNActionProvider(
            agent,
            epsilon=0.0,
        )

        self.next_auto_move = (
            pg.time.get_ticks() + self.auto_move_delay
        )
        self.status_bar.message = f"Player {player_id}: agent loaded"

    # --------------------------------------------------
    # UI
    # --------------------------------------------------

    def _create_ui(self):
        width, height = self.screen.get_size()

        menu_height = 52
        status_height = 40
        panel_width = 280

        self.menu_bar = MenuBar(
            pg.Rect(0, 0, width, menu_height),
            buttons=["New Game"],
            callbacks={
                "New Game": self.new_game,
            },
        )

        self.player_panel = PlayerPanel(
            rect=pg.Rect(
                0,
                menu_height,
                panel_width,
                height - menu_height - status_height,
            ),
            players=self.game.players,
            get_current_player=lambda: self.game.current_player,
            on_control_change=self.change_control,
            on_load_agent=self.load_agent,
        )

        self.board_panel = BoardPanel(
            rect=pg.Rect(
                panel_width,
                menu_height,
                width - panel_width,
                height - menu_height - status_height,
            ),
            game_model=self.game,
        )

        self.status_bar = StatusBar(
            rect=pg.Rect(
                0,
                height - status_height,
                width,
                status_height,
            ),
            game_model=self.game,
        )

        self.ui_elements = [
            self.menu_bar,
            self.player_panel,
            self.board_panel,
            self.status_bar,
        ]

    def _resize_ui(self):
        width, height = self.screen.get_size()

        menu_height = 52
        status_height = 40
        panel_width = 280

        self.menu_bar.rect = pg.Rect(
            0, 0, width, menu_height
        )

        self.player_panel.rect = pg.Rect(
            0,
            menu_height,
            panel_width,
            height - menu_height - status_height,
        )

        self.board_panel.rect = pg.Rect(
            panel_width,
            menu_height,
            width - panel_width,
            height - menu_height - status_height,
        )

        self.status_bar.rect = pg.Rect(
            0,
            height - status_height,
            width,
            status_height,
        )










def main():
    App().run()


if __name__ == "__main__":
    main()