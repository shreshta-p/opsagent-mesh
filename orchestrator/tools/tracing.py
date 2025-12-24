import os
import time
from contextlib import contextmanager
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource

# Initialize tracer
def init_tracing():
    resource = Resource.create({"service.name": "opsagent-mesh-api"})
    trace.set_tracer_provider(TracerProvider(resource=resource))
    
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
    otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
    span_processor = BatchSpanProcessor(otlp_exporter)
    
    trace.get_tracer_provider().add_span_processor(span_processor)

tracer = trace.get_tracer(__name__)

@contextmanager
def ToolSpan(name: str, **attributes):
    start_time = time.time()
    with tracer.start_as_current_span(f"tool.{name}") as span:
        span.set_attribute("tool.name", name)
        for key, value in attributes.items():
            span.set_attribute(f"tool.{key}", str(value))
        
        try:
            yield span
            span.set_attribute("tool.success", True)
        except Exception as e:
            span.set_attribute("tool.success", False)
            span.set_attribute("tool.error_msg", str(e))
            span.record_exception(e)
            raise
        finally:
            duration = time.time() - start_time
            span.set_attribute("tool.latency_ms", round(duration * 1000, 2))