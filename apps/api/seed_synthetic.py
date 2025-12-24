import os
import pandas as pd
from datetime import datetime, timedelta
from clickhouse_driver import Client

def seed_synthetic_logs():
    """Seed ClickHouse with synthetic log data"""
    clickhouse_url = os.getenv("CLICKHOUSE_URL", "http://clickhouse:8123")
    host = clickhouse_url.replace("http://", "").split(":")[0]
    
    client = Client(host=host, port=9000)  # Use native port
    
    # Generate synthetic log data for the last hour
    now = datetime.utcnow()
    logs = []
    
    # Scenario 1: N+1 query after deploy
    base_time = now - timedelta(minutes=45)
    for i in range(100):
        ts = base_time + timedelta(seconds=i * 30)
        if i < 20:  # Normal operation
            logs.extend([
                ("checkout", ts, "INFO", "Processing order request", f"trace_{i}"),
                ("checkout", ts + timedelta(seconds=1), "INFO", "Order validated successfully", f"trace_{i}"),
                ("payments", ts + timedelta(seconds=2), "INFO", "Payment processed", f"trace_{i}")
            ])
        else:  # After deploy - N+1 queries
            logs.extend([
                ("checkout", ts, "INFO", "Processing order request", f"trace_{i}"),
                ("checkout", ts + timedelta(seconds=1), "WARN", "Multiple database queries detected", f"trace_{i}"),
                ("checkout", ts + timedelta(seconds=2), "ERROR", "Database connection timeout after 2000ms", f"trace_{i}"),
                ("checkout", ts + timedelta(seconds=3), "ERROR", "Failed to load user preferences: connection timeout", f"trace_{i}"),
                ("payments", ts + timedelta(seconds=5), "ERROR", "Payment timeout - checkout service unavailable", f"trace_{i}")
            ])
    
    # Scenario 2: Connection pool exhaustion  
    base_time = now - timedelta(minutes=25)
    for i in range(50):
        ts = base_time + timedelta(seconds=i * 20)
        logs.extend([
            ("checkout", ts, "ERROR", "Unable to acquire database connection from pool", f"pool_trace_{i}"),
            ("checkout", ts + timedelta(seconds=1), "WARN", "Connection pool at maximum capacity (20/20)", f"pool_trace_{i}"),
            ("checkout", ts + timedelta(seconds=2), "ERROR", "HikariPool-1 connection is not available", f"pool_trace_{i}")
        ])
    
    # Scenario 3: Cache miss storm
    base_time = now - timedelta(minutes=10)
    for i in range(30):
        ts = base_time + timedelta(seconds=i * 15)
        logs.extend([
            ("checkout", ts, "WARN", "Cache miss for user_preferences_12345", f"cache_trace_{i}"),
            ("checkout", ts + timedelta(seconds=1), "INFO", "Falling back to database query", f"cache_trace_{i}"),
            ("checkout", ts + timedelta(seconds=2), "WARN", "Database query took 850ms", f"cache_trace_{i}"),
            ("redis", ts + timedelta(seconds=3), "ERROR", "Connection refused - redis server down", f"cache_trace_{i}")
        ])
    
    # Insert logs into ClickHouse
    client.execute(
        "INSERT INTO logs (service, ts, level, message, trace_id) VALUES",
        logs
    )
    
    print(f"Inserted {len(logs)} synthetic log entries")

def create_parquet_file():
    """Create parquet file with synthetic data"""
    import pyarrow as pa
    import pyarrow.parquet as pq
    
    # Create sample data
    now = datetime.utcnow()
    data = {
        'service': ['checkout'] * 1000,
        'ts': [now - timedelta(minutes=i//10) for i in range(1000)],
        'level': ['INFO'] * 600 + ['WARN'] * 250 + ['ERROR'] * 150,
        'message': [
            'Processing order request',
            'Database connection timeout',
            'Cache miss detected',
            'Payment processing failed'
        ] * 250,
        'trace_id': [f'trace_{i}' for i in range(1000)]
    }
    
    df = pd.DataFrame(data)
    parquet_file = os.path.join(os.path.dirname(__file__), "../../data/synthetic/checkout_logs.parquet")
    df.to_parquet(parquet_file, index=False)
    print(f"Created parquet file: {parquet_file}")

if __name__ == "__main__":
    print("Seeding synthetic data...")
    try:
        seed_synthetic_logs()
        create_parquet_file()
        print("Synthetic data seeding completed successfully!")
    except Exception as e:
        print(f"Error seeding data: {e}")