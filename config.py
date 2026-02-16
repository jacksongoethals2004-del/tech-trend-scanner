"""Central configuration for the Early-Stage Tech Trend Scanner."""

# Keywords to search across news and social sources
SEARCH_KEYWORDS = [
    "artificial intelligence startup",
    "AI breakthrough",
    "new cryptocurrency",
    "blockchain startup",
    "biotech IPO",
    "gene therapy",
    "nuclear fusion",
    "solid state battery",
    "quantum computing startup",
    "robotics startup",
    "space startup",
    "clean energy breakthrough",
    "open source AI",
    "foundation model",
    "humanoid robot",
    "brain computer interface",
]

# Reddit subreddits to scan
REDDIT_SUBREDDITS = [
    "technology",
    "futurology",
    "investing",
    "wallstreetbets",
    "CryptoCurrency",
    "startups",
    "artificial",
    "biotech",
    "renewableenergy",
    "singularity",
    "MachineLearning",
]

# Sector ETFs to track for momentum signals
SECTOR_ETFS = [
    "ARKK",   # Innovation
    "ARKG",   # Genomics
    "ARKW",   # Next Gen Internet
    "TAN",    # Solar
    "LIT",    # Lithium / Battery
    "BOTZ",   # Robotics / AI
    "BLOK",   # Blockchain
    "BITQ",   # Crypto
    "SMH",    # Semiconductors
    "XBI",    # Biotech
    "ICLN",   # Clean Energy
    "IBIT",   # Bitcoin ETF
    "ROBO",   # Robotics
]

# Scoring weights (must sum to 1.0)
WEIGHTS = {
    "mention_velocity":     0.25,
    "cross_source":         0.25,
    "engagement_strength":  0.20,
    "sentiment_positivity": 0.15,
    "early_stage_signal":   0.15,
}

# Category definitions: category name -> list of keywords
CATEGORIES = {
    "AI / Machine Learning": [
        "ai", "artificial intelligence", "machine learning", "llm", "gpt",
        "neural", "deep learning", "transformer", "diffusion", "foundation model",
        "openai", "anthropic", "mistral", "gemini", "copilot", "chatgpt",
        "open source ai", "hugging face", "langchain",
    ],
    "Cryptocurrency / Web3": [
        "crypto", "bitcoin", "ethereum", "blockchain", "defi", "nft",
        "token", "web3", "solana", "layer 2", "stablecoin", "dao",
        "btc", "eth", "altcoin",
    ],
    "Biotech / Health": [
        "biotech", "genomics", "crispr", "drug discovery", "pharma",
        "clinical trial", "mrna", "longevity", "gene therapy", "gene editing",
        "fda approval", "biologic",
    ],
    "Clean Energy": [
        "solar", "wind energy", "battery", "ev ", "electric vehicle", "hydrogen",
        "fusion", "nuclear", "renewable", "clean energy", "solid state battery",
        "grid storage", "carbon capture",
    ],
    "Space / Aerospace": [
        "space", "spacex", "rocket", "satellite", "orbit", "launch",
        "nasa", "starlink", "blue origin", "asteroid",
    ],
    "Robotics / Hardware": [
        "robot", "robotics", "drone", "semiconductor", "chip", "quantum",
        "humanoid", "brain computer interface", "bci", "neuralink",
        "lidar", "3d printing",
    ],
    "Fintech": [
        "fintech", "neobank", "payment", "insurtech", "digital bank",
        "buy now pay later", "bnpl",
    ],
}

# Rate limiting (seconds between requests per source)
RATE_LIMIT_SECONDS = {
    "hackernews": 0.5,
    "google_news": 2.0,
    "reddit": 2.0,
    "github": 1.0,
    "yfinance": 0.5,
    "coingecko": 2.5,
}

# Known entities to help with normalization
KNOWN_ENTITIES = [
    "OpenAI", "Anthropic", "Mistral", "Google DeepMind", "Meta AI",
    "Tesla", "SpaceX", "Neuralink", "xAI", "Nvidia", "AMD", "Intel",
    "Palantir", "Snowflake", "Databricks", "Hugging Face",
    "Bitcoin", "Ethereum", "Solana", "Cardano", "Polkadot", "Avalanche",
    "Moderna", "BioNTech", "CRISPR Therapeutics", "Illumina",
    "Rivian", "Lucid Motors", "QuantumScape", "Solid Power",
    "Rocket Lab", "Astra", "Planet Labs", "Relativity Space",
    "Figure AI", "Boston Dynamics", "Agility Robotics",
    "Stripe", "Plaid", "Ripple", "Circle",
]
