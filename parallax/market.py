from fastapi import FastAPI
from pydantic import BaseModel, Field, ConfigDict

class Seller(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1)
    price: int = Field(ge=0)
    days: int = Field(ge=0)
    in_stock: bool

class Quote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    budget: int = Field(ge=0)
    sellers: list[Seller] = Field(max_length=100)

def build_market(version: str) -> FastAPI:
    app = FastAPI(title=f"Marketplace {version}")
    @app.post("/quote")
    def quote(q: Quote):
        # The intentional stock bug ignores availability; other variants
        # represent independent changes to the API.
        if version == "error":
            from fastapi import HTTPException
            raise HTTPException(503, "Temporary outage")
        eligible = [s for s in q.sellers if s.price <= q.budget and
                    (s.in_stock or version == "stock-bug")]
        if version == "budget-bug":
            eligible = [s for s in q.sellers if s.in_stock]
        chosen = min(eligible, key=lambda s: (s.price, s.days, s.id), default=None)
        result = {"seller_id": chosen.id if chosen else None,
                  "price": chosen.price if chosen else None,
                  "days": chosen.days if chosen else None,
                  "trace_id": f"{version}-demo-trace"}
        if version == "schema-bug":
            result.pop("price")
        return result
    return app
