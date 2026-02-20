"""
跑得快游戏可视化界面 - 增强版 v2
修复：桌面显示和测试模式
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from tkinter import messagebox
import random

from src.env.game import PaoDeKuaiGame
from src.env.card import Card, Rank, Suit


class PaoDeKuaiGUI:
    """跑得快图形界面"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("跑得快 - 增强版")
        self.root.geometry("1200x800")
        self.root.configure(bg="#2d5a27")

        self.game = PaoDeKuaiGame()
        self.current_player = 0
        self.selected_cards = []
        self.test_mode = False
        self.test_player = 0

        # 历史出牌
        self.play_history = {0: [], 1: [], 2: []}

        self.setup_ui()
        self.start_new_game()

    def setup_ui(self):
        """设置UI"""
        # 顶部得分栏
        self.info_frame = tk.Frame(self.root, bg="#1a3d18", height=60)
        self.info_frame.pack(fill=tk.X, padx=10, pady=5)

        self.score_frame = tk.Frame(self.info_frame, bg="#1a3d18")
        self.score_frame.pack(fill=tk.X, pady=5)

        self.score_labels = []
        for i in range(3):
            label = tk.Label(
                self.score_frame,
                text=f"玩家{i}: 0分",
                bg="#1a3d18",
                fg="white",
                font=("Arial", 12, "bold"),
                width=15
            )
            label.pack(side=tk.LEFT, padx=20)
            self.score_labels.append(label)

        self.info_label = tk.Label(
            self.info_frame, text="",
            bg="#1a3d18", fg="#FFD700", font=("Arial", 11)
        )
        self.info_label.pack(pady=3)

        # 测试模式
        self.test_frame = tk.Frame(self.root, bg="#2d5a27")
        self.test_frame.pack(fill=tk.X, padx=10)

        self.test_mode_var = tk.BooleanVar(value=False)
        self.test_check = tk.Checkbutton(
            self.test_frame,
            text="测试模式",
            variable=self.test_mode_var,
            command=self.toggle_test_mode,
            bg="#2d5a27",
            fg="white",
            font=("Arial", 10),
            selectcolor="#2d5a27"
        )
        self.test_check.pack(side=tk.LEFT)

        # 中间主区域
        self.main_frame = tk.Frame(self.root, bg="#2d5a27")
        self.main_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=5)

        # 左侧 - 历史记录
        self.left_frame = tk.Frame(self.main_frame, bg="#2d5a27")
        self.left_frame.pack(side=tk.LEFT, padx=5)

        for pid in [2, 1]:
            lbl = tk.Label(
                self.left_frame,
                text=f"玩家{pid}:",
                bg="#2d5a27",
                fg="white",
                font=("Arial", 10)
            )
            lbl.pack()
            txt = tk.Text(
                self.left_frame,
                width=20,
                height=8,
                bg="#1a3d18",
                fg="white",
                font=("Courier", 9)
            )
            txt.pack(pady=(0, 10))
            if pid == 2:
                self.history_2 = txt
            else:
                self.history_1 = txt

        # 中间 - 桌面
        self.center_frame = tk.Frame(self.main_frame, bg="#2d5a27")
        self.center_frame.pack(side=tk.LEFT, expand=True, padx=10)

        # 桌面显示
        self.table_frame = tk.Frame(self.center_frame, bg="#1a3d18", bd=3, relief=tk.RAISED)
        self.table_frame.pack(pady=10)

        tk.Label(
            self.table_frame,
            text="桌面",
            bg="#1a3d18",
            fg="#FFD700",
            font=("Arial", 14, "bold")
        ).pack(pady=5)

        self.table_label = tk.Label(
            self.table_frame,
            text="",
            bg="#1a3d18",
            fg="white",
            font=("Arial", 18),
            width=40,
            height=3
        )
        self.table_label.pack(pady=10, padx=20)

        # 当前出牌者
        self.current_label = tk.Label(
            self.center_frame,
            text="",
            bg="#2d5a27",
            fg="#FF6B6B",
            font=("Arial", 16, "bold")
        )
        self.current_label.pack(pady=5)

        # 右侧 - 玩家0历史
        self.right_frame = tk.Frame(self.main_frame, bg="#2d5a27")
        self.right_frame.pack(side=tk.RIGHT, padx=5)

        tk.Label(
            self.right_frame,
            text="玩家0(你):",
            bg="#2d5a27",
            fg="#FFD700",
            font=("Arial", 10)
        ).pack()
        self.history_0 = tk.Text(
            self.right_frame,
            width=20,
            height=18,
            bg="#1a3d18",
            fg="#90EE90",
            font=("Courier", 9)
        )
        self.history_0.pack()

        # 底部 - 手牌
        self.bottom_frame = tk.Frame(self.root, bg="#1a3d18", height=180)
        self.bottom_frame.pack(fill=tk.X, padx=10, pady=5)

        self.hand_title = tk.Label(
            self.bottom_frame,
            text="你的手牌:",
            bg="#1a3d18",
            fg="white",
            font=("Arial", 14, "bold")
        )
        self.hand_title.pack(pady=10)

        self.cards_frame = tk.Frame(self.bottom_frame, bg="#1a3d18")
        self.cards_frame.pack()

        # 控制按钮
        self.btn_frame = tk.Frame(self.root, bg="#2d5a27")
        self.btn_frame.pack(pady=10)

        self.play_btn = tk.Button(
            self.btn_frame, text="出牌", command=self.play_cards,
            bg="#4CAF50", fg="white", font=("Arial", 12, "bold"),
            width=10, height=2
        )
        self.play_btn.pack(side=tk.LEFT, padx=5)

        self.pass_btn = tk.Button(
            self.btn_frame, text="跳过", command=self.pass_turn,
            bg="#f44336", fg="white", font=("Arial", 12, "bold"),
            width=10, height=2
        )
        self.pass_btn.pack(side=tk.LEFT, padx=5)

        self.new_game_btn = tk.Button(
            self.btn_frame, text="新游戏", command=self.start_new_game,
            bg="#2196F3", fg="white", font=("Arial", 12, "bold"),
            width=10, height=2
        )
        self.new_game_btn.pack(side=tk.LEFT, padx=5)

        # 测试模式选择
        self.test_select_frame = tk.Frame(self.root, bg="#2d5a27")
        self.test_select_frame.pack(pady=5)

        tk.Label(
            self.test_select_frame,
            text="控制:",
            bg="#2d5a27",
            fg="white",
            font=("Arial", 10)
        ).pack(side=tk.LEFT)

        self.player_btns = []
        for i in range(3):
            btn = tk.Button(
                self.test_select_frame,
                text=f"玩家{i}",
                font=("Arial", 10),
                bg="#4CAF50" if i == 0 else "#888888",
                fg="white",
                command=lambda p=i: self.select_player(p)
            )
            btn.pack(side=tk.LEFT, padx=3)
            self.player_btns.append(btn)

    def toggle_test_mode(self):
        """切换测试模式"""
        self.test_mode = self.test_mode_var.get()
        if self.test_mode:
            self.test_player = 0
            messagebox.showinfo("测试模式", "测试模式已开启！\n选择下方按钮控制任意玩家")
        else:
            self.test_player = 0
        self.update_player_buttons()
        self.update_display()

    def select_player(self, player_id):
        """选择控制玩家"""
        if not self.test_mode:
            messagebox.showwarning("提示", "请先开启测试模式")
            return
        self.test_player = player_id
        self.selected_cards = []
        self.update_player_buttons()
        self.update_display()

    def update_player_buttons(self):
        """更新玩家按钮颜色"""
        for i, btn in enumerate(self.player_btns):
            if self.test_mode and i == self.test_player:
                btn.config(bg="#FF6B6B")
            else:
                btn.config(bg="#888888" if self.test_mode else "#4CAF50")

    def start_new_game(self):
        """开始新游戏"""
        self.game = PaoDeKuaiGame()
        hands, first_player = self.game.reset()
        self.current_player = first_player
        self.selected_cards = []
        self.play_history = {0: [], 1: [], 2: []}
        self.test_player = 0

        self.update_display()
        self.game_loop()

    def get_card_display(self, cards):
        """获取牌的显示"""
        if not cards:
            return "(无)"

        from collections import Counter
        counter = Counter(c.rank for c in cards)
        parts = []
        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'T',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        suit_symbol = {0:'♠',1:'♥',2:'♣',3:'♦'}

        for rank in sorted(counter.keys(), reverse=True):
            count = counter[rank]
            symbol = suit_symbol[cards[0].suit.value] if cards else '♠'
            parts.append(f"{symbol}{rank_str[rank]}{'x' + str(count) if count > 1 else ''}")
        return " ".join(parts)

    def get_card_display_cards(self, cards):
        """显示牌组（带花色）"""
        if not cards:
            return "(无)"

        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'T',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        suit_symbol = {0:'♠',1:'♥',2:'♣',3:'♦'}
        suit_color = {0:'white',1:'red',2:'white',3:'red'}

        # 排序
        sorted_cards = sorted(cards, key=lambda c: (c.rank, c.suit.value), reverse=True)

        parts = []
        for card in sorted_cards:
            color = suit_color[card.suit.value]
            parts.append(f"{suit_symbol[card.suit.value]}{rank_str[card.rank]}")
        return " ".join(parts)

    def update_display(self):
        """更新显示"""
        self.update_scores()

        # 确定当前控制玩家
        controlled = self.test_player if self.test_mode else 0

        # 更新手牌标题
        if self.test_mode:
            self.hand_title.config(text=f"玩家{self.test_player}的手牌:")
        else:
            self.hand_title.config(text="你的手牌:")

        # 桌面显示 - 使用 last_play
        if self.game.last_play:
            cards = self.game.last_play.cards
            table_text = self.get_card_display_cards(cards)
        else:
            table_text = "(开始游戏)"
        self.table_label.config(text=table_text)

        # 当前出牌者
        self.current_label.config(text=f"当前: 玩家{self.current_player}")

        # 信息栏
        mode = " [测试模式]" if self.test_mode else ""
        self.info_label.config(text=f"当前出牌: 玩家{self.current_player}{mode}")

        # 更新历史
        self.update_history()

        # 更新手牌
        self.update_hand_buttons()

    def update_scores(self):
        """更新得分"""
        if not self.game.game_done:
            expected = self.calculate_expected_scores()
            for i in range(3):
                self.score_labels[i].config(text=f"玩家{i}: {expected[i]}分")
        else:
            for i in range(3):
                self.score_labels[i].config(text=f"玩家{i}: {self.game.scores[i]}分")

    def calculate_expected_scores(self):
        """计算预期得分"""
        winner_id = None
        for i, p in enumerate(self.game.players):
            if p.is_done:
                winner_id = i
                break

        if winner_id is None:
            return [0, 0, 0]

        expected = [0, 0, 0]
        for i, p in enumerate(self.game.players):
            if i == winner_id:
                continue
            remaining = len(p.hand)
            if remaining > 0:
                penalty = (remaining + 1) // 2
                expected[winner_id] += penalty
                expected[i] -= penalty
            if not p.has_played:
                expected[winner_id] += 15
                expected[i] -= 15
        return expected

    def update_history(self):
        """更新历史记录"""
        for pid in range(3):
            txt = [self.history_0, self.history_1, self.history_2][pid]
            txt.config(state=tk.NORMAL)
            txt.delete(1.0, tk.END)

            history = self.play_history[pid]
            if not history:
                txt.insert(tk.END, "(未出牌)\n")
            else:
                for idx, (cards, is_pass) in enumerate(history):
                    if is_pass:
                        txt.insert(tk.END, f"{idx+1}. 跳过\n")
                    else:
                        txt.insert(tk.END, f"{idx+1}. {self.get_card_display(cards)}\n")
            txt.config(state=tk.DISABLED)

    def update_hand_buttons(self):
        """更新手牌按钮"""
        for w in self.cards_frame.winfo_children():
            w.destroy()

        # 显示当前控制玩家的手牌
        display_pid = self.test_player if self.test_mode else 0
        player = self.game.players[display_pid]
        hand = player.hand

        if not hand:
            tk.Label(self.cards_frame, text="(已出完)", bg="#1a3d18", fg="gray", font=("Arial", 14)).pack()
            return

        from collections import Counter
        counter = Counter(c.rank for c in hand)
        sorted_ranks = sorted(counter.keys(), reverse=True)

        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'T',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        suit_symbol = {0:'♠',1:'♥',2:'♣',3:'♦'}
        suit_color = {0:'black',1:'red',2:'black',3:'red'}

        for rank in sorted_ranks:
            cards_of_rank = [c for c in hand if c.rank == rank]
            for card in cards_of_rank:
                is_selected = card in self.selected_cards

                fg = suit_color[card.suit.value]
                bg = "#4CAF50" if is_selected else "white"

                btn = tk.Button(
                    self.cards_frame,
                    text=f"{suit_symbol[card.suit.value]}{rank_str[rank]}",
                    font=("Arial", 14, "bold"),
                    fg=fg, bg=bg,
                    width=3, height=1,
                    bd=2,
                    relief=tk.RAISED if is_selected else tk.FLAT,
                    command=lambda c=card: self.select_card(c)
                )
                if is_selected:
                    btn.pack(side=tk.LEFT, padx=1, pady=(0, 15))
                else:
                    btn.pack(side=tk.LEFT, padx=1)

    def select_card(self, card):
        """选牌"""
        if card in self.selected_cards:
            self.selected_cards.remove(card)
        else:
            self.selected_cards.append(card)
        self.update_hand_buttons()

    def play_cards(self):
        """出牌"""
        controlled = self.test_player if self.test_mode else 0

        if not self.selected_cards:
            messagebox.showwarning("提示", "请选择要出的牌")
            return

        player = self.game.players[controlled]
        is_last = len(player.hand) == len(self.selected_cards)
        valid_actions = self.game.get_valid_actions(controlled, is_last)

        selected_ranks = frozenset(c.rank for c in self.selected_cards)

        valid = False
        valid_play = None
        for action in valid_actions:
            action_ranks = frozenset(c.rank for c in action)
            if action_ranks == selected_ranks and len(action) == len(self.selected_cards):
                valid = True
                valid_play = action
                break

        if not valid:
            messagebox.showwarning("提示", "非法出牌!")
            self.selected_cards = []
            self.update_hand_buttons()
            return

        # 记录
        self.play_history[controlled].append((list(self.selected_cards), False))

        # 出牌
        success, _ = self.game.play_cards(controlled, valid_play)
        if success:
            self.selected_cards = []
            self.after_play()

    def pass_turn(self):
        """跳过"""
        controlled = self.test_player if self.test_mode else 0

        player = self.game.players[controlled]
        is_last = len(player.hand) == 0
        valid_actions = self.game.get_valid_actions(controlled, is_last)

        if valid_actions:
            messagebox.showwarning("提示", "有合法出牌不能跳过!")
            return

        self.play_history[controlled].append(([], True))
        self.game.next_player()
        self.after_play()

    def after_play(self):
        """出牌后处理"""
        self.update_display()

        if self.game.game_done:
            self.show_result()
            return

        self.game.next_player()
        self.current_player = self.game.current_player

        self.update_display()
        self.game_loop()

    def game_loop(self):
        """游戏循环"""
        if self.game.game_done:
            self.show_result()
            return

        # 测试模式下不自动出牌
        if self.test_mode:
            self.play_btn.config(state=tk.NORMAL)
            return

        # 电脑自动出牌
        if self.current_player != 0:
            self.root.after(500, self.ai_play)
        else:
            self.play_btn.config(state=tk.NORMAL)

    def ai_play(self):
        """电脑出牌"""
        player = self.game.players[self.current_player]
        is_last = len(player.hand) == 0
        valid_actions = self.game.get_valid_actions(self.current_player, is_last)

        if not valid_actions:
            self.play_history[self.current_player].append(([], True))
            self.game.next_player()
            self.current_player = self.game.current_player
            self.update_display()
            self.game_loop()
            return

        action = random.choice(valid_actions)
        self.game.play_cards(self.current_player, action)
        self.play_history[self.current_player].append((list(action), False))

        self.after_play()

    def show_result(self):
        """显示结果"""
        result = self.game.get_game_result()
        if not result:
            return

        winner = result["winner"]
        scores = result["scores"]
        remaining = result["remaining_cards"]

        msg = f"赢家: 玩家 {winner}!\n\n得分:\n"
        for i in range(3):
            msg += f"  玩家 {i}: {scores[i]} 分\n"
        msg += "\n剩余牌:\n"
        for i in range(3):
            msg += f"  玩家 {i}: {remaining[i]} 张\n"

        messagebox.showinfo("游戏结束", msg)

    def run(self):
        """运行"""
        self.root.mainloop()


if __name__ == "__main__":
    app = PaoDeKuaiGUI()
    app.run()
