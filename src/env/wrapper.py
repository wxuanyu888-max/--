"""
Gymnasium环境封装
"""

import gymnasium as gym
from gymnasium import spaces
import numpy as np
from typing import Optional, Tuple, Dict, List

from .game import PaoDeKuaiGame
from .card import Card, Rank, CardType, NUM_RANKS


class PaoDeKuaiEnv(gym.Env):
    """
    跑得快强化学习环境
    """

    metadata = {"render_modes": ["human"]}

    def __init__(self, seed: Optional[int] = None):
        super().__init__()

        self.game = PaoDeKuaiGame(seed)

        # 动作空间: 最多约100种合法出牌组合
        # 状态空间: 约100维向量
        self.action_space = spaces.Discrete(500)
        self.observation_space = spaces.Box(
            low=-1, high=1, shape=(200,), dtype=np.float32
        )

        self.current_player_id = 0

    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[np.ndarray, Dict]:
        """重置环境"""
        if seed is not None:
            self.game = PaoDeKuaiGame(seed)

        hands, first_player = self.game.reset()
        self.current_player_id = first_player

        obs = self._get_observation()
        info = self._get_info()

        return obs, info

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict]:
        """执行动作"""

        # 转换为实际出牌
        player = self.game.players[self.current_player_id]
        is_last_play = len(player.hand) == 0

        valid_actions = self.game.get_valid_actions(self.current_player_id, is_last_play)
        num_valid = len(valid_actions)

        # 映射action index到实际出牌或跳过
        # action < num_valid: 出牌
        # action == num_valid: 跳过（当没有合法出牌时）或正常跳过
        is_skip = False
        if action < num_valid:
            cards = valid_actions[action]
            success, error = self.game.play_cards(self.current_player_id, cards)
        elif action == num_valid and num_valid == 0:
            # 没有合法出牌时，必须跳过
            is_skip = True
            self.game.skip(self.current_player_id)
            success, error = True, ""
        elif action == num_valid and num_valid > 0:
            # 有合法出牌但选择跳过
            is_skip = True
            self.game.skip(self.current_player_id)
            success, error = True, ""
        else:
            # 无效动作
            success = False
            error = "无效动作"

        # 计算奖励
        reward = 0
        action_cards = []  # 保存实际出的牌
        if success:
            if is_skip:
                # 跳过动作：小惩罚，因为没有出牌
                reward = -0.001
            else:
                # 出牌奖励（鼓励出牌）
                reward = 0.01
                action_cards = cards

                # 检查是否出完
                if len(player.hand) == 0:
                    # 游戏结束，计算得分
                    result = self.game.get_game_result()
                    if result:
                        # 赢家得正分，输家得负分
                        reward = result["scores"][self.current_player_id]

                # 检查炸弹（从valid_actions判断）
                if action < num_valid:
                    cards = valid_actions[action]
                    if len(cards) >= 4:
                        counter = {}
                        for c in cards:
                            counter[c.rank] = counter.get(c.rank, 0) + 1
                        if 4 in counter.values():
                            # 炸弹奖励
                            reward += 10

        # 保存当前出牌玩家的信息（在切换玩家之前）
        current_player_id = self.current_player_id
        current_hand_size = len(player.hand)
        is_done_before_next = player.is_done
        last_play_info = self.game.last_play

        # 切换玩家
        # 如果是跳过，skip方法已经处理了切换
        # 如果是出牌，需要手动切换
        if not is_skip and success:
            self.game.next_player()
        self.current_player_id = self.game.current_player

        # 检查游戏是否结束
        done = self.game.game_done

        # 获取下一个观察
        if not done:
            obs = self._get_observation()
        else:
            obs = np.zeros_like(self._get_observation())

        # 在切换玩家后重新获取下一个玩家的合法动作
        if not done:
            next_player = self.game.players[self.game.current_player]
            is_last = len(next_player.hand) == 0
            next_valid_actions = self.game.get_valid_actions(self.game.current_player, is_last)
            # 如果有合法出牌动作，动作数为len(valid_actions) + 1（包含跳过）
            # 如果没有合法出牌动作，动作数为1（只有跳过）
            if next_valid_actions:
                next_valid_actions_count = len(next_valid_actions) + 1
            else:
                next_valid_actions_count = 1
        else:
            next_valid_actions = []
            next_valid_actions_count = 0

        # 获取下一个玩家的合法动作数量（包含跳过选项）
        next_hand_size = 0 if done else len(self.game.players[self.game.current_player].hand)
        next_is_last = next_hand_size == 0
        valid_actions_count = next_valid_actions_count if not done else 0

        info = {
            "player_id": current_player_id,  # 出牌的玩家
            "hand_size": current_hand_size,  # 出牌后的手牌数
            "is_done": is_done_before_next,  # 是否已出完
            "success": success,  # 出牌是否成功
            "error": error if not success else "",
            "action_cards": action_cards,  # 实际出的牌
            "last_play": last_play_info,  # 出的牌型
            "next_player_id": self.game.current_player if not done else None,  # 下一个出牌玩家
            "next_hand_size": next_hand_size,
            "valid_actions": valid_actions_count,  # 当前玩家的合法动作数
            "next_valid_actions": next_valid_actions,  # 下一个玩家的合法动作数
            "game_done": done,
        }

        # truncated = False (我们用done表示游戏结束)
        truncated = False

        return obs, reward, done, truncated, info

    def _get_observation(self) -> np.ndarray:
        """获取当前玩家的观察"""
        obs = np.zeros(200, dtype=np.float32)
        player = self.game.players[self.current_player_id]
        hand = player.hand

        # ===== 1. 我方手牌 (13 * 4 = 52维) =====
        for card in hand:
            idx = card.rank_index * 4 + card.suit.value
            if idx < 52:
                obs[idx] = 1.0

        # ===== 2. 各家剩余牌数 (3维) =====
        offset = 52
        for i, p in enumerate(self.game.players):
            obs[offset + i] = len(p.hand) / 15.0  # 归一化

        # ===== 3. 当前玩家 (3维 one-hot) =====
        offset = 55
        obs[offset + self.current_player_id] = 1.0

        # ===== 4. 桌上打出的牌 (52维) =====
        offset = 58
        for card in self.game.played_cards[-20:]:  # 只取最后20张
            idx = card.rank_index * 4 + card.suit.value
            if idx < 52:
                obs[offset + idx] += 0.1

        # ===== 5. 上一次出的牌型 (约20维) =====
        offset = 110
        if self.game.last_play:
            # 牌型类型
            obs[offset + self.game.last_play.card_type.value] = 1.0

            # 主牌值
            offset2 = offset + 15
            if self.game.last_play.rank:
                obs[offset2 + self.game.last_play.rank.value - 3] = 1.0

            # 牌数
            offset3 = offset + 30
            obs[offset3] = self.game.last_play.num_cards / 15.0

        # ===== 6. 其他信息 (约20维) =====
        offset = 130

        # 是否首轮
        is_first_round = all(
            p.has_played or p.is_done
            for p in self.game.players
        )
        obs[offset] = 1.0 if self.game.last_play is None or is_first_round else 0.0

        # 我是否报单
        obs[offset + 1] = 1.0 if player.is_bao_dan else 0.0

        # 我是否首家
        obs[offset + 2] = 1.0 if self.game.first_player == self.current_player_id else 0.0

        # 各家是否已出牌
        for i, p in enumerate(self.game.players):
            obs[offset + 3 + i] = 1.0 if p.has_played else 0.0

        return obs

    def _get_info(self) -> Dict:
        """获取当前玩家的额外信息（用于reset后或查询状态）"""
        player = self.game.players[self.current_player_id]
        is_last = len(player.hand) == 0
        valid_actions = self.game.get_valid_actions(self.current_player_id, is_last)

        return {
            "player_id": self.current_player_id,
            "hand_size": len(player.hand),
            "valid_actions": len(valid_actions),
            "valid_actions_list": valid_actions,  # 实际合法动作列表
            "game_done": self.game.game_done,
            "is_first": self.game.last_play is None,
            "last_play": self.game.last_play,
        }

    def render(self):
        """渲染环境（文本模式）"""
        for i, p in enumerate(self.game.players):
            print(f"玩家 {i}: {len(p.hand)}张牌", end="  ")
            if p.is_done:
                print("(已出完)", end=" ")
            elif not p.has_played:
                print("(未出牌)", end=" ")
            print()

        print(f"当前出牌玩家: {self.current_player_id}")
        if self.game.last_play:
            print(f"上一手: {self.game.last_play.cards}")
        print(f"桌上共有: {len(self.game.played_cards)}张牌")
        print()

    def close(self):
        """关闭环境"""
        pass


# 为了方便训练，创建向量化环境（延迟导入以避免torch依赖问题）
def make_env():
    """创建单个环境"""
    def _init():
        env = PaoDeKuaiEnv()
        return env
    return _init


def get_vec_env(n_envs: int = 1):
    """获取向量化环境"""
    from stable_baselines3.common.vec_env import DummyVecEnv
    return DummyVecEnv([make_env() for _ in range(n_envs)])
