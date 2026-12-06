"""Small system under test: synthetic intake -> HTTP lab adapter -> stored order."""

from pathlib import Path
from threading import Lock
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse

from clinical_intake.gateway import LabGateway, LabTimeout, LabUnavailable
from clinical_intake.models import ErrorResponse, OrderList, OrderRequest, OrderResponse


def create_app(gateway: LabGateway | None = None) -> FastAPI:
    application = FastAPI(
        title="Synthetic Clinical Intake QA Demo", version="1.0.0",
        description="Portfolio demonstration using synthetic references only. No clinical use.",
    )
    lab = gateway if gateway is not None else LabGateway()
    orders: dict[UUID, OrderResponse] = {}
    lock = Lock()

    @application.get("/", include_in_schema=False)
    def index():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @application.get("/api/health")
    def health():
        return {"status": "ok"}

    @application.post(
        "/api/orders", response_model=OrderResponse, status_code=201,
        responses={
            502: {"model": ErrorResponse, "description": "Lab response unavailable or invalid"},
            504: {"model": ErrorResponse, "description": "Lab acknowledgement timed out"},
        },
    )
    def submit_order(order: OrderRequest, response: Response):
        try:
            acknowledgement = lab.submit(order)
        except LabTimeout as exc:
            raise HTTPException(
                504,
                "Lab acknowledgement timed out; order was not stored locally and lab outcome is unknown",
            ) from exc
        except LabUnavailable as exc:
            raise HTTPException(502, "Lab unavailable or invalid response; order was not stored") from exc
        accepted = OrderResponse(
            **order.model_dump(), id=uuid4(), status=acknowledgement.status,
            external_reference=acknowledgement.external_reference,
        )
        with lock:
            orders[accepted.id] = accepted
        response.headers["Location"] = f"/api/orders/{accepted.id}"
        return accepted

    @application.get("/api/orders", response_model=OrderList)
    def list_orders():
        with lock:
            return OrderList(items=list(orders.values()))

    @application.get(
        "/api/orders/{order_id}", response_model=OrderResponse,
        responses={404: {"model": ErrorResponse, "description": "Order not found"}},
    )
    def get_order(order_id: UUID):
        with lock:
            order = orders.get(order_id)
        if order is None:
            raise HTTPException(404, "Order not found")
        return order

    return application


app = create_app()
