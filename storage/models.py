from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import time


@dataclass
class Token:
    id: str
    symbol: str
    name: str
    price: float
    yes_price: float = 0.0
    no_price: float = 0.0

    def to_dict(self):
        return {
            'id': self.id,
            'symbol': self.symbol,
            'name': self.name,
            'price': self.price,
            'yes_price': self.yes_price,
            'no_price': self.no_price
        }


@dataclass
class Market:
    id: str
    title: str
    category: str
    description: str
    end_date: Optional[str]
    volume: float
    liquidity: float
    url: str
    image_url: str
    tokens: List[Token]
    last_price: float
    last_update: float

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'category': self.category,
            'description': self.description,
            'end_date': self.end_date,
            'volume': self.volume,
            'liquidity': self.liquidity,
            'url': self.url,
            'image_url': self.image_url,
            'tokens': [token.to_dict() for token in self.tokens],
            'last_price': self.last_price,
            'last_update': self.last_update
        }


@dataclass
class PriceHistory:
    market_id: str
    price: float
    timestamp: float

    def to_dict(self):
        return {
            'market_id': self.market_id,
            'price': self.price,
            'timestamp': self.timestamp
        }


@dataclass
class PumpAlert:
    market: Market
    delta_percent: float
    delta_points: int
    timeframe: str
    trigger_level: str
    screenshot_path: Optional[str] = None
    analysis_time: float = field(default_factory=lambda: time.time())
    start_price: float = 0.0
    end_price: float = 0.0
    price_history: List[PriceHistory] = field(default_factory=list)
    graph_analysis: dict = field(default_factory=dict)

    def to_dict(self):
        return {
            'market_id': self.market.id,
            'delta_percent': self.delta_percent,
            'delta_points': self.delta_points,
            'timeframe': self.timeframe,
            'trigger_level': self.trigger_level,
            'screenshot_path': self.screenshot_path,
            'analysis_time': self.analysis_time,
            'start_price': self.start_price,
            'end_price': self.end_price,
            'graph_analysis': self.graph_analysis
        }