import json
import os
from typing import Dict, Any
from .tracing import ToolSpan

def read_metrics(window: str = "30m") -> Dict[str, Any]:
    with ToolSpan("read_metrics", window=window):
        metrics_file = os.path.join(os.path.dirname(__file__), "../../data/synthetic/metrics.json")
        
        try:
            with open(metrics_file, 'r') as f:
                data = json.load(f)
            return data
        except FileNotFoundError:
            # Return empty metrics if file doesn't exist yet
            return {
                "service": "checkout",
                "window": window,
                "p95_latency_ms": [],
                "error_rate": [],
                "throughput_rps": []
            }