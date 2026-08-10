import asyncio
import json
import threading

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from .. import schemas
from ..services import analysis_service

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("", response_model=schemas.AnalyzeOut)
def analyse_position(req: schemas.AnalyzeRequest):
    try:
        return analysis_service.analyse(req.fen, req.depth)
    except analysis_service.EngineUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/stream")
async def analyse_stream(request: Request, fen: str):
    """Stream infinite analysis as newline-delimited JSON.

    The engine runs `go infinite` (no depth cap) and every deeper line is pushed
    to the client as one JSON object per line. The blocking engine iteration runs
    in a worker thread and feeds an asyncio queue; when the client disconnects
    (closes the fetch / presses Stop), we set the stop flag and the engine halts.
    """
    should_stop = threading.Event()
    queue: asyncio.Queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def produce() -> None:
        try:
            for result in analysis_service.stream_analyse(fen, should_stop):
                payload = schemas.AnalyzeOut(**result).model_dump(by_alias=True)
                loop.call_soon_threadsafe(queue.put_nowait, ("data", payload))
        except analysis_service.EngineUnavailable as exc:
            loop.call_soon_threadsafe(
                queue.put_nowait, ("error", {"detail": str(exc), "status": 503})
            )
        except ValueError as exc:
            loop.call_soon_threadsafe(
                queue.put_nowait, ("error", {"detail": str(exc), "status": 400})
            )
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)  # sentinel: done

    async def event_gen():
        worker = loop.run_in_executor(None, produce)
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=0.5)
                except asyncio.TimeoutError:
                    continue  # poll for disconnect, then keep waiting
                if item is None:
                    break
                kind, payload = item
                yield json.dumps(payload) + "\n"
                if kind == "error":
                    break
        finally:
            should_stop.set()
            try:
                await worker
            except Exception:
                pass

    return StreamingResponse(event_gen(), media_type="application/x-ndjson")
