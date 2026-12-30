import logging
import json
import time

from prometheus_client import Counter, Histogram


# Configure application logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

logger = logging.getLogger("resume_generator")


# Track API requests
REQUEST_COUNT = Counter(
    "resume_api_requests_total",
    "Total API requests",
    ["method", "status"]
)


# Track API response time
REQUEST_DURATION = Histogram(
    "resume_api_duration_seconds",
    "API request execution time"
)


# Track individual agent execution time
AGENT_DURATION = Histogram(
    "resume_agent_duration_seconds",
    "Individual agent execution time",
    ["agent"]
)


# Track successful and failed agent executions
AGENT_COUNT = Counter(
    "resume_agent_executions_total",
    "Total agent executions",
    ["agent", "status"]
)


# Structured JSON logging
def log_event(event, **details):

    logger.info(json.dumps({
        "event": event,
        **details
    }))


# Execute and monitor individual AI agents
def run_agent(name, function, *args):

    start = time.perf_counter()

    status = "success"

    log_event(
        "agent_started",
        agent=name
    )

    try:

        return function(*args)

    except Exception:

        status = "failed"

        raise

    finally:

        duration = time.perf_counter() - start

        AGENT_DURATION.labels(
            agent=name
        ).observe(duration)

        AGENT_COUNT.labels(
            agent=name,
            status=status
        ).inc()

        log_event(
            "agent_completed",
            agent=name,
            status=status,
            duration_seconds=round(duration, 3)
        )