"""
评估脚本 - 测试训练好的AI
"""

import os
import sys
import argparse
import numpy as np
from collections import defaultdict

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stable_baselines3 import PPO
from src.env import PaoDeKuaiEnv


def evaluate_model(model: PPO, env: PaoDeKuaiEnv, n_games: int = 100, render: bool = False) -> dict:
    """评估模型"""
    wins = 0
    total_scores = []
    bombs_played = 0

    for game_idx in range(n_games):
        obs, info = env.reset()
        done = False
        game_scores = [0, 0, 0]

        while not done:
            # 获取当前玩家
            player_id = info["player_id"]

            # 模型预测动作
            action, _ = model.predict(obs, deterministic=True)

            # 检查是否是有效动作
            valid_actions = env.game.get_valid_actions(
                player_id,
                is_last_play=(len(env.game.players[player_id].hand) == 0)
            )

            if action >= len(valid_actions):
                # 无效动作，随机选择
                action = np.random.randint(0, len(valid_actions)) if valid_actions else 0

            obs, reward, done, _, info = env.step(action)

            # 记录炸弹
            if action < len(valid_actions):
                cards = valid_actions[action]
                if len(cards) >= 4:
                    counter = defaultdict(int)
                    for c in cards:
                        counter[c.rank] += 1
                    if 4 in counter.values():
                        bombs_played += 1

        # 游戏结束
        result = env.game.get_game_result()
        if result:
            winner = result["winner"]
            scores = result["scores"]

            if winner == player_id:  # 如果我们评估的玩家赢了
                wins += 1

            total_scores.extend(scores)

        if render:
            print(f"\n=== 游戏 {game_idx + 1} ===")
            print(f"赢家: 玩家 {result['winner']}")
            print(f"得分: {result['scores']}")
            print(f"剩牌: {result['remaining_cards']}")

    return {
        "win_rate": wins / n_games,
        "avg_score": np.mean(total_scores) if total_scores else 0,
        "avg_bombs": bombs_played / n_games,
        "total_games": n_games
    }


def self_play_eval(model: PPO, env: PaoDeKuaiEnv, n_games: int = 100) -> dict:
    """三个AI对战，评估整体表现"""
    results = defaultdict(lambda: {"wins": 0, "scores": [], "bombs": 0})

    for game_idx in range(n_games):
        obs, info = env.reset()
        done = False

        game_bombs = [0, 0, 0]

        while not done:
            player_id = info["player_id"]

            # AI预测
            action, _ = model.predict(obs, deterministic=True)

            # 检查有效动作
            valid_actions = env.game.get_valid_actions(
                player_id,
                is_last_play=(len(env.game.players[player_id].hand) == 0)
            )

            if action >= len(valid_actions):
                action = np.random.randint(0, len(valid_actions)) if valid_actions else 0

            # 记录炸弹
            if action < len(valid_actions):
                cards = valid_actions[action]
                if len(cards) >= 4:
                    from collections import Counter
                    counter = Counter(c.rank for c in cards)
                    if 4 in counter.values():
                        game_bombs[player_id] += 1

            obs, reward, done, _, info = env.step(action)

        # 游戏结束
        result = env.game.get_game_result()
        if result:
            winner = result["winner"]
            results[winner]["wins"] += 1

            for i, score in enumerate(result["scores"]):
                results[i]["scores"].append(score)
                results[i]["bombs"] += game_bombs[i]

    # 汇总结果
    print("\n=== 评估结果 ===")
    print(f"总游戏数: {n_games}")
    print("-" * 50)

    for player_id in range(3):
        data = results[player_id]
        win_rate = data["wins"] / n_games
        avg_score = np.mean(data["scores"]) if data["scores"] else 0
        avg_bombs = data["bombs"] / n_games

        print(f"玩家 {player_id}:")
        print(f"  胜率: {win_rate:.1%}")
        print(f"  平均得分: {avg_score:.2f}")
        print(f"  平均炸弹: {avg_bombs:.2f}")
        print()

    return dict(results)


def play_against_random(env: PaoDeKuaiEnv, model: PPO, n_games: int = 100):
    """AI vs 随机玩家对战"""
    ai_wins = 0
    random_wins = 0

    for game_idx in range(n_games):
        obs, info = env.reset()
        done = False

        while not done:
            player_id = info["player_id"]

            # 玩家0是AI，其他是随机
            if player_id == 0:
                action, _ = model.predict(obs, deterministic=True)
            else:
                # 随机动作
                valid_actions = env.game.get_valid_actions(
                    player_id,
                    is_last_play=(len(env.game.players[player_id].hand) == 0)
                )
                action = np.random.randint(0, len(valid_actions)) if valid_actions else 0

            obs, reward, done, _, info = env.step(action)

        result = env.game.get_game_result()
        if result:
            if result["winner"] == 0:
                ai_wins += 1
            else:
                random_wins += 1

    print(f"\nAI vs 随机玩家 (共{n_games}局):")
    print(f"AI胜: {ai_wins} ({ai_wins/n_games:.1%})")
    print(f"随机胜: {random_wins} ({random_wins/n_games:.1%})")


def main():
    parser = argparse.ArgumentParser(description="评估跑得快AI")
    parser.add_argument("--model", type=str, required=True, help="模型路径")
    parser.add_argument("--n_games", type=int, default=100, help="评估游戏数")
    parser.add_argument("--render", action="store_true", help="显示游戏过程")

    args = parser.parse_args()

    # 加载模型
    print(f"加载模型: {args.model}")
    model = PPO.load(args.model)

    # 创建环境
    env = PaoDeKuaiEnv()

    # 评估
    print("\n=== 模式1: 三个AI对战 ===")
    self_play_eval(model, env, args.n_games)

    print("\n=== 模式2: AI vs 随机玩家 ===")
    # 只让AI控制玩家0，其他随机
    # 这里简化为评估AI作为玩家0的表现
    result = evaluate_model(model, env, args.n_games, args.render)
    print(f"AI胜率: {result['win_rate']:.1%}")
    print(f"AI平均得分: {result['avg_score']:.2f}")


if __name__ == "__main__":
    main()
