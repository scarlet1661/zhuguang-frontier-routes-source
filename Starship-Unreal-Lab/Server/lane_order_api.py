"""Bind the two playable freight contracts to the server's immutable receipt store."""
import re

# Signed K-01 mining offers. Quantity is cargo units, reward is the net invoice.
ROUTES = {
    "mine_supply": ("haven", "mine_surface", "mine_supply", 8, 1540),
    "mine_ore": ("mine_surface", "haven", "ore", 12, 1827),
}
PATHS = {"/v1/lane/freight/" + action: action for action in ("accept", "load", "deliver")}


def transact(store, owner, path, body, credential, berths):
    route, order = body.get("route"), body.get("order")
    if (set(body) != {"route", "order", "session"} or not isinstance(route, str) or route not in ROUTES
            or not isinstance(order, str) or not re.fullmatch(r"BR-[0-9]{3,10}", order)):
        return 400, {"error": "invalid-contract"}
    operation = PATHS[path]
    origin, target, cargo, units, reward = ROUTES[route]
    pose = owner.get("pose") or {}
    if operation in ("accept", "load"):
        if ((pose.get("flight") or {}).get("dock") != origin or pose.get("frame") != origin
                or pose.get("serial") != int(order[3:])):
            return 409, {"error": "awaiting-origin-checkpoint"}
    request = {"order_id": order}
    if operation == "accept":
        request.update(destination=target, cargo_kind=cargo, reward=reward)
    else:
        # A retry identifies the original signed contract even if it is already paid.
        pilot = store.pilot_id(credential)
        row = store.db.execute("SELECT destination,cargo_kind,reward,status FROM freight_orders "
                               "WHERE pilot_id=? AND order_id=?", (pilot, order)).fetchone()
        if not row or row[:3] != (target, cargo, reward):
            return 409, {"error": "contract-mismatch"}
        if operation == "deliver" and row[3] != "delivered" and target == "mine_surface":
            clearance = berths.current(pilot)
            if not clearance or clearance["order"] != order or clearance["phase"] != "docked":
                return 409, {"error": "berth-not-confirmed"}
        if operation == "deliver" and row[3] != "delivered" and (
                pose.get("frame") != target or (pose.get("flight") or {}).get("dock") != target
                or pose.get("serial") != int(order[3:])):
            return 409, {"error": "awaiting-destination-checkpoint"}
    endpoint = {"accept": "register", "load": "load", "deliver": "deliver"}[operation]
    code, result = store.handle("/v1/lane/order/" + endpoint, request, credential)
    if code != 200:
        return code, result
    response = dict(order=order, route=route, operation=operation, units=units)
    if operation=="load" and target=="mine_surface":
        with store.db:
            berths.clear(pilot,order)
        response["clearance"]=berths.current(pilot)
    if operation == "deliver":
        receipt = result["receipt"]
        response.update(receiptId=receipt["receipt_id"], net=receipt["reward"])
    return 200, response
