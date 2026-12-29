"""Single-worker ASGI service. Run from the repository root."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from contextvars import copy_context
from pathlib import Path
from time import perf_counter

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from opentelemetry.trace import StatusCode
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, ConfigDict, Field

from service.engine import Engine
from service.telemetry import Monitor

STATIC = Path(__file__).parent / "static"


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=500)


def create_app(factory=Engine, *, capacity=3, timeout=30):
    pending = set()

    @asynccontextmanager
    async def lifespan(app):
        # Load and run on the same thread for MLX. Health and scrape endpoints
        # remain responsive while the model works.
        with ThreadPoolExecutor(max_workers=1) as pool:
            app.state.pool = pool
            app.state.engine = await asyncio.get_running_loop().run_in_executor(pool, factory)
            app.state.monitor = monitor = Monitor()
            monitor.ready.set(1)
            try:
                yield
            finally:
                monitor.ready.set(0)
                if pending:
                    await asyncio.wait(pending)
                monitor.provider.shutdown()

    app = FastAPI(title="Second Brain", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_question(request, exc):
        return JSONResponse(
            {"detail": "Send one question of 1 to 500 characters."}, status_code=422
        )

    @app.get("/")
    async def home():
        return FileResponse(STATIC / "index.html")

    @app.get("/health/live")
    async def live():
        return {"live": True}

    @app.get("/health/ready")
    async def ready():
        if not getattr(app.state, "engine", None):
            raise HTTPException(503, "The reader is starting.")
        return {"ready": True}

    @app.get("/metrics")
    async def metrics():
        return Response(
            generate_latest(app.state.monitor.registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )

    @app.get("/api/status")
    async def status():
        engine = app.state.engine
        return dict(
            ready=True,
            mode=engine.mode,
            model=engine.reader.name,
            retriever=engine.reader.retriever,
            notes=len(engine.docs),
            **app.state.monitor.snapshot(),
        )

    def finished(future):
        pending.discard(future)
        app.state.monitor.inflight.dec()
        if not future.cancelled():
            future.exception()  # Consume failures even after a timeout or disconnect.

    async def predict(question, monitor):
        if len(pending) >= capacity:
            raise HTTPException(
                429, "The reader is busy. Try again shortly.", headers={"Retry-After": "2"}
            )
        task = asyncio.get_running_loop().run_in_executor(
            app.state.pool, copy_context().run, monitor.predict, app.state.engine, question
        )
        pending.add(task)
        monitor.inflight.inc()
        task.add_done_callback(finished)
        # A timed-out native call still consumes capacity until it actually exits.
        done, _ = await asyncio.wait([task], timeout=timeout)
        if not done:
            raise HTTPException(504, "The reader took too long.")
        try:
            return task.result()
        except Exception:
            raise HTTPException(503, "Inference failed. Please retry.") from None

    @app.post("/api/ask")
    async def ask(payload: Question):
        monitor = app.state.monitor
        start = perf_counter()
        outcome = "error"
        with monitor.span("ask") as span:
            span.set_attribute("reader.mode", app.state.engine.mode)
            try:
                result, check = await predict(payload.question, monitor)
                monitor.evidence.labels(check).inc()
                span.set_attribute("evidence.result", check)
                outcome = result["status"]
            except HTTPException as exc:
                span.set_attribute("http.response.status_code", exc.status_code)
                span.set_status(StatusCode.ERROR)
                raise
            finally:
                elapsed = perf_counter() - start
                monitor.record(outcome, elapsed)
                span.set_attribute("outcome", outcome)
            return dict(
                **result,
                latency_ms=round(elapsed * 1000, 3),
                trace_id=f"{span.get_span_context().trace_id:032x}",
            )

    return app


app = create_app()
