# yt-digest 📡

**YouTube CS/Math High-Quality Video Discovery System**

每日自动发现优质计算机科学和数学视频，生成结构化 Digest 推送。

## 架构

```
YouTube Data + yt-dlp
    │
    ▼
┌──────────────┐    ┌─────────────────┐
│  多渠道召回   │───▶│  SQLite 数据库   │
│ 频道/搜索/列表│    │  去重 + 缓存     │
└──────────────┘    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │  评分引擎        │
                    │  互动+频道+新鲜度 │
                    │  + LLM质量评估    │
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │  MMR 多样性重排   │
                    │  避免同频道霸榜   │
                    └────────┬────────┘
                             ▼
                    ┌─────────────────┐
                    │  结构化 Digest   │ → Telegram
                    └─────────────────┘
```

## 项目结构

```
~/yt-digest/
├── config/
│   ├── channels.yaml      # 100+ 种子频道列表
│   ├── queries.yaml       # 搜索关键词
│   └── scoring.yaml       # 评分权重配置
├── src/
│   ├── main.py            # 主入口（管道编排）
│   ├── config_loader.py   # 配置加载
│   ├── database/
│   │   ├── schema.py      # SQLite schema
│   │   └── store.py       # 数据访问层
│   ├── recall/
│   │   ├── channels.py    # 频道召回
│   │   ├── search.py      # 关键词搜索召回
│   │   ├── playlists.py   # 播放列表召回
│   │   └── base.py        # yt-dlp 封装
│   ├── scoring/
│   │   └── engine.py      # 评分引擎
│   ├── diversity/
│   │   └── mmr.py         # MMR 多样性重排
│   └── output/
│       └── digest.py      # Digest 格式化
├── data/
│   └── videos.db          # SQLite (自动创建)
├── scripts/
│   └── run.sh             # cron 执行脚本
├── tests/
├── README.md
└── .gitignore
```

## 评分公式

```
final_score =
  0.30 × 内容质量 (LLM评估)
  0.20 × 频道权威 
  0.20 × 互动质量 (like_ratio + views_per_day)
  0.15 × 时间新鲜度 (指数衰减，不惩罚老视频)
  0.10 × 多样性 (MMR 重排)
  0.05 × 语义相关性 (CS/数学关键词匹配)
```

## 运行方式

```bash
# 直接运行（全量管道）
cd ~/yt-digest && python3 -m src.main

# 或通过 runner
bash scripts/run.sh
```

## 定时任务

由 Hermes cron 管理，每天 08:30 / 19:30 (北京时间) 自动推送。

## Phase 计划

- **Phase 1 (当前)**: 规则评分 + 多渠道召回 + MMR 多样性
- **Phase 2**: 字幕抓取 + LLM 质量评估
- **Phase 3**: 个性化推荐 + 用户反馈闭环

## 版本

v0.1.0 — 2026-06-07
