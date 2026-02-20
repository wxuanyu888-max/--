"""
PPO训练脚本
"""

import os
import sys
import argparse
import numpy as np
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import (
    CheckpointCallback,
    EvalCallback,
    CallbackList
)
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv

from src.env import PaoDeKuaiEnv


def make_env(env_id: int = 0):
    """创建训练环境"""
    def _init():
        env = PaoDeKuaiEnv(seed=env_id)
        env = Monitor(env)
        return env
    return _init


def main():
    parser = argparse.ArgumentParser(description="训练跑得快AI")
    parser.add_argument("--timesteps", type=int, default=1_000_000, help="训练步数")
    parser.add_argument("--n_envs", type=int, default=4, help="并行环境数")
    parser.add_argument("--save_freq", type=int, default=50000, help="保存频率")
    parser.add_argument("--eval_freq", type=int, default=10000, help="评估频率")
    parser.add_argument("--learning_rate", type=float, default=3e-4, help="学习率")
    parser.add_argument("--batch_size", type=int, default=64, help="批大小")
    parser.add_argument("--n_epochs", type=int, default=10, help="更新轮数")
    parser.add_argument("--save_dir", type=str, default="models", help="模型保存目录")
    parser.add_argument("--log_dir", type=str, default="logs", help="日志目录")

    args = parser.parse_args()

    # 创建目录
    os.makedirs(args.save_dir, exist_ok=True)
    os.makedirs(args.log_dir, exist_ok=True)

    # 创建向量化环境
    print(f"创建 {args.n_envs} 个并行环境...")
    env = DummyVecEnv([make_env(i) for i in range(args.n_envs)])

    # 创建评估环境
    eval_env = DummyVecEnv([make_env(100)])

    # 创建PPO模型
    print("创建PPO模型...")
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=args.learning_rate,
        n_steps=2048,
        batch_size=args.batch_size,
        n_epochs=args.n_epochs,
        gamma=0.99,
        gae_lambda=0.95,
        clip_range=0.2,
        ent_coef=0.01,  # 鼓励探索
        verbose=1,
        tensorboard_log=args.log_dir,
        device="auto"
    )

    # 设置回调
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    checkpoint_callback = CheckpointCallback(
        save_freq=args.save_freq,
        save_path=args.save_dir,
        name_prefix=f"paodekuai_{timestamp}"
    )

    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=os.path.join(args.save_dir, "best_model"),
        log_path=args.log_dir,
        eval_freq=args.eval_freq,
        deterministic=True
    )

    callbacks = CallbackList([checkpoint_callback, eval_callback])

    # 开始训练
    print(f"\n开始训练，总步数: {args.timesteps:,}")
    print(f"模型保存目录: {args.save_dir}")
    print(f"日志目录: {args.log_dir}")
    print("-" * 50)

    model.learn(
        total_timesteps=args.timesteps,
        callback=callbacks,
        progress_bar=True
    )

    # 保存最终模型
    final_model_path = os.path.join(args.save_dir, f"final_model_{timestamp}.zip")
    model.save(final_model_path)
    print(f"\n训练完成！最终模型保存至: {final_model_path}")


if __name__ == "__main__":
    main()
