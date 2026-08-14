import asyncio
import json

import httpx
import websockets
from fastapi import APIRouter, Depends, Request, Response, WebSocket, WebSocketDisconnect

from ridenow_common.exceptions import ForbiddenError, NotFoundError

from app.core.config import settings
from app.core.security import get_current_user, require_role

router = APIRouter()


def ensure_self(user_id: str, user: dict) -> None:
    if user_id != user["user_id"]:
        raise ForbiddenError("Cannot access another user's resource", error_code="not_owner")


async def fetch_trip_or_404(trip_id: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{settings.trip_service_url}/trips/{trip_id}")
    if response.status_code == 404:
        raise NotFoundError("Trip not found", error_code="trip_not_found")
    response.raise_for_status()
    return response.json()


def ensure_trip_party(trip: dict, user: dict) -> None:
    """A trip can only be viewed/acted on by the rider or driver it actually belongs to."""
    if user["user_id"] not in (trip.get("rider_id"), trip.get("driver_id")):
        raise ForbiddenError("You are not part of this trip", error_code="not_trip_party")


async def proxy_trip_response(
    request: Request, path: str, requester_user_id: str, json_override: dict | None = None
) -> Response:
    """Like proxy(), but strips `otp` from the trip response unless the
    requester IS the trip's rider — trip-service itself has no notion of
    "who's asking", so this scoping has to happen here at the gateway.
    """
    async with httpx.AsyncClient() as client:
        excluded_headers = {"host", "content-length"}
        forwarded_headers = {k: v for k, v in request.headers.items() if k.lower() not in excluded_headers}
        upstream = await client.request(
            method=request.method,
            url=f"{settings.trip_service_url}{path}",
            headers=forwarded_headers,
            content=await request.body() if json_override is None else None,
            json=json_override,
            params=request.query_params,
        )

    if upstream.status_code != 200:
        return Response(content=upstream.content, status_code=upstream.status_code, media_type="application/json")

    body = upstream.json()
    if body.get("rider_id") != requester_user_id:
        body["otp"] = None
    return Response(content=json.dumps(body), status_code=200, media_type="application/json")


async def proxy(
    request: Request, base_url: str, path: str, json_override: dict | None = None
) -> Response:
    excluded_headers = {"host", "content-length"}
    forwarded_headers = {k: v for k, v in request.headers.items() if k.lower() not in excluded_headers}

    async with httpx.AsyncClient() as client:
        upstream = await client.request(
            method=request.method,
            url=f"{base_url}{path}",
            headers=forwarded_headers,
            content=await request.body() if json_override is None else None,
            json=json_override,
            params=request.query_params,
        )
    return Response(content=upstream.content, status_code=upstream.status_code, headers=dict(upstream.headers))


@router.api_route("/auth/{path:path}", methods=["GET", "POST"])
async def auth_proxy(path: str, request: Request):
    return await proxy(request, settings.auth_service_url, f"/auth/{path}")


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return user


@router.post("/riders")
async def create_rider(request: Request, user: dict = Depends(require_role("rider"))):
    body = await request.json()
    body["user_id"] = user["user_id"]
    return await proxy(request, settings.rider_service_url, "/riders", json_override=body)


@router.get("/riders/{user_id}")
async def get_rider(user_id: str, request: Request, user: dict = Depends(require_role("rider"))):
    ensure_self(user_id, user)
    return await proxy(request, settings.rider_service_url, f"/riders/{user_id}")


@router.post("/drivers")
async def create_driver(request: Request, user: dict = Depends(require_role("driver"))):
    body = await request.json()
    body["user_id"] = user["user_id"]
    return await proxy(request, settings.driver_service_url, "/drivers", json_override=body)


@router.get("/drivers/{user_id}")
async def get_driver(user_id: str, request: Request, user: dict = Depends(require_role("driver"))):
    ensure_self(user_id, user)
    return await proxy(request, settings.driver_service_url, f"/drivers/{user_id}")


@router.patch("/drivers/{user_id}/status")
async def update_driver_status(
    user_id: str, request: Request, user: dict = Depends(require_role("driver"))
):
    ensure_self(user_id, user)
    return await proxy(request, settings.driver_service_url, f"/drivers/{user_id}/status")


@router.patch("/drivers/{user_id}/location")
async def update_driver_location(
    user_id: str, request: Request, user: dict = Depends(require_role("driver"))
):
    ensure_self(user_id, user)
    return await proxy(request, settings.driver_service_url, f"/drivers/{user_id}/location")


@router.post("/trips")
async def create_trip(request: Request, user: dict = Depends(require_role("rider"))):
    body = await request.json()
    body["rider_id"] = user["user_id"]
    return await proxy(request, settings.trip_service_url, "/trips", json_override=body)


@router.get("/trips")
async def list_trips(request: Request, user: dict = Depends(get_current_user)):
    # A user can only ever list their OWN trips — force the filter server-side
    # regardless of what query params the client sent, so a rider can't pass
    # driver_id=<someone else> (or vice versa) to see other users' trips.
    role_param = "rider_id" if user["role"] == "rider" else "driver_id"
    request.scope["query_string"] = f"{role_param}={user['user_id']}".encode()
    response = await proxy(request, settings.trip_service_url, "/trips")
    if response.status_code == 200:
        trips = json.loads(response.body)
        for trip in trips:
            if trip.get("rider_id") != user["user_id"]:
                trip["otp"] = None
        return Response(content=json.dumps(trips), status_code=200, media_type="application/json")
    return response


@router.get("/trips/active-for-driver/{driver_id}")
async def get_active_trip(driver_id: str, request: Request, user: dict = Depends(require_role("driver"))):
    ensure_self(driver_id, user)
    return await proxy_trip_response(
        request, f"/trips/active-for-driver/{driver_id}", requester_user_id=user["user_id"]
    )


@router.get("/trips/{trip_id}/driver-location")
async def get_trip_driver_location(trip_id: str, user: dict = Depends(get_current_user)):
    trip = await fetch_trip_or_404(trip_id)
    ensure_trip_party(trip, user)

    driver_id = trip.get("driver_id")
    if not driver_id:
        raise NotFoundError("No driver assigned to this trip yet", error_code="no_driver_assigned")

    async with httpx.AsyncClient() as client:
        response = await client.get(f"{settings.driver_service_url}/drivers/{driver_id}/location")
    return Response(content=response.content, status_code=response.status_code, media_type="application/json")


@router.get("/trips/{trip_id}")
async def get_trip(trip_id: str, request: Request, user: dict = Depends(get_current_user)):
    trip = await fetch_trip_or_404(trip_id)
    ensure_trip_party(trip, user)
    return await proxy_trip_response(request, f"/trips/{trip_id}", requester_user_id=user["user_id"])


@router.post("/trips/{trip_id}/accept")
async def accept_trip(trip_id: str, request: Request, user: dict = Depends(require_role("driver"))):
    trip = await fetch_trip_or_404(trip_id)
    ensure_trip_party(trip, user)
    return await proxy_trip_response(request, f"/trips/{trip_id}/accept", requester_user_id=user["user_id"])


@router.post("/trips/{trip_id}/reject")
async def reject_trip(trip_id: str, request: Request, user: dict = Depends(require_role("driver"))):
    trip = await fetch_trip_or_404(trip_id)
    ensure_trip_party(trip, user)
    return await proxy_trip_response(request, f"/trips/{trip_id}/reject", requester_user_id=user["user_id"])


@router.post("/trips/{trip_id}/start")
async def start_trip(trip_id: str, request: Request, user: dict = Depends(require_role("driver"))):
    trip = await fetch_trip_or_404(trip_id)
    ensure_trip_party(trip, user)
    return await proxy_trip_response(request, f"/trips/{trip_id}/start", requester_user_id=user["user_id"])


@router.post("/trips/{trip_id}/complete")
async def complete_trip(trip_id: str, request: Request, user: dict = Depends(require_role("driver"))):
    trip = await fetch_trip_or_404(trip_id)
    ensure_trip_party(trip, user)
    return await proxy(request, settings.trip_service_url, f"/trips/{trip_id}/complete")


@router.get("/notifications/{user_id}")
async def list_notifications(user_id: str, request: Request, user: dict = Depends(get_current_user)):
    ensure_self(user_id, user)
    return await proxy(request, settings.notification_service_url, f"/notifications/{user_id}")


@router.websocket("/ws")
async def websocket_proxy(websocket: WebSocket, token: str):
    """Relay a client WebSocket connection through to notification-service.

    The gateway itself opens a SECOND websocket connection (to
    notification-service) and shuttles messages between the two "legs"
    so the frontend only ever needs to know about the gateway's URL,
    same single-entry-point rule as every HTTP route here.
    """
    await websocket.accept()

    backend_url = settings.notification_service_url.replace("http://", "ws://").replace("https://", "wss://")
    try:
        async with websockets.connect(f"{backend_url}/ws?token={token}") as backend_ws:

            async def relay_client_to_backend():
                try:
                    while True:
                        message = await websocket.receive_text()
                        await backend_ws.send(message)
                except WebSocketDisconnect:
                    pass

            async def relay_backend_to_client():
                try:
                    async for message in backend_ws:
                        await websocket.send_text(message)
                except websockets.exceptions.ConnectionClosed:
                    pass

            # Run both directions concurrently; stop as soon as EITHER side ends.
            done, pending = await asyncio.wait(
                [asyncio.create_task(relay_client_to_backend()), asyncio.create_task(relay_backend_to_client())],
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
    except websockets.exceptions.InvalidStatusCode:
        await websocket.close(code=4401)
