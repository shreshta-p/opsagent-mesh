import os
from typing import List, Dict, Any
from datetime import datetime, timedelta
from clickhouse_driver import Client
from .tracing import ToolSpan

def read_logs(service_list: List[str], window_minutes: int = 15) -> List[Dict[str, Any]]:
    with ToolSpan("read_logs", services=service_list, window_minutes=window_minutes):
        clickhouse_url = os.getenv("CLICKHOUSE_URL", "http://clickhouse:8123")
        host, port = clickhouse_url.replace("http://", "").split(":")
        
        client = Client(host=host, port=9000)  # Use native port instead of HTTP
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=window_minutes)
        
        query = """
        SELECT service, ts, level, message, trace_id
        FROM logs 
        WHERE service IN %(services)s 
        AND ts >= %(cutoff)s
        ORDER BY ts DESC
        LIMIT 1000
        """
        
        result = client.execute(
            query, 
            {
                'services': service_list, 
                'cutoff': cutoff_time
            }
        )
        
        logs = []
        for row in result:
            logs.append({
                'service': row[0],
                'ts': row[1].isoformat(),
                'level': row[2],
                'message': row[3],
                'trace_id': row[4]
            })
        
        return logs