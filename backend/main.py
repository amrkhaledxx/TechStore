from backend.sessions import router as sessions_router
from backend.cart import router as cart_router
from backend.orders import router as orders_router
from backend.payments import router as payments_router
from backend.admin import router as admin_router
from backend.storefront import router as storefront_router
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from backend.products import router as products_router
from backend.auth import router as auth_router

app = FastAPI(
    title="TechStore API",
    description="Professional E-Commerce System",
    version="1.0.0"
)

app.include_router(products_router)
app.include_router(auth_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):

    errors = [
        {
            "loc": e["loc"],
            "msg": e["msg"],
            "type": e["type"]
        }
        for e in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={"detail": errors}
    )


@app.get("/")
def home():
    return {
        "message": "Welcome to TechStore",
        "status": "Running"
    }

app.include_router(sessions_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(payments_router)
app.include_router(admin_router)
app.include_router(storefront_router)

