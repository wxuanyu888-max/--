"""
跑得快游戏可视化界面 - 全新设计版
特点：
1. 模块化设计，代码结构清晰
2. 统一的样式管理
3. 更好的视觉效果和动画
4. 响应式布局
5. 键盘快捷键支持
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from tkinter import messagebox
import random
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

from src.env.game import PaoDeKuaiGame
from src.env.card import Card, Rank, Suit


# ============ 样式配置 ============
class Style:
    """统一样式管理"""
    
    # 主题色
    PRIMARY = "#2d5a27"      # 主背景 - 深绿色
    SECONDARY = "#1a3d18"    # 次背景 - 更深绿色
    ACCENT = "#4CAF50"       # 强调色 - 绿色
    WARNING = "#f44336"      # 警告色 - 红色
    INFO = "#2196F3"         # 信息色 - 蓝色
    GOLD = "#FFD700"         # 金色
    
    # 牌色
    CARD_BG = "#FFFFFF"       # 牌背景
    CARD_SELECTED = "#4CAF50" # 选中牌背景
    RED_SUIT = "#d32f2f"      # 红桃/方片
    BLACK_SUIT = "#212121"    # 黑桃/梅花
    
    # 文字色
    TEXT_PRIMARY = "#FFFFFF"
    TEXT_SECONDARY = "#B0B0B0"
    
    # 玩家标识色
    PLAYER_COLORS = {
        0: "#FFD700",  # 玩家0 - 金色
        1: "#87CEEB",  # 玩家1 - 天蓝色
        2: "#FF6B6B"   # 玩家2 - 红色
    }
    
    # 字体
    FONT_TITLE = ("Arial", 16, "bold")
    FONT_SUBTITLE = ("Arial", 12, "bold")
    FONT_NORMAL = ("Arial", 10)
    FONT_CARD = ("Arial", 14, "bold")
    FONT_MONO = ("Courier", 9)
    
    # 尺寸
    CARD_WIDTH = 40
    CARD_HEIGHT = 60
    WINDOW_WIDTH = 1200
    WINDOW_HEIGHT = 800


# ============ 数据模型 ============
@dataclass
class PlayerInfo:
    """玩家信息"""
    player_id: int
    name: str
    hand: List[Card] = None
    score: int = 0
    is_done: bool = False
    has_played: bool = False


# ============ UI组件 ============
class CardButton(tk.Canvas):
    """牌组件 - 带有视觉效果"""
    
    def __init__(self, parent, card: Card, width=None, height=None, 
                 is_selected=False, command=None, **kwargs):
        if width is None:
            width = Style.CARD_WIDTH
        if height is None:
            height = Style.CARD_HEIGHT
        super().__init__(parent, width=width, height=height, 
                        bg=Style.SECONDARY, highlightthickness=0, **kwargs)
        
        self.card = card
        self.is_selected = is_selected
        self.command = command
        
        # 绑定点击事件
        self.bind("<Button-1>", self._on_click)
        
        self.draw_card()
    
    def draw_card(self):
        """绘制牌"""
        self.delete("all")
        
        # 计算位置
        offset_y = -15 if self.is_selected else 0
        
        # 牌边框
        bg_color = Style.CARD_SELECTED if self.is_selected else Style.CARD_BG
        border_color = Style.GOLD if self.is_selected else "#CCCCCC"
        
        # 绘制牌面
        self.create_rounded_rect(2, 2 + offset_y, 
                                self.winfo_reqwidth() - 2, 
                                self.winfo_reqheight() - 2 + offset_y,
                                radius=5, fill=bg_color, outline=border_color, width=2)
        
        # 牌值和花色
        rank_str = self._get_rank_str()
        suit_symbol = self._get_suit_symbol()
        fg_color = Style.RED_SUIT if self.card.suit in [Suit.HEARTS, Suit.DIAMONDS] else Style.BLACK_SUIT
        
        # 绘制左上角
        self.create_text(8, 10 + offset_y, text=f"{rank_str}\n{suit_symbol}", 
                       font=("Arial", 8, "bold"), fill=fg_color, anchor="nw")
        
        # 绘制中间大符号
        self.create_text(self.winfo_reqwidth()/2, self.winfo_reqheight()/2 + offset_y,
                        text=suit_symbol, font=("Arial", 18), fill=fg_color, anchor="center")
    
    def _get_rank_str(self) -> str:
        rank_map = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'10',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        return rank_map.get(self.card.rank, str(self.card.rank))
    
    def _get_suit_symbol(self) -> str:
        suit_map = {Suit.SPADES: '♠', Suit.HEARTS: '♥', Suit.CLUBS: '♣', Suit.DIAMONDS: '♦'}
        return suit_map.get(self.card.suit, '?')
    
    def _create_rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        """创建圆角矩形"""
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def create_rounded_rect(self, x1, y1, x2, y2, radius=5, **kwargs):
        """创建圆角矩形"""
        self._create_rounded_rect(x1, y1, x2, y2, radius, **kwargs)
    
    def _on_click(self, event):
        if self.command:
            self.command()
    
    def set_selected(self, selected: bool):
        """设置选中状态"""
        self.is_selected = selected
        self.draw_card()


class PlayerPanel(tk.Frame):
    """玩家信息面板"""
    
    def __init__(self, parent, player_id: int, player_name: str, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.player_id = player_id
        self.player_name = player_name
        self.configure(bg=Style.SECONDARY, relief=tk.RAISED, bd=2)
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        # 玩家名称
        name_label = tk.Label(
            self,
            text=self.player_name,
            bg=Style.SECONDARY,
            fg=Style.PLAYER_COLORS[self.player_id],
            font=Style.FONT_SUBTITLE
        )
        name_label.pack(pady=(5, 0))
        
        # 得分
        self.score_label = tk.Label(
            self,
            text="0分",
            bg=Style.SECONDARY,
            fg=Style.TEXT_PRIMARY,
            font=Style.FONT_NORMAL
        )
        self.score_label.pack(pady=(0, 5))
        
        # 手牌数量
        self.cards_count_label = tk.Label(
            self,
            text="手牌: 0张",
            bg=Style.SECONDARY,
            fg=Style.TEXT_SECONDARY,
            font=Style.FONT_NORMAL
        )
        self.cards_count_label.pack(pady=(0, 5))
        
        # 状态标签
        self.status_label = tk.Label(
            self,
            text="",
            bg=Style.SECONDARY,
            fg=Style.GOLD,
            font=("Arial", 9, "bold")
        )
        self.status_label.pack(pady=(0, 5))
    
    def update_info(self, score: int, cards_count: int, is_done: bool, 
                   is_current: bool, has_played: bool):
        """更新玩家信息"""
        self.score_label.config(text=f"{score}分")
        self.cards_count_label.config(text=f"手牌: {cards_count}张")
        
        # 状态
        status_parts = []
        if is_current:
            status_parts.append("👤 当前")
        if is_done:
            status_parts.append("✅ 出完")
        if has_played and not is_done:
            status_parts.append("🎴 已出")
            
        self.status_label.config(text=" ".join(status_parts))


class HistoryPanel(tk.Frame):
    """出牌历史面板"""
    
    def __init__(self, parent, player_id: int, player_name: str, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.player_id = player_id
        self.configure(bg=Style.PRIMARY)
        
        self.setup_ui(player_name)
    
    def setup_ui(self, player_name: str):
        """设置UI"""
        # 标题
        title = tk.Label(
            self,
            text=f"{player_name} 出牌历史",
            bg=Style.PRIMARY,
            fg=Style.PLAYER_COLORS[self.player_id],
            font=Style.FONT_SUBTITLE
        )
        title.pack(pady=(5, 3))
        
        # 历史文本框
        self.history_text = tk.Text(
            self,
            width=28,
            height=10,
            bg=Style.SECONDARY,
            fg=Style.TEXT_PRIMARY,
            font=Style.FONT_MONO,
            state=tk.DISABLED,
            relief=tk.FLAT
        )
        self.history_text.pack(padx=5, pady=5, fill=tk.BOTH, expand=True)
        
        # 滚动条
        scrollbar = tk.Scrollbar(self.history_text)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.history_text.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.history_text.yview)
    
    def _format_cards_visual(self, cards: List[Card]) -> str:
        """格式化牌为直观形式，如 444+33"""
        if not cards:
            return "(无)"
        
        from collections import Counter
        counter = Counter(c.rank for c in cards)
        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'10',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        
        parts = []
        for rank in sorted(counter.keys(), reverse=True):
            count = counter[rank]
            rank_char = rank_str[rank]
            if count > 1:
                parts.append(rank_char * count)
            else:
                parts.append(rank_char)
        return "+".join(parts)
    
    def update_history(self, history: List[tuple]):
        """更新历史记录"""
        self.history_text.config(state=tk.NORMAL)
        self.history_text.delete(1.0, tk.END)
        
        if not history:
            self.history_text.insert(tk.END, "(尚未出牌)\n")
        else:
            for idx, (cards, is_pass) in enumerate(history):
                if is_pass:
                    self.history_text.insert(tk.END, f"  {idx+1}. ⏭️ 跳过\n")
                else:
                    card_text = self._format_cards_visual(cards)
                    self.history_text.insert(tk.END, f"  {idx+1}. {card_text}\n")
        
        self.history_text.see(tk.END)
        self.history_text.config(state=tk.DISABLED)
    
    def _format_cards(self, cards: List[Card]) -> str:
        if not cards:
            return "(无)"
        
        from collections import Counter
        counter = Counter(c.rank for c in cards)
        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'T',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        
        parts = []
        for rank in sorted(counter.keys(), reverse=True):
            parts.append(f"{rank_str[rank]}{counter[rank]}")
        return " ".join(parts)


class TablePanel(tk.Frame):
    """桌面区域"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.configure(bg=Style.SECONDARY, relief=tk.SUNKEN, bd=2)
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        # 标题
        title = tk.Label(
            self,
            text="🃏 桌面",
            bg=Style.SECONDARY,
            fg=Style.GOLD,
            font=Style.FONT_SUBTITLE
        )
        title.pack(pady=(5, 0))
        
        # 桌面牌显示
        self.table_label = tk.Label(
            self,
            text="(空)",
            bg=Style.SECONDARY,
            fg=Style.TEXT_PRIMARY,
            font=("Arial", 16),
            width=40,
            height=4,
            wraplength=350
        )
        self.table_label.pack(pady=10, padx=10)
        
        # 上家出牌
        self.last_play_frame = tk.Frame(self, bg=Style.SECONDARY)
        self.last_play_frame.pack(pady=(0, 10))
        
        tk.Label(
            self.last_play_frame,
            text="📜 上家出牌:",
            bg=Style.SECONDARY,
            fg=Style.TEXT_PRIMARY,
            font=Style.FONT_NORMAL
        ).pack()
        
        self.last_play_label = tk.Label(
            self.last_play_frame,
            text="(无)",
            bg=Style.SECONDARY,
            fg=Style.PLAYER_COLORS[1],
            font=("Arial", 12, "bold"),
            width=30
        )
        self.last_play_label.pack(pady=3)
    
    def update_table(self, table_cards: List[Card], last_play: Optional[List[Card]]):
        """更新桌面"""
        # 桌面牌
        if table_cards:
            table_text = self._format_cards(table_cards)
        else:
            table_text = "(空)"
        self.table_label.config(text=table_text)
        
        # 上家出牌
        if last_play:
            self.last_play_label.config(text=self._format_cards(last_play))
        else:
            self.last_play_label.config(text="(无)")
    
    def _format_cards(self, cards: List[Card]) -> str:
        if not cards:
            return "(无)"
        
        from collections import Counter
        counter = Counter(c.rank for c in cards)
        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'T',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        
        parts = []
        for rank in sorted(counter.keys(), reverse=True):
            parts.append(f"{rank_str[rank]}{counter[rank]}")
        return " ".join(parts)


class ControlPanel(tk.Frame):
    """控制面板"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.configure(bg=Style.PRIMARY)
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        # 出牌按钮
        self.play_btn = tk.Button(
            self,
            text="出牌 (Space)",
            command=None,
            bg=Style.ACCENT,
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2,
            relief=tk.RAISED,
            bd=3
        )
        self.play_btn.pack(side=tk.LEFT, padx=10)
        
        # 跳过按钮
        self.pass_btn = tk.Button(
            self,
            text="跳过 (Esc)",
            command=None,
            bg=Style.WARNING,
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2,
            relief=tk.RAISED,
            bd=3
        )
        self.pass_btn.pack(side=tk.LEFT, padx=10)
        
        # 新游戏按钮
        self.new_game_btn = tk.Button(
            self,
            text="新游戏 (N)",
            command=None,
            bg=Style.INFO,
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2,
            relief=tk.RAISED,
            bd=3
        )
        self.new_game_btn.pack(side=tk.LEFT, padx=10)
        
        # 测试模式开关
        self.test_frame = tk.Frame(self, bg=Style.PRIMARY)
        self.test_frame.pack(side=tk.LEFT, padx=20)
        
        self.test_mode_var = tk.BooleanVar(value=False)
        self.test_check = tk.Checkbutton(
            self.test_frame,
            text="测试模式",
            variable=self.test_mode_var,
            bg=Style.PRIMARY,
            fg=Style.TEXT_PRIMARY,
            font=Style.FONT_NORMAL,
            selectcolor=Style.PRIMARY
        )
        self.test_check.pack()
        
        # 测试玩家选择
        self.test_player_label = tk.Label(
            self.test_frame,
            text="当前: 玩家0",
            bg=Style.PRIMARY,
            fg=Style.GOLD,
            font=Style.FONT_NORMAL
        )
        self.test_player_label.pack()


# ============ 主界面 ============
class PaoDeKuaiGUI:
    """跑得快图形界面 - 全新设计"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("跑得快 - 全新设计版")
        self.root.geometry(f"{Style.WINDOW_WIDTH}x{Style.WINDOW_HEIGHT}")
        self.root.configure(bg=Style.PRIMARY)
        
        # 游戏状态
        self.game = PaoDeKuaiGame()
        self.current_player = 0
        self.selected_cards = []
        self.test_mode = False
        self.test_player = 0
        self.play_history = {0: [], 1: [], 2: []}
        
        # 调试模式：手动控制所有玩家，不启用AI
        self.debug_mode = True  # 纯手动调试模式
        
        # 绑定键盘事件
        self.root.bind('<space>', lambda e: self.play_cards())
        self.root.bind('<Escape>', lambda e: self.pass_turn())
        self.root.bind('<n>', lambda e: self.start_new_game())
        
        # 初始化UI
        self.setup_ui()
        self.start_new_game()
    
    def setup_ui(self):
        """设置UI"""
        # 顶部信息栏
        self.setup_top_bar()
        
        # 中间区域
        self.setup_middle_area()
        
        # 底部控制栏
        self.setup_bottom_area()
    
    def setup_top_bar(self):
        """顶部信息栏"""
        top_frame = tk.Frame(self.root, bg=Style.SECONDARY, height=60)
        top_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 玩家面板
        self.player_panels = {}
        player_names = ["你(玩家0)", "玩家1", "玩家2"]
        
        for i in range(3):
            panel = PlayerPanel(
                top_frame,
                player_id=i,
                player_name=player_names[i],
                width=150,
                height=80
            )
            panel.pack(side=tk.LEFT, padx=10, pady=5)
            self.player_panels[i] = panel
        
        # 状态信息
        self.info_label = tk.Label(
            top_frame,
            text="",
            bg=Style.SECONDARY,
            fg=Style.GOLD,
            font=Style.FONT_SUBTITLE
        )
        self.info_label.pack(side=tk.RIGHT, padx=20)
    
    def setup_middle_area(self):
        """中间区域"""
        middle = tk.Frame(self.root, bg=Style.PRIMARY)
        middle.pack(expand=True, fill=tk.BOTH, padx=10, pady=5)
        
        # 左侧历史
        left_frame = tk.Frame(middle, bg=Style.PRIMARY)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH)
        
        self.history_panels = {}
        self.history_panels[2] = HistoryPanel(left_frame, 2, "玩家2", width=200, height=200)
        self.history_panels[2].pack(pady=5)
        
        self.history_panels[1] = HistoryPanel(left_frame, 1, "玩家1", width=200, height=200)
        self.history_panels[1].pack(pady=5)
        
        # 中间桌面
        center_frame = tk.Frame(middle, bg=Style.PRIMARY)
        center_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=10)
        
        self.table_panel = TablePanel(center_frame, width=400, height=300)
        self.table_panel.pack(pady=10)
        
        # 右侧历史
        right_frame = tk.Frame(middle, bg=Style.PRIMARY)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH)
        
        self.history_panels[0] = HistoryPanel(right_frame, 0, "你(玩家0)", width=200, height=400)
        self.history_panels[0].pack(pady=5)
    
    def setup_bottom_area(self):
        """底部区域"""
        # 手牌区域
        hand_frame = tk.Frame(self.root, bg=Style.SECONDARY, height=180)
        hand_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 当前玩家标签
        self.current_player_label = tk.Label(
            hand_frame,
            text="你的手牌:",
            bg=Style.SECONDARY,
            fg=Style.TEXT_PRIMARY,
            font=Style.FONT_SUBTITLE
        )
        self.current_player_label.pack(pady=(10, 5))
        
        # 手牌容器
        self.cards_container = tk.Frame(hand_frame, bg=Style.SECONDARY)
        self.cards_container.pack()
        
        # 控制面板
        self.control_panel = ControlPanel(self.root)
        self.control_panel.pack(pady=15)
        
        # 绑定按钮命令
        self.control_panel.play_btn.config(command=self.play_cards)
        self.control_panel.pass_btn.config(command=self.pass_turn)
        self.control_panel.new_game_btn.config(command=self.start_new_game)
        self.control_panel.test_check.config(command=self.toggle_test_mode)
    
    def toggle_test_mode(self):
        """切换测试模式"""
        self.test_mode = self.control_panel.test_mode_var.get()
        
        if self.test_mode:
            self.test_player = 0
            messagebox.showinfo("测试模式", "测试模式已开启！\n\n您可以选择控制任意玩家的牌\n查看左侧玩家选择按钮")
        else:
            self.test_player = 0
        
        self.update_test_player_label()
        self.update_display()
    
    def update_test_player_label(self):
        """更新测试玩家标签"""
        if self.test_mode:
            self.control_panel.test_player_label.config(
                text=f"当前: 玩家{self.test_player}",
                fg=Style.PLAYER_COLORS[self.test_player]
            )
        else:
            self.control_panel.test_player_label.config(
                text="当前: 玩家0",
                fg=Style.GOLD
            )
    
    def start_new_game(self):
        """开始新游戏"""
        self.game = PaoDeKuaiGame()
        hands, first_player = self.game.reset()
        self.current_player = first_player
        self.selected_cards = []
        self.play_history = {0: [], 1: [], 2: []}
        self.test_player = 0
        
        # 清除测试模式
        if self.test_mode:
            self.test_mode = False
            self.control_panel.test_mode_var.set(False)
            self.update_test_player_label()
        
        self.update_display()
        self.game_loop()
    
    def update_display(self):
        """更新界面"""
        # 更新玩家信息
        self.update_player_info()
        
        # 更新桌面
        self.table_panel.update_table(
            self.game.played_cards[-15:] if self.game.played_cards else [],
            self.game.last_play.cards if self.game.last_play else None
        )
        
        # 更新历史
        for pid in range(3):
            self.history_panels[pid].update_history(self.play_history[pid])
        
        # 更新手牌
        self.update_hand_display()
        
        # 更新状态
        self.update_status()
    
    def update_player_info(self):
        """更新玩家信息"""
        for pid in range(3):
            player = self.game.players[pid]
            score = self.calculate_score(pid)
            cards_count = len(player.hand)
            is_done = player.is_done
            has_played = player.has_played
            
            is_current = (not self.test_mode and self.current_player == pid) or \
                        (self.test_mode and self.test_player == pid)
            
            self.player_panels[pid].update_info(
                score, cards_count, is_done, is_current, has_played
            )
    
    def calculate_score(self, player_id: int) -> int:
        """计算玩家得分"""
        if self.game.game_done:
            return self.game.scores[player_id]
        
        # 计算预期得分
        winner_id = None
        for i, player in enumerate(self.game.players):
            if player.is_done:
                winner_id = i
                break
        
        if winner_id is None or winner_id == player_id:
            return 0
        
        score = 0
        player = self.game.players[player_id]
        
        # 剩余牌 penalty
        remaining = len(player.hand)
        if remaining > 0:
            score -= (remaining + 1) // 2
        
        # 没出过牌 penalty
        if not player.has_played:
            score -= 15
        
        # 赢家加分
        winner = self.game.players[winner_id]
        for p in self.game.players:
            if p != winner:
                rem = len(p.hand)
                if rem > 0:
                    score += (rem + 1) // 2
                if not p.has_played:
                    score += 15
        
        return score
    
    def update_hand_display(self):
        """更新手牌显示"""
        # 清除旧按钮
        for widget in self.cards_container.winfo_children():
            widget.destroy()
        
        # 确定显示哪个玩家
        display_player = self.test_player if self.test_mode else 0
        player = self.game.players[display_player]
        hand = player.hand
        
        if not hand:
            tk.Label(
                self.cards_container,
                text="(已出完牌)",
                bg=Style.SECONDARY,
                fg=Style.TEXT_SECONDARY,
                font=Style.FONT_CARD
            ).pack()
            return
        
        # 按牌值分组
        from collections import Counter
        counter = Counter(c.rank for c in hand)
        sorted_ranks = sorted(counter.keys(), reverse=True)
        
        rank_str = {3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',10:'10',11:'J',12:'Q',13:'K',14:'A',15:'2'}
        
        for rank in sorted_ranks:
            cards_of_rank = [c for c in hand if c.rank == rank]
            for card in cards_of_rank:
                is_selected = card in self.selected_cards
                
                btn = CardButton(
                    self.cards_container,
                    card=card,
                    width=Style.CARD_WIDTH,
                    height=Style.CARD_HEIGHT,
                    is_selected=is_selected,
                    command=lambda c=card: self.select_card(c)
                )
                btn.pack(side=tk.LEFT, padx=1)
        
        # 测试模式玩家选择
        if self.test_mode:
            self.add_player_buttons()
    
    def add_player_buttons(self):
        """添加玩家选择按钮"""
        btn_frame = tk.Frame(self.cards_container, bg=Style.SECONDARY)
        btn_frame.pack(side=tk.LEFT, padx=20)
        
        tk.Label(
            btn_frame,
            text="控制:",
            bg=Style.SECONDARY,
            fg=Style.TEXT_PRIMARY,
            font=Style.FONT_NORMAL
        ).pack(side=tk.LEFT, padx=5)
        
        # 为每个玩家创建独立的按钮
        btn0 = tk.Button(
            btn_frame,
            text="P0",
            font=("Arial", 9, "bold"),
            bg=Style.PLAYER_COLORS[0] if self.test_player == 0 else Style.ACCENT,
            fg="white" if self.test_player != 0 else "black",
            width=4,
            command=lambda: self.select_test_player(0)
        )
        btn0.pack(side=tk.LEFT, padx=2)
        
        btn1 = tk.Button(
            btn_frame,
            text="P1",
            font=("Arial", 9, "bold"),
            bg=Style.PLAYER_COLORS[1] if self.test_player == 1 else Style.ACCENT,
            fg="white" if self.test_player != 1 else "black",
            width=4,
            command=lambda: self.select_test_player(1)
        )
        btn1.pack(side=tk.LEFT, padx=2)
        
        btn2 = tk.Button(
            btn_frame,
            text="P2",
            font=("Arial", 9, "bold"),
            bg=Style.PLAYER_COLORS[2] if self.test_player == 2 else Style.ACCENT,
            fg="white" if self.test_player != 2 else "black",
            width=4,
            command=lambda: self.select_test_player(2)
        )
        btn2.pack(side=tk.LEFT, padx=2)
    
    def select_test_player(self, player_id: int):
        """选择测试玩家"""
        self.test_player = player_id
        self.selected_cards = []
        self.update_test_player_label()
        self.update_display()
    
    def update_status(self):
        """更新状态信息"""
        active_player = self.test_player if self.test_mode else self.current_player
        player_names = {0: "你", 1: "玩家1", 2: "玩家2"}
        
        status = f"当前出牌: {player_names[active_player]}"
        if self.test_mode:
            status += " [测试模式]"
        
        self.info_label.config(text=status)
        
        # 更新当前玩家标签
        if self.test_mode:
            self.current_player_label.config(
                text=f"{player_names[self.test_player]}的手牌:",
                fg=Style.PLAYER_COLORS[self.test_player]
            )
        else:
            self.current_player_label.config(
                text="你的手牌:",
                fg=Style.TEXT_PRIMARY
            )
    
    def select_card(self, card: Card):
        """选中/取消选中牌"""
        if card in self.selected_cards:
            self.selected_cards.remove(card)
        else:
            self.selected_cards.append(card)
        
        self.update_hand_display()
    
    def play_cards(self):
        """出牌"""
        # 当前应该出牌的玩家
        active_player = self.game.current_player
        
        if not self.selected_cards:
            messagebox.showwarning("提示", "请选择要出的牌")
            return
        
        # 检查当前控制的玩家是否等于应该出牌的玩家
        if self.test_mode and self.test_player != active_player:
            messagebox.showwarning("提示", f"当前应该玩家{active_player}出牌！\n请先切换到该玩家")
            return
        
        player = self.game.players[active_player]
        is_last = len(player.hand) == len(self.selected_cards)
        
        # 获取当前玩家的合法出牌
        valid_actions = self.game.get_valid_actions(active_player, is_last)
        
        # 检查合法性 - 用牌的rank和数量来匹配
        selected_ranks = [c.rank for c in self.selected_cards]
        selected_ranks_sorted = sorted(selected_ranks)
        
        valid = False
        valid_play = None
        for action in valid_actions:
            action_ranks = [c.rank for c in action]
            action_ranks_sorted = sorted(action_ranks)
            if action_ranks_sorted == selected_ranks_sorted and len(action) == len(self.selected_cards):
                valid = True
                valid_play = action
                break
        
        if not valid:
            messagebox.showwarning("提示", "非法出牌!")
            self.selected_cards = []
            self.update_hand_display()
            return
        
        # 记录
        self.play_history[active_player].append((list(self.selected_cards), False))
        
        # 出牌
        success, _ = self.game.play_cards(active_player, valid_play)
        if success:
            self.selected_cards = []
            self.after_play()
    
    def pass_turn(self):
        """跳过"""
        # 当前应该出牌的玩家
        active_player = self.game.current_player
        
        # 检查当前控制的玩家是否等于应该出牌的玩家
        if self.test_mode and self.test_player != active_player:
            messagebox.showwarning("提示", f"当前应该玩家{active_player}出牌！\n请先切换到该玩家")
            return
        
        player = self.game.players[active_player]
        is_last = len(player.hand) == 0
        valid_actions = self.game.get_valid_actions(active_player, is_last)
        
        if valid_actions:
            messagebox.showwarning("提示", "有合法出牌，不能跳过!")
            return
        
        # 记录跳过
        self.play_history[active_player].append(([], True))
        
        self.game.next_player()
        self.current_player = self.game.current_player
        self.update_display()
        self.game_loop()
    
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
    
    def switch_player(self, player_id: int):
        """切换当前控制玩家（调试模式）"""
        if self.debug_mode or self.test_mode:
            self.test_player = player_id
            self.selected_cards = []
            self.update_test_player_label()
            self.update_display()
    
    def game_loop(self):
        """游戏循环"""
        if self.game.game_done:
            self.show_result()
            return
        
        # 调试模式下不启用AI
        if self.debug_mode:
            return
        
        if self.test_mode:
            return
        
        if self.current_player != 0:
            self.root.after(500, self.ai_play)
    
    def ai_play(self):
        """AI出牌"""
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
        
        msg = f"🏆 赢家: 玩家 {winner}!\n\n"
        msg += "得分:\n"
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
